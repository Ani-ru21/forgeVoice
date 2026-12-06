"""Domain exceptions and FastAPI error handlers."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


class ForgeVoiceError(Exception):
    """Base application error carrying an HTTP status code and machine-readable code."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "forgevoice_error",
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class ResourceNotFoundError(ForgeVoiceError):
    """Raised when a requested session, source, or proposed action does not exist."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message,
            code="resource_not_found",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ActionStateError(ForgeVoiceError):
    """Raised when an invalid approval/rejection state transition is attempted."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message,
            code="invalid_action_state",
            status_code=status.HTTP_409_CONFLICT,
        )


class GeminiServiceError(ForgeVoiceError):
    """Safe, user-facing error raised when Gemini generation cannot complete."""


class DocumentIngestionError(ForgeVoiceError):
    """Raised when a document cannot be safely parsed or indexed."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message,
            code="document_ingestion_error",
            status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
        )


class GitHubIntegrationError(ForgeVoiceError):
    """Safe, user-facing error raised by the GitHub Issues integration."""


def _error_payload(
    request: Request,
    *,
    code: str,
    message: str,
    details: object | None = None,
) -> dict[str, object]:
    request_id = getattr(request.state, "request_id", None)
    payload: dict[str, object] = {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
        }
    }
    if details is not None:
        payload["error"]["details"] = details  # type: ignore[index]
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent structured error handlers to the FastAPI app."""

    @app.exception_handler(ForgeVoiceError)
    async def handle_domain_error(
        request: Request, exc: ForgeVoiceError
    ) -> JSONResponse:
        logger.warning(
            "Domain error: %s",
            exc.message,
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "path": request.url.path,
                "method": request.method,
                "status_code": exc.status_code,
            },
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, code=exc.code, message=exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=getattr(
                status,
                "HTTP_422_UNPROCESSABLE_CONTENT",
                422,
            ),
            content=_error_payload(
                request,
                code="validation_error",
                message="Request validation failed.",
                details=exc.errors(),
            ),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                request,
                code="http_error",
                message=str(exc.detail),
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "Unhandled server exception",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "path": request.url.path,
                "method": request.method,
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            },
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                request,
                code="internal_server_error",
                message="An unexpected internal error occurred.",
            ),
        )
