# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from argon2 import PasswordHasher, exceptions
from getpass import getpass
from core.DebugLog import log_error, current_user
from core.Connection import connect_write
from core.CheckDB import check_users_table
from fastapi import HTTPException
from http import HTTPStatus

def ask_user(
    username: str | None = None,
    password: str | None = None,
    booth_username: str | None = None,
    booth_password: str | None = None,
    booth_confirm: str | None = None
) -> dict:
    ph = PasswordHasher()
    interactive = (
        username is None and password is None and
        booth_username is None and booth_password is None and
        booth_confirm is None
    )
    try:
        check = check_users_table()
        if "error" in check:
            if interactive:
                return check
            raise RuntimeError("Database initialization failed")
        with connect_write() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM users")
                user_count = cursor.fetchone()[0]
        if user_count == 0:
            if not interactive:
                raise HTTPException(
                    status_code=HTTPStatus.FORBIDDEN,
                    detail="Initial admin must be created locally"
                )
            with connect_write() as conn:
                with conn.cursor() as cursor:
                    print("User list is empty")
                    while True:
                        booth_username = input("Please add new username: ").strip()
                        booth_password = getpass("Please add new password: ")
                        booth_confirm = getpass("Confirm password: ")

                        if booth_password != booth_confirm:
                            print("Passwords do not match")
                            continue
                        if not booth_username:
                            print("Username cannot be empty")
                            continue
                        if not booth_password:
                            print("Password cannot be empty")
                            continue

                        hashed = ph.hash(booth_password)
                        cursor.execute(
                            'INSERT INTO users (username, "password", is_admin) VALUES (%s, %s, %s);',
                            (booth_username, hashed, True)
                        )
                        print(f"Username {booth_username} added.")
                        break
        if interactive:
            with connect_write() as conn:
                with conn.cursor() as cursor:
                    while True:
                        username = input("Username: ").strip()
                        password = getpass("Password: ")
                        if not username:
                            print("Username cannot be empty")
                            continue
                        if not password:
                            print("Password cannot be empty")
                            continue
                        cursor.execute(
                            'SELECT "password", is_admin, id FROM users WHERE username = %s',
                            (username,)
                        )
                        row = cursor.fetchone()
                        if not row:
                            print("Cannot find user in database.")
                            continue
                        stored_hash = row[0]
                        try:
                            ph.verify(stored_hash, password)
                            current_user.set(username)
                            return {
                                "ok": True,
                                "username": username,
                                "user": {"is_admin": bool(row[1])},
                                "user_id": row[2],
                            }

                        except (
                            exceptions.VerifyMismatchError,
                            exceptions.VerificationError
                        ):
                            print("Wrong username or password.")
                            log_error("Wrong username or password")
                            continue

        else:
            if not username or not str(username).strip():
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail="Missing username"
                )
            if not password:
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail="Missing password"
                )
            username = username.strip()
            with connect_write() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        'SELECT "password", is_admin, id FROM users WHERE username = %s',
                        (username,)
                    )
                    row = cursor.fetchone()
            if not row:
                raise HTTPException(
                    status_code=HTTPStatus.UNAUTHORIZED,
                    detail="Wrong username or password"
                )
            stored_hash = row[0]
            try:
                ph.verify(stored_hash, password)
                current_user.set(username)
                return {
                    "ok": True,
                    "username": username,
                    "user": {
                        "is_admin": bool(row[1])},
                    "user_id": row[2],
                }

            except exceptions.VerifyMismatchError:
                log_error("Wrong username or password")
                raise HTTPException(
                    status_code=HTTPStatus.UNAUTHORIZED,
                    detail="Wrong username or password"
                )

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
            return {"error": "Cancelled"}
        raise

    except psycopg.Error as e:
        log_error(f"Error in ask_user: {e}")
        if interactive:
            return {"error": str(e)}
        raise