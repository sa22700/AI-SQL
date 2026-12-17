# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

from pglast import ast, parse_sql
from pglast.parser import ParseError
from core.DebugLog import log_error

ALLOWED_FUNCTIONS = {
    "count", "sum", "avg", "min", "max",
    "round", "abs", "lower", "upper",
    "length", "trim", "btrim", "concat",
    "jsonb_typeof", "jsonb_extract_path_text"
}

def clean_rows(rows) -> str:
    try:
        if not isinstance(rows, list) or not rows:
            return "No results"
        lines = []
        for row in rows:
            if isinstance(row, list):
                lines.append(" | ".join(str(cell) for cell in row))
            else:
                lines.append(str(row))
        return "\n".join(lines)

    except Exception as e:
        log_error(str(e))
        return str(e)

def validate_sql(statement, allowed_tables: set[str]) -> None:
    nodes = [statement]
    while nodes:
        node = nodes.pop()
        if isinstance(node, tuple):
            nodes.extend(node)
            continue
        if not isinstance(node, ast.Node):
            continue
        if isinstance(node, ast.SelectStmt):
            if node.intoClause:
                raise ValueError("SELECT INTO is not allowed")
            if node.lockingClause:
                raise ValueError("Row locking is not allowed")
            if node.withClause:
                raise ValueError("CTE queries are not allowed")
        elif isinstance(node, ast.RangeVar):
            if node.catalogname is not None:
                raise ValueError("Database qualification is not allowed")
            if node.schemaname not in (None, "public"):
                raise ValueError("Schema is not allowed")
            if node.relname not in allowed_tables:
                raise ValueError("Table is not allowed")
        elif isinstance(node, ast.FuncCall):
            names = [part.sval for part in node.funcname]
            if names[:-1] not in ([], ["pg_catalog"]):
                raise ValueError("Function schema is not allowed")
            if names[-1] not in ALLOWED_FUNCTIONS:
                raise ValueError("Function is not allowed")
        elif isinstance(node, ast.RangeFunction):
            raise ValueError("Table functions are not allowed")
        for field in node:
            value = getattr(node, field)
            if isinstance(value, (ast.Node, tuple)):
                nodes.append(value)

def clean_sql(raw_text: str, allowed_tables: set[str]) -> str:
    try:
        if not isinstance(raw_text, str):
            return ""
        sql_query = raw_text.strip().strip("`").strip()
        if sql_query.lower().startswith("sql:"):
            sql_query = sql_query[4:].strip()
        if not sql_query or len(sql_query) > 16000:
            return ""
        statements = parse_sql(sql_query)
        if len(statements) != 1:
            raise ValueError("Only one SQL statement is allowed")
        statement = statements[0].stmt
        if not isinstance(statement, ast.SelectStmt):
            raise ValueError("Only SELECT queries are allowed")
        validate_sql(statement, allowed_tables)
        return sql_query.removesuffix(";").strip()

    except (ParseError, ValueError) as e:
        log_error(f"SQL validation failed: {e}")
        return ""