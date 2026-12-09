# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import psycopg
from core.Connection import connect_write, connect_read
from core.DebugLog import log_error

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

def attribute_reader(cursor) -> str:
    attributes = []
    cursor.execute(
        "SELECT DISTINCT key, jsonb_typeof(value) AS data_type "
        "FROM public.products,"
        "jsonb_each("
        "CASE "
        "WHEN jsonb_typeof(attributes) = 'object' "
        "THEN attributes "
        "ELSE '{}'::jsonb "
        "END"
        ") "
        "ORDER BY key, data_type;"
    )
    for key, data_type in cursor.fetchall():
        attributes.append(f"{key}: {data_type}")
    return "\n".join(attributes)

def schema_reader() -> str:
    context = []
    tables = ["manufacturers", "categories", "products"]
    with connect_read() as conn:
        conn.read_only = True
        with conn.cursor() as cursor:
            for table in tables:
                context.append(f"\nTable: {table}")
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
                cursor.execute(
                    "SELECT pg_get_constraintdef(oid) "
                    "FROM pg_constraint "
                    "WHERE conrelid = CAST(%s AS regclass) "
                    "ORDER BY conname;", (f"public.{table}",)
                )
                for constraint in cursor.fetchall():
                    context.append(constraint[0])
            context.append("\nJSONB attributes:")
            context.append(attribute_reader(cursor))
    return "\n".join(context)