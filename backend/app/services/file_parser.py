"""Safe file upload validation and tabular parsing for CSV, XLSX, and XLS files."""

from dataclasses import dataclass
import os
from pathlib import Path
import re
import tempfile

from fastapi import HTTPException, UploadFile, status
import pandas as pd

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
CHUNK_SIZE_BYTES = 1024 * 1024  # 1 MiB streaming chunks
XLSX_MAGIC = b"PK\x03\x04"
XLS_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
HTTP_413_STATUS = getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


@dataclass
class ParsedFile:
    """Validated upload payload and raw string-preserving DataFrame."""

    original_filename: str
    file_format: str
    file_size_bytes: int
    dataframe: pd.DataFrame


def sanitize_filename(raw_name: str | None) -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = os.path.basename((raw_name or "").replace("\\", "/")).strip()
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip(" .")
    if not cleaned:
        return "uploaded_dataset.csv"
    return cleaned[:255]


def _normalize_headers(raw_columns: list[object]) -> list[str]:
    """Normalize blank or duplicate header names deterministically."""
    seen: dict[str, int] = {}
    normalized: list[str] = []
    for idx, col in enumerate(raw_columns):
        base = str(col).strip() if col is not None else ""
        if not base or base.lower().startswith("unnamed:"):
            base = f"column_{idx + 1}"
        count = seen.get(base, 0)
        seen[base] = count + 1
        normalized.append(base if count == 0 else f"{base}_{count + 1}")
    return normalized


def _validate_magic_bytes(ext: str, header_bytes: bytes) -> None:
    if ext == ".xlsx" and not header_bytes.startswith(XLSX_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match a valid .xlsx workbook.",
        )
    if ext == ".xls" and not header_bytes.startswith(XLS_MAGIC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match a valid .xls workbook.",
        )
    if ext == ".csv" and b"\x00" in header_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Binary content detected; uploaded file is not a valid CSV.",
        )


def _read_dataframe_from_temp(temp_path: Path, ext: str) -> pd.DataFrame:
    """Load tabular file into a DataFrame while preserving raw cell values."""
    try:
        if ext == ".csv":
            for encoding in ("utf-8-sig", "utf-8", "latin-1"):
                try:
                    return pd.read_csv(
                        temp_path,
                        dtype=object,
                        keep_default_na=False,
                        encoding=encoding,
                    )
                except UnicodeDecodeError:
                    continue
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to decode CSV file using UTF-8 or Latin-1 encoding.",
            )

        engine = "openpyxl" if ext == ".xlsx" else "xlrd"
        return pd.read_excel(
            temp_path,
            dtype=object,
            keep_default_na=False,
            engine=engine,
        )
    except HTTPException:
        raise
    except pd.errors.EmptyDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file contains no tabular data.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unable to parse {ext} file: {exc}",
        ) from exc


async def validate_and_parse_upload(
    upload_file: UploadFile, max_size_mb: int
) -> ParsedFile:
    """Stream upload safely to a temporary file, validate size/type, and parse."""
    safe_name = sanitize_filename(upload_file.filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file format '{ext or 'unknown'}'. "
                "Allowed formats: .csv, .xlsx, .xls."
            ),
        )

    max_bytes = max_size_mb * 1024 * 1024
    total_bytes = 0
    header_bytes = b""
    temp_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=ext, delete=False
        ) as tmp_file:
            temp_path = Path(tmp_file.name)
            while True:
                chunk = await upload_file.read(CHUNK_SIZE_BYTES)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=HTTP_413_STATUS,
                        detail=f"File exceeds maximum allowed size of {max_size_mb} MB.",
                    )
                if len(header_bytes) < 512:
                    header_bytes += chunk[: 512 - len(header_bytes)]
                tmp_file.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        _validate_magic_bytes(ext, header_bytes)

        df = _read_dataframe_from_temp(temp_path, ext)
        if df.shape[1] == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file contains no columns.",
            )
        if df.shape[0] == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file contains headers but zero data rows.",
            )

        df.columns = _normalize_headers(list(df.columns))
        return ParsedFile(
            original_filename=safe_name,
            file_format=ext.lstrip("."),
            file_size_bytes=total_bytes,
            dataframe=df,
        )
    finally:
        await upload_file.close()
        if temp_path is not None and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
