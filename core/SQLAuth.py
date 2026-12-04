# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: Apache-2.0

from http import HTTPStatus
from fastapi import HTTPException
from core.SQLuser import ask_user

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