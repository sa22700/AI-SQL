# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import secrets
import hashlib
from http import HTTPStatus
from fastapi import HTTPException
from core.SQLuser import ask_user
from core.Connection import connect_write
from core.DebugLog import current_user

def require_admin(
    admin_username: str | None = None,
    admin_password: str | None = None,
    interactive: bool = False,
) -> dict:
    if interactive:
        auth = ask_user()
    else:
        admin_username = (admin_username or "").strip()
        admin_password = admin_password or ""
        if not admin_username:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Missing username"
            )
        if not admin_password:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Missing password"
            )
        auth = ask_user(
            username=admin_username,
            password=admin_password
        )
    if not auth.get("ok"):
        if interactive:
            return {"error": auth.get("error", "Login failed")}
        raise RuntimeError("Invalid authentication response")
    if auth.get("user", {}).get("is_admin") is not True:
        if interactive:
            return {"error": "Admin required"}

        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Admin required"
        )

    return {
        "ok": True,
        "auth": auth
    }

def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha512(token.encode()).hexdigest()
    with connect_write() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO sessions (
                    token_hash, user_id, expires_at)
                VALUES (%s, %s, NOW() + INTERVAL '8 hours')
            """, (token_hash, user_id))
    return token

def verify_session(token: str) -> dict:
    token_hash = hashlib.sha512(token.encode()).hexdigest()
    with connect_write() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT users.username, users.is_admin
                FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = %s
                    AND sessions.expires_at > NOW()
            """, (token_hash,))
            row = cursor.fetchone()
    if not row:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    current_user.set(row[0])
    return {
        "ok": True,
        "username": row[0],
        "user": {
            "is_admin": bool(row[1])
        }
    }

def delete_session(token: str) -> dict:
    token_hash = hashlib.sha512(token.encode()).hexdigest()
    with connect_write() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                DELETE FROM sessions
                WHERE token_hash = %s
            """, (token_hash,))
    return {"ok": True}