import hashlib
import hmac

from apps.access.codes import (
    code_lookup_hash,
    generate_numeric_code,
    generate_unique_access_code,
    hash_access_code,
    verify_access_code,
)


def test_generate_numeric_code_length_and_digits():
    code = generate_numeric_code(6)
    assert len(code) == 6
    assert code.isdigit()


def test_code_lookup_hash_stable(settings):
    settings.CODE_HMAC_SECRET = "test-secret"
    code = "123456"
    expected = hmac.new(b"test-secret", code.encode(), hashlib.sha256).hexdigest()
    assert code_lookup_hash(code) == expected
    assert code_lookup_hash(code) == code_lookup_hash(code)


def test_bcrypt_verify_roundtrip():
    code = "654321"
    digest = hash_access_code(code)
    assert verify_access_code(code, digest)
    assert not verify_access_code("000000", digest)


def test_generate_unique_retries_on_collision():
    seen = set()
    calls = {"n": 0}

    def is_taken(lookup: str) -> bool:
        calls["n"] += 1
        if calls["n"] < 3:
            return True
        if lookup in seen:
            return True
        seen.add(lookup)
        return False

    result = generate_unique_access_code(is_taken, length=6)
    assert "code" in result
    assert verify_access_code(result["code"], result["code_hash"])
    assert result["code_lookup"] == code_lookup_hash(result["code"])
