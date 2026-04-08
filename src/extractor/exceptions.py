"""Extractor-specific exception hierarchy."""

from src.common.exceptions import AppError


class ExtractorError(AppError):
    """Base exception for all extractor errors."""

    status_code = 422
    error_code = "EXTRACTOR_ERROR"


class EmptyOrCorruptedError(ExtractorError):
    """File is unreadable or has zero content."""

    status_code = 422
    error_code = "empty_or_corrupted"


class UnsupportedFileTypeError(ExtractorError):
    """File extension is not in the supported format list."""

    status_code = 422
    error_code = "unsupported_file_type"


class EncryptedFileError(ExtractorError):
    """File is encrypted or password-protected."""

    status_code = 422
    error_code = "action_required_unlock_or_export_pdf"


class ManualFallbackUnavailableError(ExtractorError):
    """Automated conversion failed and no manual PDF was provided."""

    status_code = 422
    error_code = "manual_fallback_unavailable"


class SizeOrComplexityLimitError(ExtractorError):
    """File exceeds configured size or complexity gates."""

    status_code = 413
    error_code = "size_or_complexity_limit"


class GeminiResponseError(ExtractorError):
    """Gemini API or model output failed after retry exhaustion."""

    status_code = 502
    error_code = "gemini_or_model_response_failure"


class ModeNotApplicableError(ExtractorError):
    """Requested mode is not valid for the input type."""

    status_code = 422
    error_code = "mode_not_applicable"


class StructuredOutputSchemaError(ExtractorError):
    """Structured JSON output failed schema validation after retries."""

    status_code = 422
    error_code = "structured_output_schema_error"


class MetadataValidationError(ExtractorError):
    """Metadata JSON output failed validation after retries."""

    status_code = 422
    error_code = "metadata_validation_error"


class TableValidationError(ExtractorError):
    """Table extraction JSON output failed validation after retries."""

    status_code = 422
    error_code = "table_validation_error"
