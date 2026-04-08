"""File reception and ID generation for incoming uploads."""

from __future__ import annotations

import mimetypes
from pathlib import PurePosixPath
from uuid import uuid4

from fastapi import UploadFile

from src.extractor.models.file_info import FileInfo


async def receive_files(files: list[UploadFile]) -> tuple[str, list[FileInfo]]:
    """Read uploaded files and assign unique IDs.

    Returns the request_id and a list of FileInfo objects.
    """
    request_id = str(uuid4())
    file_infos: list[FileInfo] = []

    for upload in files:
        document_id = str(uuid4())
        content = await upload.read()
        filename = upload.filename or "unknown"
        extension = PurePosixPath(filename).suffix.lower()
        media_type = (
            upload.content_type
            or mimetypes.guess_type(filename)[0]
            or "application/octet-stream"
        )

        file_infos.append(
            FileInfo(
                document_id=document_id,
                filename=filename,
                media_type=media_type,
                extension=extension,
                content_bytes=content,
            )
        )

    return request_id, file_infos
