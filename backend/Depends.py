# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: Apache-2.0

from http import HTTPStatus
from fastapi import HTTPException
from core.SQLuser import ask_user
from core.DebugLog import log_error

def verify_user(username: str, password: str) -> dict:
    try:
        res = ask_user(username=username, password=password)
        if not res.get("ok"):
            raise RuntimeError("Authentication failed")
        return res

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

def verify_admin(username: str, password: str) -> dict:
    try:
        res = verify_user(username, password)
        if res.get("user", {}).get("is_admin") is not True:
            raise HTTPException(
                status_code=HTTPStatus.FORBIDDEN,
                detail="Admin required"
            )
        return res

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise