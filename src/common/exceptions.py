"""Shared exception hierarchy for API errors."""

from typing import Any


class AppError(Exception):
    """Base application exception mapped to a structured HTTP response."""

    status_code: int = 500
    error_code: str = "APP_ERROR"

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class ValidationError(AppError):
    """Raised when user input fails validation rules."""

    status_code = 422
    error_code = "VALIDATION_ERROR"


class NotFoundError(AppError):
    """Raised when a requested resource is not found."""

    status_code = 404
    error_code = "NOT_FOUND"


class ExternalServiceError(AppError):
    """Raised when an upstream dependency fails."""

    status_code = 502
    error_code = "EXTERNAL_SERVICE_ERROR"
