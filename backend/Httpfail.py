from http import HTTPStatus
from fastapi import Request
from fastapi.responses import JSONResponse
from core.DebugLog import log_error


async def raise_for_error(request: Request, exc: Exception) -> JSONResponse:
    log_error(f"{request.method} {request.url.path}: {exc}")
    status = HTTPStatus.INTERNAL_SERVER_ERROR
    return JSONResponse(status_code=status.value, content={"detail": status.phrase})