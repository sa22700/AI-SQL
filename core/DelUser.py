# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from core.SQLAuth import require_admin
from core.DebugLog import log_error
from core.Connection import connect_write
from fastapi import HTTPException
from http import HTTPStatus

def delete_user(
    admin_username: str | None = None,
    admin_password: str | None = None,
    username: str | None = None,
    confirm: bool = False
) -> dict:
    interactive = (
        admin_username is None
        and admin_password is None
        and username is None
    )
    try:
        auth_check = require_admin(
            admin_username=admin_username,
            admin_password=admin_password,
            interactive=interactive
        )
        if not auth_check.get("ok"):
            if interactive:
                return auth_check
            raise RuntimeError("Invalid authentication response")
        auth = auth_check["auth"]
        if interactive:
            while True:
                username = (input("Username to delete: ") or "").strip()
                if username:
                    break
        else:
            username = (username or "").strip()
            if not username:
                return {"error": "Username cannot be empty"}
        if username == auth.get("username"):
            return {"error": "Admin cannot delete itself"}
        if interactive:
            confirm_answer = (
                    input(f"Delete user '{username}'? (y/n): ") or "").strip().lower()
            if confirm_answer != "y":
                return {"error": "Cancelled"}
        else:
            if not confirm:
                return {"error": "Confirmation required"}
        with connect_write() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM public.users WHERE username = %s",
                    (username,)
                )
                if cursor.rowcount == 0:
                    raise HTTPException(
                        status_code=HTTPStatus.NOT_FOUND,
                        detail="User not found"
                    )
                return {
                    "ok": True,
                    "deleted": username
                }

    except HTTPException as e:
        if interactive:
            return {"error": e.detail}
        raise

    except EOFError:
        return {"error": "Input ended unexpectedly"}

    except KeyboardInterrupt:
        return {"error": "Cancelled"}

    except RuntimeError as e:
        log_error(f"Error in delete_user: {e}")
        if interactive:
            return {"error": str(e)}
        raise

    except psycopg.Error as e:
        log_error(f"Database error: {e}")
        if interactive:
            return {"error": str(e)}
        raise