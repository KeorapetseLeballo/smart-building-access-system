"""South African mobile number validation and normalization."""

from __future__ import annotations

import re

from apps.common.exceptions import GatePassError

_SA_MOBILE_MSG = "Enter a valid South African mobile number"
_DIGITS = re.compile(r"\D+")


def normalize_sa_mobile(value: str) -> str:
    """Normalize SA mobile to +27XXXXXXXXX (9 national digits starting 6/7/8)."""
    raw = (value or "").strip()
    if not raw:
        raise GatePassError(_SA_MOBILE_MSG, 400)

    digits = _DIGITS.sub("", raw)
    if digits.startswith("27") and len(digits) == 11:
        national = digits[2:]
    elif digits.startswith("0") and len(digits) == 10:
        national = digits[1:]
    elif len(digits) == 9:
        national = digits
    else:
        raise GatePassError(_SA_MOBILE_MSG, 400)

    if len(national) != 9 or national[0] not in "678" or not national.isdigit():
        raise GatePassError(_SA_MOBILE_MSG, 400)

    return f"+27{national}"
