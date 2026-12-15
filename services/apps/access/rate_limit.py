"""Redis-backed rate limits for security code verification."""

from django.conf import settings
from django.core.cache import cache

from apps.common.exceptions import GatePassError


def _incr_window(key: str, window_seconds: int) -> int:
    """Increment a sliding fixed-window counter; return new count."""
    try:
        count = cache.incr(key)
    except ValueError:
        # Key missing — set with TTL. Race may reset TTL; acceptable for desk throttle.
        cache.add(key, 1, timeout=window_seconds)
        count = cache.get(key, 1)
        if count is None:
            cache.set(key, 1, timeout=window_seconds)
            return 1
        return int(count)
    return int(count)


def enforce_verify_rate_limit(*, security_user_id: str, client_ip: str | None) -> None:
    window = getattr(settings, "VERIFY_RATE_LIMIT_WINDOW_SECONDS", 60)
    per_user = getattr(settings, "VERIFY_RATE_LIMIT_PER_USER", 30)
    per_ip = getattr(settings, "VERIFY_RATE_LIMIT_PER_IP", 60)

    user_key = f"gatepass:verify:user:{security_user_id}"
    user_count = _incr_window(user_key, window)
    if user_count > per_user:
        raise GatePassError("Too many verification attempts. Please wait and try again.", 429)

    if client_ip:
        ip_key = f"gatepass:verify:ip:{client_ip}"
        ip_count = _incr_window(ip_key, window)
        if ip_count > per_ip:
            raise GatePassError("Too many verification attempts. Please wait and try again.", 429)
