# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import os
import psycopg
from contextlib import redirect_stderr
from llama_cpp import Llama
from core.Connection import connect_read
from core.DebugLog import log_error
from ui.Utils import clean_sql
from fastapi import HTTPException
from http import HTTPStatus
from core.SchemaBuilder import schema_reader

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
        verbose=False,
    )

def generate_sql(
    llm: Llama,
    messages: list,
    prompt: str,
    expected_status: str | None = None,
    on_event=None
) -> tuple[str, str]:
    for use_chat in (True, False):
        try:
            if use_chat:
                generator = llm.create_chat_completion
                generator_input = messages
            else:
                generator = llm
                generator_input = prompt

            if on_event:
                on_event("start", "")
            output = generator(
                generator_input,
                temperature=0.0,
                max_tokens=256,
                stop=["```", "\n\n", "Question:", "Answer:"],
                stream=True
            )
            parts = []
            finish_reason = None
            for chunk in output:
                if not chunk["choices"]:
                    continue
                choice = chunk["choices"][0]
                if use_chat:
                    text = choice.get("delta", {}).get("content")
                else:
                    text = choice.get("text")
                if text:
                    parts.append(text)
                    if on_event:
                        on_event("delta", text)
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
            if finish_reason == "length":
                raise RuntimeError("SQL generation exceeded token limit")
            if finish_reason != "stop":
                raise RuntimeError("SQL generation did not complete")
            response = "".join(parts)
            status, _, sql_text = response.strip().partition("\n")
            status = status.strip().upper()
            if status not in ("NEW", "CONTINUE"):
                raise RuntimeError("Invalid conversation status")
            if expected_status and status != expected_status:
                raise RuntimeError("Conversation status changed")
            sql_query = clean_sql(sql_text)
            if not sql_query:
                raise RuntimeError("Model did not return valid SQL")
            if not sql_query.lstrip().casefold().startswith("select "):
                raise RuntimeError("Only SELECT queries are allowed")
            return status, sql_query

        except Exception as e:
            if on_event:
                on_event("discard", "")
            if not use_chat:
                raise
            log_error(f"Chat generation failed, using fallback: {e}")

def sql_driver(
    llm: Llama,
    question: str | None = None,
    history: list | None = None,
    on_event=None
) -> dict:
    interactive = question is None
    max_tries = 3
    focus_errors = "42601", "42703", "42P01", "42803", "42702", "42883"
    try:
        prompt_path = os.getenv("SQL_PROMPT")
        if not prompt_path:
            raise RuntimeError("SQL_PROMPT environment variable is not set")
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
        if not prompt:
            raise RuntimeError("SQL prompt file is empty")
        context = schema_reader()
        if not context:
            raise RuntimeError("Database schema is empty")
        conversation = ""
        messages = [{
            "role": "system",
            "content": f"{prompt}\n\nDatabase schema:\n{context}"
        }]
        if history:
            for item in history:
                conversation += (
                    f"Previous question: {item['question']}\n"
                    f"Previous SQL: {item['sql']}\n\n"
                )
                messages.append({
                    "role": "user",
                    "content": item["question"]
                })
                messages.append({
                    "role": "assistant",
                    "content": f"{item['status']}\n{item['sql']}"
                })
        messages.append({
            "role": "user",
            "content": question
        })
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
        generated_messages = messages
        conversation_status = None
        for tries in range(max_tries):
            with (open(os.devnull, "w") as devnull,
                  redirect_stderr(devnull)):
                conversation_status, sql_query = generate_sql(
                    llm,
                    generated_messages,
                    generated_prompt,
                    conversation_status,
                    on_event,
                )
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
                        "sql": sql_query,
                        "status": conversation_status
                    })
                return {
                    "sql": sql_query,
                    "columns": columns,
                    "rows": rows
                }

            except psycopg.Error as e:
                if on_event:
                    on_event("discard", "")
                if e.sqlstate not in focus_errors or tries == max_tries - 1:
                    raise
                log_error(f"SQL correction attempt {tries + 1}: {e}")
                correction = (
                    f"PostgreSQL error:\n"
                    f"{e.diag.message_primary or str(e)}\n\n"
                    f"Correct the previous SQL query.\n"
                    f"Preserve the original question's intent.\n"
                    f"Return {conversation_status} on the first line.\n"
                    f"Return only valid SELECT SQL on the following lines."
                )
                generated_prompt = (
                    f"{full_prompt}{conversation_status}\n{sql_query}\n\n"
                    f"{correction}\n"
                    f"Response:\n"
                )
                generated_messages = messages + [
                    {
                        "role": "assistant",
                        "content": f"{conversation_status}\n{sql_query}"
                    },
                    {
                        "role": "user",
                        "content": correction
                    }
                ]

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