# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from psycopg import sql
from getpass import getpass
from argon2 import PasswordHasher
from core.SQLAuth import require_admin
from core.DebugLog import log_error
from core.Connection import connect_write
from fastapi import HTTPException
from http import HTTPStatus

def update_user(
    target_username: str | None = None,
    new_username: str | None = None,
    new_password: str | None = None,
    confirm_password: str | None = None,
    is_admin: bool | None = None,
    admin_username: str | None = None,
    admin_password: str | None = None,
    confirm: bool = True,
) -> dict:
    ph = PasswordHasher()
    interactive = (
        admin_username is None
        and admin_password is None
        and target_username is None
        and new_username is None
        and new_password is None
        and confirm_password is None
        and is_admin is None
    )
    try:
        auth = require_admin(
            admin_username=admin_username,
            admin_password=admin_password,
            interactive=interactive
        )
        if not auth.get("ok"):
            if interactive:
                return auth
            raise RuntimeError("Invalid authentication response")
        auth_username = auth.get("auth", {}).get("username")
        if interactive:
            target_username = input("Username to update: ").strip()
            print("Leave empty if no change")
            new_username = input("New username: ").strip()
            print("Leave empty if no change")
            new_password = getpass("New password: ")
            if new_password:
                confirm_password = getpass("Confirm password: ")
            admin_answer = input("Change admin status? (y/n/empty = no change): ").strip().lower()
            if admin_answer == "y":
                is_admin = True
            elif admin_answer == "n":
                is_admin = False
            else:
                is_admin = None
        else:
            target_username = (target_username or "").strip()
            new_username = (new_username or "").strip()
            new_password = (new_password or "")
        if not target_username:
            return {"error": "Missing target username"}
        if target_username == auth_username and is_admin is False:
            return {"error": "Admin cannot remove own admin rights"}
        sets = []
        params = []
        if new_username:
            sets.append(sql.SQL("username = %s"))
            params.append(new_username)
        if new_password:
            if new_password != confirm_password:
                return {"error": "Passwords do not match"}
            password_hash = ph.hash(new_password)
            sets.append(sql.SQL('"password" = %s'))
            params.append(password_hash)
        if is_admin is not None:
            sets.append(sql.SQL("is_admin = %s"))
            params.append(is_admin)
        if not sets:
            return {"error": "Nothing to update"}
        if interactive:
            answer = input(
                f"Update user '{target_username}' with {len(sets)} change(s)? (y/n): "
            ).strip().lower()
            if answer != "y":
                return {"error": "Cancelled"}
        elif not confirm:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Confirmation required"
            )
        with connect_write() as conn:
            with conn.cursor() as cursor:
                params.append(target_username)
                update_sql = (
                    sql.SQL("UPDATE users SET ")
                    + sql.SQL(", ").join(sets)
                    + sql.SQL(" WHERE username = %s ")
                    + sql.SQL("RETURNING id, username, is_admin;")
                )
                cursor.execute(update_sql, tuple(params))
                row = cursor.fetchone()
                if not row:
                    raise HTTPException(
                        status_code=HTTPStatus.NOT_FOUND,
                        detail="User not found"
                    )
                columns = [column[0] for column in cursor.description]
                if new_password:
                    cursor.execute(
                        "DELETE FROM sessions WHERE user_id = %s",
                        (row[0],)
                    )
                return {
                    "ok": True,
                    "updated": dict(zip(columns, row))
                }

    except HTTPException as e:
        if interactive:
            return {"error": e.detail}
        raise

    except KeyboardInterrupt:
        if interactive:
            return {"error": "Cancelled"}
        raise

    except psycopg.errors.UniqueViolation as e:
        if interactive:
            return {"error": "Username already exists"}

        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="Username already exists"
        ) from e

    except psycopg.Error as e:
        log_error(f"Database error: {e}")
        if interactive:
            return {"error": str(e)}
        raise

    except Exception as e:
        log_error(f"Unexpected error in update_user: {e}")
        if interactive:
            return {"error": str(e)}
        raise