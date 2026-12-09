# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from core.Connection import connect_write
from core.DebugLog import log_error

def check_users_table() -> dict:
    try:
        with connect_write() as conn:
            with conn.cursor() as cursor:
                cursor.execute("CREATE TABLE IF NOT EXISTS users ("
                               "id SERIAL PRIMARY KEY,"
                               "username TEXT NOT NULL UNIQUE,"
                               "password TEXT NOT NULL,"
                               "is_admin BOOLEAN NOT NULL DEFAULT FALSE"
                               ");")
                cursor.execute("CREATE TABLE IF NOT EXISTS sessions ("
                                "token_hash TEXT PRIMARY KEY,"
                                "user_id INTEGER NOT NULL REFERENCES users(id) "
                                "ON DELETE CASCADE,"
                                "expires_at TIMESTAMPTZ NOT NULL"
                                ");")
                cursor.execute(
                    "REVOKE ALL ON public.users, public.sessions "
                    "FROM ai_read, PUBLIC;"
                )
                return {"ok": True}

    except psycopg.Error as e:
        log_error(f"Database error: {e}")
        raise
