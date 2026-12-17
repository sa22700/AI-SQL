# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from psycopg import sql
from core.Connection import connect_write, connect_read
from core.DebugLog import log_error

EXCLUDED_TABLES = {
    "users",
    "sessions"
}

def schema_builder() -> dict:
    try:
        with connect_write() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "CREATE TABLE IF NOT EXISTS manufacturers ("
                        "id BIGSERIAL PRIMARY KEY,"
                        "name TEXT NOT NULL UNIQUE"
                    ");")
                cursor.execute(
                    "CREATE TABLE IF NOT EXISTS categories ("
                        "id BIGSERIAL PRIMARY KEY,"
                        "name TEXT NOT NULL UNIQUE"
                    ");")
                cursor.execute(
                    "CREATE TABLE IF NOT EXISTS products ("
                    "id BIGSERIAL PRIMARY KEY,"
                    "manufacturer_id BIGINT "
                    "REFERENCES manufacturers(id) "
                    "ON DELETE SET NULL,"
                    "category_id BIGINT "
                    "REFERENCES categories(id) "
                    "ON DELETE SET NULL,"
                    "product_name TEXT NOT NULL,"
                    "product_number TEXT,"
                    "price DOUBLE PRECISION "
                    "CHECK (price >= 0),"
                    "currency CHAR(3) NOT NULL "
                    "DEFAULT 'EUR',"
                    "attributes JSONB NOT NULL "
                    "DEFAULT '{}'::jsonb,"
                    "UNIQUE ("
                    "manufacturer_id,"
                    "product_number"
                    "));"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS "
                    "products_manufacturer_id "
                    "ON products (manufacturer_id);"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS "
                    "products_category_id "
                    "ON products (category_id);"
                )
                cursor.execute(
                    "GRANT SELECT ON "
                    "public.manufacturers,"
                    "public.categories,"
                    "public.products "
                    "TO ai_read;"
                )
        return {"ok": True}

    except psycopg.Error as e:
        log_error(f"Database error: {e}")
        raise

def attribute_reader(cursor, table: str, column: str) -> str:
    attributes = []
    cursor.execute(
        sql.SQL(
            "SELECT DISTINCT j.key, jsonb_typeof(j.value) "
            "FROM {} AS t "
            "CROSS JOIN LATERAL jsonb_each("
            "CASE "
            "WHEN jsonb_typeof(t.{}) = 'object' "
            "THEN t.{} "
            "ELSE '{{}}'::jsonb "
            "END"
            ") AS j "
            "ORDER BY 1, 2;"
        ).format(
            sql.Identifier("public", table),
            sql.Identifier(column),
            sql.Identifier(column)
        )
    )
    for key, data_type in cursor.fetchall():
        attributes.append(f"{key}: {data_type}")
    return "\n".join(attributes)

def schema_reader() -> tuple[str, set[str]]:
    context = []
    with connect_read() as conn:
        conn.read_only = True
        with conn.cursor() as cursor:
            tables = table_reader(cursor)
            for table in tables:
                context.append(f"\nTable: {table}")
                jsonb_columns = []
                cursor.execute(
                    "SELECT column_name, data_type, is_nullable "
                    "FROM information_schema.columns "
                    "WHERE table_schema = 'public' "
                    "AND table_name = %s "
                    "ORDER BY ordinal_position;", (table,)
                )
                for column, data_type, nullable in cursor.fetchall():
                    if nullable == "NO":
                        context.append(f"{column}: {data_type} NOT NULL")
                    else:
                        context.append(f"{column}: {data_type}")
                    if data_type == "jsonb":
                        jsonb_columns.append(column)
                cursor.execute(
                    "SELECT pg_get_constraintdef(oid) "
                    "FROM pg_constraint "
                    "WHERE conrelid = CAST(%s AS regclass) "
                    "ORDER BY conname;",
                    (sql.Identifier("public", table).as_string(conn),)
                )
                for constraint in cursor.fetchall():
                    context.append(constraint[0])
                for column in jsonb_columns:
                    attributes = attribute_reader(cursor, table, column)
                    if attributes:
                        context.append(f"\nJSONB {table}.{column}:")
                        context.append(attributes)
    return "\n".join(context), set(tables)

def table_reader(cursor) -> list[str]:
    cursor.execute(
        "SELECT c.relname "
        "FROM pg_catalog.pg_class c "
        "JOIN pg_catalog.pg_namespace n "
        "ON n.oid = c.relnamespace "
        "WHERE n.nspname = 'public' "
        "AND c.relkind IN ('r', 'p') "
        "AND NOT c.relispartition "
        "AND has_table_privilege(c.oid, 'SELECT') "
        "ORDER BY c.relname;"
    )

    return [
        row[0] for row in cursor.fetchall()
        if row[0] not in EXCLUDED_TABLES
    ]