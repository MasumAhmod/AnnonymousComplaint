import base64
import hashlib
import hmac
import os
import re
import secrets
import time

# Secret key loaded from .env; generates a temporary runtime key if unset
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
COOKIE_MAX_AGE = int(os.getenv("ADMIN_SESSION_MAX_AGE", str(60 * 60 * 12)))  # 12 hours


def generate_tracking_id(prefix: str = "MUST", hex_bytes: int = 3) -> str:
    """Generate a random tracking ID such as MUST-7F3A2B."""
    clean_prefix = re.sub(r"[^A-Za-z0-9]", "", prefix).upper() or "MUST"
    token = secrets.token_hex(hex_bytes).upper()
    return f"{clean_prefix}-{token}"


def normalize_tracking_id(tracking_id: str | None) -> str:
    """Trim whitespace and uppercase a tracking ID for lookup."""
    return (tracking_id or "").strip().upper()


def verify_password(plain_password: str, stored_password: str) -> bool:
    """Constant-time comparison for passwords or access codes."""
    if not plain_password or not stored_password:
        return False
    return hmac.compare_digest(plain_password, stored_password)


def sign_session_token(payload_value: str, ttl_seconds: int = COOKIE_MAX_AGE) -> str:
    """Create a timestamped HMAC-signed token for an HTTP-only cookie."""
    expires_at = int(time.time()) + ttl_seconds
    raw_payload = f"{payload_value}:{expires_at}".encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")

    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{encoded_payload}.{signature}"


def verify_session_token(token: str | None) -> str | None:
    """Verify signature and expiration; return payload_value (e.g. 'proctor' or 'dsw') or None."""
    if not token or "." not in token:
        return None

    encoded_payload, signature = token.rsplit(".", 1)
    expected_sig = hmac.new(
        SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_sig):
        return None

    # Restore base64 padding
    padded = encoded_payload + "=" * (-len(encoded_payload) % 4)
    try:
        decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        value, exp_str = decoded.rsplit(":", 1)
        if int(time.time()) > int(exp_str):
            return None
        return value
    except Exception:
        return None


def find_possible_identity_clues(text_content: str) -> list[str]:
    """
    Detect common identifying patterns in free-text grievances so the UI
    can gently remind students to stay anonymous if they want.
    """
    if not text_content:
        return []

    findings: list[str] = []

    # Email address
    if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text_content):
        findings.append("email address")

    # Bangladeshi / 10-14 digit phone numbers
    if re.search(r"(?:\+?880|0)1[3-9]\d{8}|\b\d{10,14}\b", text_content):
        findings.append("phone number")

    # Hyphenated IDs or batch/roll patterns like 221-115-042
    if re.search(r"\b\d{2,4}-\d{2,4}-\d{2,4}\b", text_content):
        findings.append("student/ID number")

    return findings