"""Domain enums for internal extractor processing."""

from enum import StrEnum


class SourceKind(StrEnum):
    PDF = "pdf"
    TEXT = "text"
    IMAGE = "image"
    OFFICE = "office"


class FileCategory(StrEnum):
    NATIVE_PDF = "native-pdf"
    NATIVE_TEXT = "native-text"
    NATIVE_IMAGE = "native-image"
    OFFICE = "office"
