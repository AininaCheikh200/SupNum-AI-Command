"""One JSON problem envelope for every bridge error.

The shape is intentionally compatible with all three consumers:

* the draft contract's ``Error`` schema (``type``/``title``/``status``/``detail``),
* the worker client (``error.code`` / ``error.message`` or top-level ``detail``),
* the dashboard client (``error.message`` / ``error.code``).

Secrets are never included: validation errors report field locations only, never
Pydantic's raw ``input`` values (which may contain credentials).
"""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

STATUS_TITLES = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    409: "Conflict",
    410: "Gone",
    422: "Unprocessable Entity",
    503: "Service Unavailable",
}


class ApiProblem(Exception):
    """A bridge error with a stable machine-readable code."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        detail: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.detail = detail or message
        self.headers = headers or {}


def problem_body(
    status: int,
    code: str,
    message: str,
    *,
    detail: str | None = None,
    instance: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the shared error envelope."""
    title = STATUS_TITLES.get(status, HTTPStatus(status).phrase if status in HTTPStatus._value2member_map_ else "Error")
    body: dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
            "type": "about:blank",
            "title": title,
            "status": status,
            "detail": detail or message,
            "instance": instance,
        },
        "detail": detail or message,
        "code": code,
        "status": status,
    }
    if extra:
        body.update(extra)
    return body


def problem_response(
    status: int,
    code: str,
    message: str,
    *,
    detail: str | None = None,
    instance: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=problem_body(status, code, message, detail=detail, instance=instance),
        headers=headers,
    )


def _api_problem_handler(request: Request, exc: ApiProblem) -> JSONResponse:
    return problem_response(
        exc.status,
        exc.code,
        exc.message,
        detail=exc.detail,
        instance=request.url.path,
        headers=exc.headers,
    )


def _http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        410: "GONE",
        422: "VALIDATION_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }.get(exc.status_code, "HTTP_ERROR")
    detail = str(exc.detail)
    return problem_response(
        exc.status_code,
        code,
        detail,
        detail=detail,
        instance=request.url.path,
        headers=dict(exc.headers or {}),
    )


def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Only field paths: ``input`` may contain a credential or enrollment token.
    fields = [".".join(str(part) for part in error.get("loc", ())) for error in exc.errors()]
    return problem_response(
        422,
        "VALIDATION_ERROR",
        "Request validation failed",
        detail="Invalid request fields: " + ", ".join(fields),
        instance=request.url.path,
    )


def install_exception_handlers(application: FastAPI) -> None:
    application.add_exception_handler(ApiProblem, _api_problem_handler)
    application.add_exception_handler(StarletteHTTPException, _http_exception_handler)
    application.add_exception_handler(RequestValidationError, _validation_handler)
