import sqlite3
from functools import wraps
from pathlib import Path
from typing import Any, Callable, TypeVar

import jwt
from flask import Flask, g, jsonify, request

from jwt_utils import (
    access_expires_in_seconds,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from password_utils import verify_password


DB_PATH = Path("data/app.sqlite3")
app = Flask(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _error(status_code: int, error: str, message: str):
    return jsonify({"error": error, "message": message}), status_code


def _extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    return auth_header[len("Bearer ") :].strip()


def jwt_required(func: F) -> F:
    @wraps(func)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return _error(401, "unauthorized", "Missing Bearer access token")
        try:
            payload = decode_token(token, expected_type="access")
        except jwt.PyJWTError:
            return _error(401, "unauthorized", "Invalid or expired access token")

        user_id = payload.get("sub")
        if not user_id:
            return _error(401, "unauthorized", "Token missing subject")

        g.current_user_id = int(user_id)
        return func(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


@app.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    account = (data.get("account") or "").strip()
    password = data.get("password") or ""

    if not account or not password:
        return _error(422, "validation_error", "'account' and 'password' are required")

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, account, password_hash FROM users WHERE account = ?",
            (account,),
        ).fetchone()
    finally:
        conn.close()

    if row is None or not verify_password(password, row["password_hash"]):
        return _error(401, "invalid_credentials", "Invalid account or password")

    user_id = str(row["id"])
    access_token = create_access_token(user_id)
    refresh_token = create_refresh_token(user_id)
    return jsonify(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": access_expires_in_seconds(),
            "user": {"id": row["id"], "account": row["account"]},
        }
    )


@app.post("/auth/refresh")
def refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = (data.get("refresh_token") or "").strip()
    if not refresh_token:
        return _error(422, "validation_error", "'refresh_token' is required")

    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except jwt.PyJWTError:
        return _error(401, "unauthorized", "Invalid or expired refresh token")

    user_id = payload.get("sub")
    if not user_id:
        return _error(401, "unauthorized", "Token missing subject")

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, account FROM users WHERE id = ?",
            (int(user_id),),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return _error(401, "unauthorized", "User no longer exists")

    new_access = create_access_token(str(row["id"]))
    new_refresh = create_refresh_token(str(row["id"]))
    return jsonify(
        {
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "Bearer",
            "expires_in": access_expires_in_seconds(),
        }
    )


@app.get("/auth/me")
@jwt_required
def me():
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, account FROM users WHERE id = ?",
            (g.current_user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return _error(401, "unauthorized", "User no longer exists")

    return jsonify({"id": row["id"], "account": row["account"]})


@app.get("/app")
@jwt_required
def app_page():
    return jsonify({"ok": True, "message": "Access granted to protected endpoint"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
