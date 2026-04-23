import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt


def _read_env_file_value(key: str) -> str | None:
    env_path = Path(".env")
    if not env_path.exists():
        return None

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        env_key, env_value = stripped.split("=", 1)
        if env_key.strip() == key:
            return env_value.strip()
    return None


def _get_env(name: str, default: str | None = None) -> str:
    value = os.getenv(name)
    if value:
        return value

    file_value = _read_env_file_value(name)
    if file_value:
        return file_value

    if default is not None:
        return default

    raise RuntimeError(f"{name} is not configured")


def _jwt_secret() -> str:
    secret = _get_env("JWT_SECRET")
    return secret


def _jwt_alg() -> str:
    return _get_env("JWT_ALG", "HS256")


def _access_ttl_minutes() -> int:
    return int(_get_env("JWT_ACCESS_TTL_MIN", "15"))


def _refresh_ttl_days() -> int:
    return int(_get_env("JWT_REFRESH_TTL_DAYS", "7"))


def _build_token(subject: str, token_type: str, ttl: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": secrets.token_hex(16),
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=_jwt_alg())


def create_access_token(subject: str) -> str:
    return _build_token(
        subject=subject,
        token_type="access",
        ttl=timedelta(minutes=_access_ttl_minutes()),
    )


def create_refresh_token(subject: str) -> str:
    return _build_token(
        subject=subject,
        token_type="refresh",
        ttl=timedelta(days=_refresh_ttl_days()),
    )


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    payload = jwt.decode(token, _jwt_secret(), algorithms=[_jwt_alg()])
    token_type = payload.get("type")
    if token_type != expected_type:
        raise jwt.InvalidTokenError(
            f"Invalid token type: expected '{expected_type}', got '{token_type}'"
        )
    return payload


def access_expires_in_seconds() -> int:
    return _access_ttl_minutes() * 60
