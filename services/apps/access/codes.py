import hashlib
import hmac
import secrets

import bcrypt
from django.conf import settings

DEFAULT_CODE_LENGTH = 6
MAX_COLLISION_ATTEMPTS = 12


def get_code_hmac_secret() -> str:
    return settings.CODE_HMAC_SECRET


def generate_numeric_code(length: int = DEFAULT_CODE_LENGTH) -> str:
    if length < 4 or length > 10:
        raise ValueError("Code length must be between 4 and 10")
    max_value = 10**length
    return f"{secrets.randbelow(max_value):0{length}d}"


def code_lookup_hash(code: str, secret: str | None = None) -> str:
    secret = secret or get_code_hmac_secret()
    return hmac.new(secret.encode(), code.encode(), hashlib.sha256).hexdigest()


def hash_access_code(code: str) -> str:
    return bcrypt.hashpw(code.encode(), bcrypt.gensalt(rounds=10)).decode()


def verify_access_code(code: str, code_hash: str) -> bool:
    try:
        return bcrypt.checkpw(code.encode(), code_hash.encode())
    except ValueError:
        return False


def generate_unique_access_code(is_lookup_taken, length: int = DEFAULT_CODE_LENGTH):
    for _ in range(MAX_COLLISION_ATTEMPTS):
        code = generate_numeric_code(length)
        lookup = code_lookup_hash(code)
        if not is_lookup_taken(lookup):
            return {
                "code": code,
                "code_hash": hash_access_code(code),
                "code_lookup": lookup,
            }
    raise ValueError("Unable to allocate a unique access code. Please try again.")
