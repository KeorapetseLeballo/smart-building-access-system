"""Visitor photo storage: local disk or private Supabase Storage."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile

from apps.common.exceptions import GatePassError
from apps.common.ids import generate_cuid

logger = logging.getLogger(__name__)

ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}
PHOTO_EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def build_photo_relative_path(
    *,
    organisation_id: str,
    building_id: str,
    invitation_id: str,
    content_type: str,
) -> str:
    ext = PHOTO_EXT[content_type]
    return f"{organisation_id}/{building_id}/{invitation_id}/{generate_cuid()}.{ext}"


def save_visitor_photo_bytes(
    *,
    relative_path: str,
    photo: UploadedFile,
) -> str:
    backend = getattr(settings, "FILE_STORAGE_BACKEND", "local")
    if backend == "supabase":
        return _upload_supabase(relative_path, photo)
    return _save_local(relative_path, photo)


def delete_visitor_photo_bytes(storage_path: str) -> None:
    if not storage_path:
        return
    backend = getattr(settings, "FILE_STORAGE_BACKEND", "local")
    if backend == "supabase":
        _delete_supabase(storage_path)
        return
    absolute = Path(settings.MEDIA_ROOT) / storage_path
    try:
        absolute.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete local visitor photo %s: %s", storage_path, exc)


def create_signed_photo_url(storage_path: str) -> str | None:
    backend = getattr(settings, "FILE_STORAGE_BACKEND", "local")
    if backend != "supabase":
        # Local: callers should use authenticated media proxy / DEBUG media URL carefully
        return f"{settings.MEDIA_URL.rstrip('/')}/{storage_path.lstrip('/')}"
    return _sign_supabase(storage_path)


def _save_local(relative_path: str, photo: UploadedFile) -> str:
    absolute = Path(settings.MEDIA_ROOT) / relative_path
    absolute.parent.mkdir(parents=True, exist_ok=True)
    with absolute.open("wb") as dest:
        for chunk in photo.chunks():
            dest.write(chunk)
    return relative_path.replace("\\", "/")


def _supabase_headers() -> dict[str, str]:
    key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "") or ""
    if not settings.SUPABASE_URL or not key:
        raise GatePassError("Supabase Storage is not configured", 500)
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
    }


def _upload_supabase(relative_path: str, photo: UploadedFile) -> str:
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "visitor-photos")
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/storage/v1/object/{bucket}/{relative_path}"
    data = photo.read()
    headers = _supabase_headers()
    headers["Content-Type"] = photo.content_type or "application/octet-stream"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode() if exc.fp else ""
        logger.error("Supabase storage upload failed: %s %s", exc.code, detail)
        raise GatePassError("Failed to store visitor photograph", 500) from exc
    return relative_path.replace("\\", "/")


def _delete_supabase(storage_path: str) -> None:
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "visitor-photos")
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/storage/v1/object/{bucket}"
    payload = json.dumps({"prefixes": [storage_path]}).encode()
    headers = _supabase_headers()
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=payload, headers=headers, method="DELETE")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode() if exc.fp else ""
        logger.warning("Supabase storage delete failed: %s %s", exc.code, detail)


def _sign_supabase(storage_path: str) -> str:
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "visitor-photos")
    base = settings.SUPABASE_URL.rstrip("/")
    expires = getattr(settings, "SUPABASE_SIGNED_URL_EXPIRES_SECONDS", 300)
    url = f"{base}/storage/v1/object/sign/{bucket}/{storage_path}"
    payload = json.dumps({"expiresIn": expires}).encode()
    headers = _supabase_headers()
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode() if exc.fp else ""
        logger.error("Supabase sign failed: %s %s", exc.code, detail)
        raise GatePassError("Unable to create photo access URL", 500) from exc
    signed = body.get("signedURL") or body.get("signedUrl")
    if not signed:
        raise GatePassError("Unable to create photo access URL", 500)
    if signed.startswith("http"):
        return signed
    return f"{base}/storage/v1{signed}"


def ensure_visitor_photos_bucket() -> None:
    """Best-effort create private bucket (idempotent). Call from management commands."""
    if getattr(settings, "FILE_STORAGE_BACKEND", "local") != "supabase":
        return
    bucket = getattr(settings, "SUPABASE_STORAGE_BUCKET", "visitor-photos")
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/storage/v1/bucket"
    payload = json.dumps({"id": bucket, "name": bucket, "public": False}).encode()
    headers = _supabase_headers()
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
    except urllib.error.HTTPError as exc:
        if exc.code in (409, 400):
            return
        detail = exc.read().decode() if exc.fp else ""
        logger.warning("Could not ensure storage bucket: %s %s", exc.code, detail)
