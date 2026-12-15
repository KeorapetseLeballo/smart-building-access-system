from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

import jwt
from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken

_JWKS_CACHE: dict | None = None
_JWKS_CACHE_AT: float = 0.0
_JWKS_TTL_SECONDS = 600.0


def _jwks_url() -> str:
    base = (settings.SUPABASE_URL or "").rstrip("/")
    if not base:
        raise AuthenticationFailed("SUPABASE_URL is not configured")
    return f"{base}/auth/v1/.well-known/jwks.json"


def _fetch_jwks(*, force: bool = False) -> dict:
    global _JWKS_CACHE, _JWKS_CACHE_AT
    now = time.monotonic()
    if not force and _JWKS_CACHE is not None and (now - _JWKS_CACHE_AT) < _JWKS_TTL_SECONDS:
        return _JWKS_CACHE

    req = urllib.request.Request(_jwks_url(), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AuthenticationFailed("Unable to fetch Supabase JWKS") from exc

    if not isinstance(data, dict) or not data.get("keys"):
        raise AuthenticationFailed("Supabase JWKS response missing keys")

    _JWKS_CACHE = data
    _JWKS_CACHE_AT = now
    return data


def _signing_key_for_token(raw_token: bytes | str):
    header = jwt.get_unverified_header(raw_token)
    alg = header.get("alg")
    kid = header.get("kid")

    if alg == "HS256":
        if not settings.SUPABASE_JWT_SECRET:
            raise AuthenticationFailed("SUPABASE_JWT_SECRET is not configured")
        return settings.SUPABASE_JWT_SECRET, ["HS256"]

    if alg not in ("ES256", "RS256"):
        raise InvalidToken("Unsupported Supabase token algorithm")

    jwks = _fetch_jwks()
    for jwk_dict in jwks.get("keys", []):
        if kid and jwk_dict.get("kid") != kid:
            continue
        if jwk_dict.get("alg") and jwk_dict.get("alg") != alg:
            continue
        return jwt.PyJWK.from_dict(jwk_dict).key, [alg]

    # Key rotation: bust cache once and retry.
    jwks = _fetch_jwks(force=True)
    for jwk_dict in jwks.get("keys", []):
        if kid and jwk_dict.get("kid") != kid:
            continue
        if jwk_dict.get("alg") and jwk_dict.get("alg") != alg:
            continue
        return jwt.PyJWK.from_dict(jwk_dict).key, [alg]

    raise InvalidToken("No matching Supabase signing key for token")


class GatePassJWTAuthentication(JWTAuthentication):
    """
    Local: validates SimpleJWT access tokens.
    Supabase: validates Auth JWT (ES256 via JWKS, or legacy HS256 via JWT secret)
    and maps sub/email to User.supabase_user_id.
    """

    def authenticate(self, request):
        if settings.AUTH_PROVIDER == "supabase":
            return self._authenticate_supabase(request)
        return super().authenticate(request)

    def _authenticate_supabase(self, request):
        header = self.get_header(request)
        if header is None:
            return None
        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        try:
            key, algorithms = _signing_key_for_token(raw_token)
            payload = jwt.decode(
                raw_token,
                key,
                algorithms=algorithms,
                audience="authenticated",
            )
        except InvalidToken:
            raise
        except AuthenticationFailed:
            raise
        except Exception as exc:
            raise InvalidToken("Invalid Supabase token") from exc

        supabase_user_id = payload.get("sub")
        email = (payload.get("email") or "").lower().strip()
        if not supabase_user_id or not email:
            raise AuthenticationFailed("Supabase token missing claims")

        from apps.accounts.models import User

        user = User.objects.filter(supabase_user_id=supabase_user_id).first()
        if user is None:
            user = User.objects.filter(email=email).first()
            if user:
                user.supabase_user_id = supabase_user_id
                user.save(update_fields=["supabase_user_id", "updated_at"])
        if user is None or not user.is_active:
            raise AuthenticationFailed("User is not provisioned or inactive")

        return user, payload
