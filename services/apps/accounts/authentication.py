from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed


class GatePassJWTAuthentication(JWTAuthentication):
    """
    Local: validates SimpleJWT access tokens.
    Supabase (later): AUTH_PROVIDER=supabase validates Supabase JWT and maps to User.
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

        if not settings.SUPABASE_JWT_SECRET:
            raise AuthenticationFailed("SUPABASE_JWT_SECRET is not configured")

        try:
            import jwt
        except ImportError as exc:  # pragma: no cover
            raise AuthenticationFailed("PyJWT is required for Supabase auth") from exc

        try:
            payload = jwt.decode(
                raw_token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )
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
