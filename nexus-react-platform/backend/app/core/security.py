"""Zero-Trust Security, JWT Authentication, and RBAC primitives."""

from __future__ import annotations
import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from enum import Enum
from typing import Any
from backend.app.core.config import settings


class UserRole(str, Enum):
    """Role-Based Access Control (RBAC) tiers."""
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"


# =====================================================================
# 1. PII REDACTION & PROMPT INJECTION DEFENSES
# =====================================================================

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")
API_KEY_REGEX = re.compile(r"(?:sk-[a-zA-Z0-9]{32,}|ghp_[a-zA-Z0-9]{36}|AIza[0-9A-Za-z-_]{35})")


def redact_pii(text: str) -> str:
    """Mask sensitive PII and API keys from audit logs and step traces."""
    if not isinstance(text, str):
        return text
    text = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)
    text = CREDIT_CARD_REGEX.sub("[REDACTED_CARD]", text)
    text = API_KEY_REGEX.sub("[REDACTED_API_KEY]", text)
    return text


def sanitize_untrusted_input(content: str) -> str:
    """Sanitize input strings against raw control sequences and delimiter spoofing."""
    if not isinstance(content, str):
        return ""
    # Strip null bytes and non-printable control characters
    sanitized = "".join(ch for ch in content if ch == "\n" or ch == "\t" or (32 <= ord(ch) <= 126) or ord(ch) > 127)
    return sanitized.strip()


# =====================================================================
# 2. CRYPTOGRAPHIC PASSWORD HASHING (PBKDF2-HMAC-SHA256)
# =====================================================================

def hash_password(password: str) -> str:
    """Hash password using salt + PBKDF2-HMAC-SHA256 (600,000 iterations)."""
    salt = secrets.token_bytes(16)
    kdf = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000)
    return f"pbkdf2:sha256:600000${salt.hex()}${kdf.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against stored PBKDF2 hash using constant-time comparison."""
    try:
        parts = hashed_password.split("$")
        if len(parts) != 3:
            return False
        meta, salt_hex, hash_hex = parts
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        computed_hash = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 600000)
        return hmac.compare_digest(computed_hash, expected_hash)
    except Exception:
        return False


# =====================================================================
# 3. HIGH-SECURITY JWT IMPLEMENTATION (Zero External Binary Dependencies)
# =====================================================================

def _b64_url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64_url_decode(data: str) -> bytes:
    padding = "=" * (4 - (len(data) % 4)) if len(data) % 4 != 0 else ""
    return base64.urlsafe_b64decode((data + padding).encode("utf-8"))


def create_jwt_token(payload: dict[str, Any], expires_delta_seconds: int) -> str:
    """Generate cryptographically signed HS256 JWT token."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    full_payload = {
        **payload,
        "iat": now,
        "exp": now + expires_delta_seconds,
        "jti": secrets.token_hex(8)
    }

    header_b64 = _b64_url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64_url_encode(json.dumps(full_payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")

    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = _b64_url_encode(sig)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def decode_jwt_token(token: str) -> dict[str, Any] | None:
    """Decode and verify an HS256 JWT token signature and expiration."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts

        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64_url_decode(sig_b64)

        if not hmac.compare_digest(expected_sig, provided_sig):
            return None

        payload_bytes = _b64_url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode("utf-8"))

        now = int(time.time())
        if payload.get("exp", 0) < now:
            return None  # Expired

        return payload
    except Exception:
        return None


def create_access_token(user_id: str, email: str, role: UserRole) -> str:
    """Issue a short-lived access token."""
    return create_jwt_token(
        payload={"sub": user_id, "email": email, "role": role.value, "type": "access"},
        expires_delta_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


def create_refresh_token(user_id: str) -> str:
    """Issue a longer-lived refresh token."""
    return create_jwt_token(
        payload={"sub": user_id, "type": "refresh"},
        expires_delta_seconds=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400
    )
