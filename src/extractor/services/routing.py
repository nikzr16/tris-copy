"""Route validated files to their processing path."""

from __future__ import annotations

from src.extractor.models.enums import FileCategory, SourceKind
from src.extractor.models.file_info import FileInfo

_EXTENSION_TO_CATEGORY: dict[str, FileCategory] = {
    ".pdf": FileCategory.NATIVE_PDF,
    # Text
    ".txt": FileCategory.NATIVE_TEXT,
    ".md": FileCategory.NATIVE_TEXT,
    ".csv": FileCategory.NATIVE_TEXT,
    ".tsv": FileCategory.NATIVE_TEXT,
    ".json": FileCategory.NATIVE_TEXT,
    ".xml": FileCategory.NATIVE_TEXT,
    ".html": FileCategory.NATIVE_TEXT,
    # Image
    ".png": FileCategory.NATIVE_IMAGE,
    ".jpg": FileCategory.NATIVE_IMAGE,
    ".jpeg": FileCategory.NATIVE_IMAGE,
    ".tiff": FileCategory.NATIVE_IMAGE,
    ".bmp": FileCategory.NATIVE_IMAGE,
    ".webp": FileCategory.NATIVE_IMAGE,
    # Office / OpenDocument / RTF
    ".docx": FileCategory.OFFICE,
    ".doc": FileCategory.OFFICE,
    ".xlsx": FileCategory.OFFICE,
    ".xls": FileCategory.OFFICE,
    ".pptx": FileCategory.OFFICE,
    ".ppt": FileCategory.OFFICE,
    ".odt": FileCategory.OFFICE,
    ".ods": FileCategory.OFFICE,
    ".odp": FileCategory.OFFICE,
    ".rtf": FileCategory.OFFICE,
}

_CATEGORY_TO_SOURCE_KIND: dict[FileCategory, SourceKind] = {
    FileCategory.NATIVE_PDF: SourceKind.PDF,
    FileCategory.NATIVE_TEXT: SourceKind.TEXT,
    FileCategory.NATIVE_IMAGE: SourceKind.IMAGE,
    FileCategory.OFFICE: SourceKind.OFFICE,
}


def route_file(file_info: FileInfo) -> None:
    """Set file_category and source_kind on *file_info* based on its extension."""
    category = _EXTENSION_TO_CATEGORY[file_info.extension]
    file_info.file_category = category
    file_info.source_kind = _CATEGORY_TO_SOURCE_KIND[category]
