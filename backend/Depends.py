# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

from http import HTTPStatus
from fastapi import HTTPException
from core.SQLuser import ask_user
from core.DebugLog import log_error
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from core.SQLcoder import sql_driver, load_model
from threading import Lock

bearer = HTTPBearer(auto_error=False)
llm_lock = Lock()
llm = None

def verify_user(username: str, password: str) -> dict:
    try:
        res = ask_user(username=username, password=password)
        if not res.get("ok"):
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="Authentication failed"
            )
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

def get_session_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Missing session token"
        )
    return credentials.credentials

def run_sql(question: str, on_event=None) -> dict:
    global llm
    with llm_lock:
        if llm is None:
            llm = load_model()
        return sql_driver(
            llm,
            question=question,
            on_event=on_event
        )