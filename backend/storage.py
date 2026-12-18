"""Private Supabase Storage uploads for electricity bills."""

import logging
import os
import re
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import PurePath
from typing import Generator

from database import DatabaseConfigurationError, get_client

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_SIGNED_URL_SECONDS = 300
BUCKET_NAME = "bills"
ALLOWED_TYPES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}
EXTENSION_BY_CONTENT_TYPE = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
}


class StorageError(RuntimeError):
    """Raised when private bill storage fails."""


def _bucket_name() -> str:
    return os.getenv("SUPABASE_BUCKET", BUCKET_NAME).strip() or BUCKET_NAME


def validate_bill_file(filename: str, content_type: str, file_bytes: bytes) -> str:
    extension = PurePath(filename or "").suffix.lower()
    expected = ALLOWED_TYPES.get(extension)
    if expected is None:
        raise ValueError("Unsupported bill file type. Upload a PDF, PNG, or JPG.")
    expected_type, signature = expected
    if content_type != expected_type:
        raise ValueError("The uploaded file type does not match its filename.")
    if not file_bytes:
        raise ValueError("The uploaded bill file is empty.")
    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("Bill files must be 5 MB or smaller.")
    if not file_bytes.startswith(signature):
        raise ValueError("The uploaded file is not a valid PDF, PNG, or JPG.")
    return ".jpg" if extension == ".jpeg" else extension


def upload_bill(
    file_bytes: bytes,
    user_id: str,
    bill_id: str,
    content_type: str,
) -> str:
    extension = EXTENSION_BY_CONTENT_TYPE.get(content_type)
    if extension is None:
        raise ValueError("Unsupported bill content type. Upload a PDF, PNG, or JPG.")
    validate_bill_file(f"bill{extension}", content_type, file_bytes)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", user_id):
        raise ValueError("Invalid household identifier.")
    try:
        bill_uuid = uuid.UUID(str(bill_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid bill identifier.") from exc

    bucket = _bucket_name()
    object_path = f"{user_id}/{bill_uuid}{extension}"
    try:
        client = get_client()
        if client is None:
            raise StorageError(
                "Supabase Storage is not configured; bill details will still be parsed."
            )
        client.storage.from_(bucket).upload(
            object_path,
            file_bytes,
            {"content-type": content_type, "upsert": "false"},
        )
    except StorageError:
        raise
    except DatabaseConfigurationError as exc:
        raise StorageError(
            "Supabase Storage is not configured; bill details will still be parsed."
        ) from exc
    except Exception as exc:
        logger.exception("Private Supabase bill upload failed")
        raise StorageError(
            "Bill upload to private Supabase Storage failed; bill details will still be parsed."
        ) from exc
    return f"{bucket}/{object_path}"


def get_bill_url(path: str, expires_in: int = MAX_SIGNED_URL_SECONDS) -> str:
    if not 1 <= expires_in <= MAX_SIGNED_URL_SECONDS:
        raise ValueError("Signed URLs may expire in at most five minutes.")
    bucket = _bucket_name()
    prefix = f"{bucket}/"
    if not path.startswith(prefix):
        raise ValueError("Invalid private bill storage path.")
    object_path = path[len(prefix):]
    if not object_path or ".." in PurePath(object_path).parts:
        raise ValueError("Invalid private bill storage path.")
    try:
        client = get_client()
        if client is None:
            raise StorageError("Supabase Storage is not configured.")
        result = client.storage.from_(bucket).create_signed_url(object_path, expires_in)
        if isinstance(result, dict):
            signed_url = result.get("signedURL") or result.get("signedUrl")
        else:
            signed_url = getattr(result, "signedURL", None) or getattr(
                result, "signedUrl", None
            )
        if not isinstance(signed_url, str) or not signed_url:
            raise StorageError("Supabase Storage did not return a signed bill URL.")
        return signed_url
    except StorageError:
        raise
    except DatabaseConfigurationError as exc:
        raise StorageError("Supabase Storage is not configured.") from exc
    except Exception as exc:
        logger.exception("Private bill signed-URL creation failed")
        raise StorageError("Could not create a private bill download URL.") from exc


@contextmanager
def temporary_bill_file(file_bytes: bytes, suffix: str) -> Generator[str, None, None]:
    path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=suffix,
            prefix="savewatt-bill-",
            delete=False,
        ) as file:
            file.write(file_bytes)
            path = file.name
        yield path
    finally:
        if path is not None:
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
