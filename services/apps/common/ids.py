import secrets
import time


def generate_cuid() -> str:
    """Lightweight CUID-like id compatible with existing Prisma seed style."""
    timestamp = int(time.time() * 1000)
    random_part = secrets.token_hex(6)
    return f"c{timestamp:x}{random_part}"
