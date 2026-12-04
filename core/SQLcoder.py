# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: Apache-2.0

import os
import psycopg
from contextlib import redirect_stderr
from llama_cpp import Llama
from core.Connection import connect_read
from core.DebugLog import log_error
from ui.Utils import clean_sql
from fastapi import HTTPException
from http import HTTPStatus

def load_model() -> Llama:
    model_path = os.getenv("LLM_MODEL")
    if not model_path:
        raise RuntimeError("LLM_MODEL environment variable is not set")
    return Llama(
        model_path=model_path,
        use_mmap=True,
        n_gpu_layers=-1,
        n_ctx=4096,
        use_mlock=True,
        verbose=False
    )

def sql_driver(
    llm: Llama,
    question: str | None = None,
    history: list | None = None
) -> dict:
    interactive = question is None
    max_tries = 3
    focus_errors = "42601", "42703", "42P01", "42803", "42702", "42883"
    try:
        prompt_path = os.getenv("SQL_PROMPT")
        schema_context = os.getenv("SCHEMA_CONTEXT")
        if not prompt_path:
            raise RuntimeError("SQL_PROMPT environment variable is not set")
        if not schema_context:
            raise RuntimeError("SCHEMA_CONTEXT environment variable is not set")
        if question is None:
            while True:
                question = (input("Type your SQL question: ") or "").strip()
                if question:
                    break
                print("Question cannot be empty.")
        else:
            question = (question or "").strip()
            if not question:
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail="Question cannot be empty"
                )
        with open(prompt_path, "r", encoding="utf-8") as file:
            prompt = file.read().strip()
        with open(schema_context, "r", encoding="utf-8") as file:
            context = file.read().strip()
        if not prompt:
            raise RuntimeError("SQL prompt file is empty")
        if not context:
            raise RuntimeError("Schema context file is empty")
        conversation = ""
        if history:
            for item in history:
                conversation += (
                    f"Previous question: {item['question']}\n"
                    f"Previous SQL: {item['sql']}\n\n"
                )
        full_prompt = (
            f"{prompt}\n\n"
            f"Database schema:\n"
            f"{context}\n\n"
            f"Conversation history:\n"
            f"{conversation}\n"
            f"Question: {question}\n"
            f"Response:\n"
        )
        generated_prompt = full_prompt
        conversation_status = "CONTINUE"
        for tries in range(max_tries):
            with (open(os.devnull, "w") as devnull,
                redirect_stderr(devnull)):
                output = llm(
                    generated_prompt,
                    temperature=0.0,
                    max_tokens=256,
                    echo=False,
                    stop=["```", "\n\n", "Question:", "Answer:"]
                )
                choice = output["choices"][0]
            if choice.get("finish_reason") == "length":
                raise RuntimeError("SQL generation exceeded token limit")
            status, _, sql_text = choice["text"].strip().partition("\n")
            status = status.strip().upper()
            if status not in ("NEW", "CONTINUE"):
                raise RuntimeError("Invalid conversation status")
            if tries == 0:
                conversation_status = status
            elif status != conversation_status:
                raise RuntimeError("Conversation status changed during SQL correction")
            sql_query = clean_sql(sql_text)
            if not sql_query:
                raise RuntimeError("Model did not return valid SELECT SQL")
            if not sql_query.lstrip().casefold().startswith("select "):
                raise RuntimeError("Only SELECT queries are allowed")
            try:
                with connect_read() as conn:
                    conn.read_only = True
                    with conn.cursor() as cursor:
                        cursor.execute(sql_query)
                        columns = [description[0] for description in cursor.description]
                        rows = [list(row) for row in cursor.fetchall()]
                if history is not None:
                    if conversation_status == "NEW":
                        history.clear()

                    history.append({
                        "question": question,
                        "sql": sql_query
                    })
                return {
                    "sql": sql_query,
                    "columns": columns,
                    "rows": rows
                }

            except psycopg.Error as e:
                if e.sqlstate not in focus_errors or tries == max_tries - 1:
                    raise
                log_error(f"SQL correction attempt {tries + 1}: {e}")
                generated_prompt = (
                    f"{full_prompt}{conversation_status}\n{sql_query}\n\n"
                    f"PostgreSQL error:\n"
                    f"{e.diag.message_primary or str(e)}\n\n"
                    f"Correct the previous SQL query.\n"
                    f"Preserve the original question's intent.\n"
                    f"Return {conversation_status} on the first line.\n"
                    f"Return only valid SELECT SQL on the following lines.\n"
                    f"Response:\n"
                )

    except HTTPException as e:
        if interactive:
            return {"error": e.detail}
        raise

    except FileNotFoundError as e:
        log_error(f"File error in sql_driver: {e}")
        if interactive:
            return {"error": str(e)}
        raise

    except KeyboardInterrupt:
        if interactive:
            return {"error": "Cancelled"}
        raise

    except RuntimeError as e:
        log_error(f"Error in sql_driver: {e}")
        if interactive:
            return {"error": str(e)}
        raise

    except psycopg.Error as e:
        log_error(f"Database error in sql_driver: {e}")
        if interactive:
            return {"error": str(e)}
        raise



    except Exception as e:
        log_error(f"Unexpected error in sql_driver: {e}")
        if interactive:
            return {"error": str(e)}
        raise