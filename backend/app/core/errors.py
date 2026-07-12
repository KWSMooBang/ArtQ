"""Standardized error responses.

Per docs/API_SPEC.md, errors are serialized as:
    { "error": { "code": "...", "message": "..." } }

These handlers translate FastAPI/Starlette HTTP errors and request-validation
errors into that envelope so clients see a single, consistent shape.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# Semantic error codes clients branch on (see frontend API_INTEGRATION.md — e.g. show
# EmptyView on NOT_FOUND). Unmapped statuses fall back to HTTP_<status>.
_STATUS_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL",
}


def _error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def _code_for(status_code: int) -> str:
    return _STATUS_CODES.get(status_code, f"HTTP_{status_code}")


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(code=_code_for(exc.status_code), message=str(exc.detail)),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_error_body(code="VALIDATION_ERROR", message=str(exc.errors())),
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
