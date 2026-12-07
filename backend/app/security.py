"""Security controls: constant-time admin authentication and dead-letter redaction."""

from __future__ import annotations

import hmac
import logging
import os
from typing import Any, Optional

from fastapi import Header, HTTPException

logger = logging.getLogger("metashield.security")

SENSITIVE_KEY_TOKENS = (
    "password",
    "passwd",
    "token",
    "secret",
    "authorization",
    "auth_bearer",
    "cookie",
    "api_key",
    "apikey",
    "session_key",
    "private_key",
    "secret_key",
)


def redact_sensitive_payload(obj: Any) -> Any:
    """Recursively mask credential-like fields before writing to the dead-letter queue."""
    if isinstance(obj, dict):
        redacted: dict[str, Any] = {}
        for k, v in obj.items():
            low = str(k).lower()
            if any(tok in low for tok in SENSITIVE_KEY_TOKENS):
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = redact_sensitive_payload(v)
        return redacted
    if isinstance(obj, list):
        return [redact_sensitive_payload(item) for item in obj]
    return obj


def verify_admin_access(
    x_metashield_admin_key: Optional[str] = Header(default=None, alias="X-MetaShield-Admin-Key"),
    authorization: Optional[str] = Header(default=None),
) -> None:
    """Constant-time administrative key check; fails closed in production/staging."""
    configured_key = os.environ.get("METASHIELD_ADMIN_KEY", "")
    env_mode = os.environ.get("METASHIELD_ENV", "development").lower()
    require_auth = os.environ.get("METASHIELD_REQUIRE_ADMIN_AUTH", "0") == "1"

    provided = x_metashield_admin_key
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not configured_key:
        if env_mode in ("production", "staging") or require_auth:
            raise HTTPException(
                status_code=403,
                detail="Admin key not configured on server (fail-closed in production/staging).",
            )
        # Local development fallback: allow with warning
        logger.warning("METASHIELD_ADMIN_KEY unset in development mode; allowing privileged route.")
        return

    if not provided or not hmac.compare_digest(provided.encode("utf-8"), configured_key.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid or missing administrator key.")
