# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from argon2 import PasswordHasher
from getpass import getpass
from core.SQLAuth import require_admin
from core.DebugLog import log_error
from core.Connection import connect_write
from fastapi import HTTPException
from http import HTTPStatus

def add_new_user(
    admin_username: str | None = None,
    admin_password: str | None = None,
    new_username: str | None = None,
    new_password: str | None = None,
    confirm_password: str | None = None,
    is_admin: bool = False
) -> dict:
    ph = PasswordHasher()
    interactive = (
        admin_username is None
        and admin_password is None
        and new_username is None
        and new_password is None
        and confirm_password is None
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
        with connect_write() as conn:
            with conn.cursor() as cursor:
                if interactive:
                    while True:
                        new_username = input("Add new username: ").strip()
                        new_password = getpass("Add new password: ")
                        confirm_password = getpass("Confirm new password: ")
                        new_username = (new_username or "").strip()
                        if not new_username:
                            print("Username cannot be empty")
                            continue
                        if new_password != confirm_password:
                            print("Passwords do not match.")
                            continue
                        if not new_password:
                            print("Password cannot be empty")
                            continue
                        cursor.execute(
                            'SELECT 1 FROM users WHERE username = %s',
                            (new_username,)
                        )
                        row = cursor.fetchone()
                        if row:
                            print("Username already exists.")
                            continue
                        is_admin = input("Do you want to add admin rights? (y/n): ").strip().lower()
                        is_admin = is_admin == "y"
                        hashed = ph.hash(new_password)
                        cursor.execute(
                            'INSERT INTO users (username, "password", is_admin) VALUES (%s, %s, %s)',
                            (new_username, hashed, is_admin)
                        )
                        print(f"Username {new_username} added.")
                        add_more = input("Do you want to add more? (y/n): ").strip().lower()
                        if add_more != "y":
                            return {"ok": True,"username": new_username}
                else:
                    new_username = (new_username or "").strip()
                    new_password = new_password or ""
                    confirm_password = confirm_password or ""
                    if not new_username:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="Username cannot be empty"
                        )
                    if new_password != confirm_password:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="Passwords do not match"
                        )
                    if not new_password:
                        raise HTTPException(
                            status_code=HTTPStatus.BAD_REQUEST,
                            detail="Password cannot be empty"
                        )
                    cursor.execute(
                        'SELECT 1 FROM users WHERE username = %s',
                        (new_username,)
                    )
                    row = cursor.fetchone()
                    if row:
                        raise HTTPException(
                            status_code=HTTPStatus.CONFLICT,
                            detail="Username already exists"
                        )
                    hashed = ph.hash(new_password)
                    cursor.execute(
                        'INSERT INTO users (username, "password", is_admin) VALUES (%s, %s, %s)',
                        (new_username, hashed, is_admin)
                    )
                    return {
                        "ok": True,
                        "username": new_username,
                        "is_admin": is_admin
                    }
    except HTTPException as e:
        if interactive:
            return {"error": e.detail}
        raise

    except EOFError:
        if interactive:
            return {"error": "Input ended unexpectedly"}
        raise

    except KeyboardInterrupt:
        if interactive:
            return {"error": "Operation cancelled"}
        raise

    except RuntimeError as e:
        log_error(f"Error in add_new_user: {e}")
        if interactive:
            return {"error": str(e)}
        raise

    except psycopg.errors.UniqueViolation as e:
        if interactive:
            return {"error": "Username already exists"}
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="Username already exists"
        ) from e

    except psycopg.Error as e:
        log_error(f"Database error in add_new_user: {e}")
        if interactive:
            return {"error": str(e)}
        raise