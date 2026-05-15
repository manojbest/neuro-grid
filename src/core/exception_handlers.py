"""Map framework and HTTP errors to consistent JSON responses."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from core.logging import get_logger
from middleware.request_context import get_request_id
from schemas.common import ErrorDetail, ErrorEnvelope

log = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global handlers for cross-cutting error responses."""

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
        code = "http_error"
        if exc.status_code == 404:
            code = "not_found"
        elif exc.status_code == 403:
            code = "forbidden"
        elif exc.status_code == 401:
            code = "unauthorized"
        msg = exc.detail if isinstance(exc.detail, str) else "Request failed"
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code=code,
                message=msg,
                details=None if isinstance(exc.detail, str) else exc.detail,
                request_id=get_request_id(),
            )
        )
        return JSONResponse(status_code=exc.status_code, content=envelope.model_dump(mode="json"))

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="validation_error",
                message="Request validation failed",
                details=exc.errors(),
                request_id=get_request_id(),
            )
        )
        return JSONResponse(status_code=422, content=envelope.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def handle_unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.error("unhandled.exception", exc_info=exc)
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="internal_error",
                message="An unexpected error occurred",
                details=None,
                request_id=get_request_id(),
            )
        )
        return JSONResponse(status_code=500, content=envelope.model_dump(mode="json"))
