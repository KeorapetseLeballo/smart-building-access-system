import pytest

from apps.access.phone import normalize_sa_mobile
from apps.common.exceptions import GatePassError


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0821234567", "+27821234567"),
        ("+27 82 123 4567", "+27821234567"),
        ("27821234567", "+27821234567"),
        ("0712345678", "+27712345678"),
        ("0612345678", "+27612345678"),
    ],
)
def test_normalize_sa_mobile_valid(raw, expected):
    assert normalize_sa_mobile(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["", "123", "0211234567", "+27112345678", "082123456", "abcdefghij"],
)
def test_normalize_sa_mobile_invalid(raw):
    with pytest.raises(GatePassError) as exc:
        normalize_sa_mobile(raw)
    assert exc.value.status == 400
