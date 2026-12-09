# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

from fastapi import FastAPI, HTTPException, Depends
from backend.Backbase import (
    LoginRequest, LoginResponse,
    AskRequest, AskResponse,
    AddUserRequest, AddUserResponse,
    DeleteUserRequest, DeleteUserResponse,
    DatabaseRequest, DatabaseResponse,
    DeletePartRequest, DeletePartResponse,
    UpdatePartRequest, UpdatePartResponse,
    UpdateUserRequest, UpdateUserResponse
)
from core.AddUser import add_new_user
from core.SQLcreate import database
from core.DelUser import delete_user
from core.DelParts import delete_part
from core.UpdParts import update_part
from core.UpdUser import update_user
from backend.Depends import verify_user, verify_admin, get_session_token, run_sql
from backend.Httpfail import raise_for_error
from core.DebugLog import log_error
from core.SQLAuth import create_session, verify_session, delete_session
import json
from queue import Queue
from threading import Thread
from contextvars import copy_context
from fastapi.responses import StreamingResponse
from fastapi.encoders import jsonable_encoder

app = FastAPI(debug=False, exception_handlers={Exception: raise_for_error})

@app.get("/health")
def health() -> dict:
    return {"ok": True}

@app.post("/login", response_model=LoginResponse)
def login(req: LoginRequest) -> dict:
    try:
        out = verify_user(req.username, req.password)
        out["token"] = create_session(out["user_id"])
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.post("/logout")
def logout(token: str = Depends(get_session_token)) -> dict:
    return delete_session(token)

@app.post("/aisql", response_model=AskResponse)
def aisql(req: AskRequest, token: str = Depends(get_session_token)) -> dict:
    try:
        verify_session(token)
        return run_sql(req.question)

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.post("/aisql/stream")
def aisql_stream(req: AskRequest,token: str = Depends(get_session_token)) -> StreamingResponse:
    verify_session(token)
    if not req.question.strip():
        raise HTTPException(400, "Question cannot be empty")
    events = Queue()
    context = copy_context()

    def send(event, data):
        events.put(json.dumps({
            "event": event,
            "data": jsonable_encoder(data)
        }, ensure_ascii=False, allow_nan=False) + "\n")

    def generate():
        try:
            result = run_sql(req.question, send)
            send("result", AskResponse(**result))

        except HTTPException as e:
            send("error", e.detail)

        except Exception as e:
            log_error(str(e))
            send("error", "Internal server error")

        finally:
            events.put(None)

    def stream():
        Thread(target=context.run, args=(generate,)).start()
        for event in iter(events.get, None):
            yield event
    return StreamingResponse(
        stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store"}
    )

@app.post("/add_user", response_model=AddUserResponse)
def add_user(req: AddUserRequest) -> dict:
    try:
        verify_admin(req.username, req.password)
        out = add_new_user(
            admin_username=req.username,
            admin_password=req.password,
            new_username=req.new_username,
            new_password=req.new_password,
            confirm_password=req.confirm_password,
            is_admin=req.is_admin
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.post("/delete_user", response_model=DeleteUserResponse)
def delete_user_endpoint(req: DeleteUserRequest) -> dict:
    try:
        verify_admin(req.username, req.password)
        out = delete_user(
            admin_username=req.username,
            admin_password=req.password,
            username=req.username_to_delete,
            confirm=req.confirm,
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.post("/database", response_model=DatabaseResponse)
def database_endpoint(req: DatabaseRequest) -> dict:
    try:
        verify_admin(req.username, req.password)
        out = database(
            admin_username=req.username,
            admin_password=req.password,
            product_name=req.product_name,
            product_number=req.product_number,
            manufacturer=req.manufacturer,
            category=req.category,
            price=req.price,
            currency=req.currency,
            attributes=req.attributes
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.post("/delete_part", response_model=DeletePartResponse)
def delete_part_endpoint(req: DeletePartRequest) -> dict:
    try:
        verify_admin(req.username, req.password)
        out = delete_part(
            product_id=req.product_id,
            admin_username=req.username,
            admin_password=req.password,
            confirm=req.confirm
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.put("/update_part", response_model=UpdatePartResponse)
def update_part_endpoint(req: UpdatePartRequest) -> dict:
    try:
        verify_admin(req.username,req.password)
        out = update_part(
            product_id=req.product_id,
            product_name=req.product_name,
            product_number=req.product_number,
            manufacturer=req.manufacturer,
            category=req.category,
            price=req.price,
            admin_username=req.username,
            admin_password=req.password,
            confirm=req.confirm
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise

@app.put("/update_user", response_model=UpdateUserResponse)
def update_user_endpoint(req: UpdateUserRequest) -> dict:
    try:
        verify_admin(req.username, req.password)
        out = update_user(
            target_username=req.target_username,
            new_username=req.new_username,
            new_password=req.new_password,
            confirm_password=req.confirm_password,
            is_admin=req.is_admin,
            admin_username=req.username,
            admin_password=req.password,
            confirm=req.confirm,
        )
        return out

    except HTTPException:
        raise

    except Exception as e:
        log_error(str(e))
        raise
