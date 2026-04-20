from __future__ import annotations

import base64
import io
import zipfile
from typing import Any

import pandas as pd

from .data_processing import normalize_column_name, resolve_canonical_column


class UploadWorkbookError(ValueError):
    """Erro amigável para problemas de leitura do arquivo enviado."""


def decode_upload(contents: str) -> bytes:
    if "," not in contents:
        raise UploadWorkbookError("Conteúdo de upload inválido.")
    _, content_string = contents.split(",", 1)
    return base64.b64decode(content_string)


def _infer_extension(filename: str | None, workbook_bytes: bytes) -> str:
    if filename and "." in filename:
        return filename.rsplit(".", 1)[-1].lower()

    if workbook_bytes.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(workbook_bytes)) as zip_file:
                names = set(zip_file.namelist())
        except zipfile.BadZipFile:
            return "unknown"

        if "xl/workbook.bin" in names:
            return "xlsb"
        if "xl/workbook.xml" in names:
            return "xlsx"
        if "content.xml" in names:
            return "ods"
        return "zip"

    if workbook_bytes.startswith(b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"):
        return "xls"

    return "unknown"


def _candidate_engines(extension: str) -> list[str | None]:
    mapping = {
        "xlsx": ["openpyxl", None],
        "xlsm": ["openpyxl", None],
        "xltx": ["openpyxl", None],
        "xltm": ["openpyxl", None],
        "xlsb": ["pyxlsb"],
        "xls": ["xlrd"],
        "ods": ["odf"],
        "zip": ["openpyxl"],
        "unknown": [None, "openpyxl", "pyxlsb", "xlrd"],
    }
    return mapping.get(extension, [None, "openpyxl", "pyxlsb", "xlrd"])


def _friendly_engine_error(filename: str | None, extension: str, original_error: Exception) -> UploadWorkbookError:
    base_message = (
        f"Não foi possível ler '{filename or 'arquivo enviado'}' como planilha Excel válida."
    )

    if extension in {"xlsx", "xlsm", "xltx", "xltm"}:
        details = (
            "O arquivo tem extensão de Excel OpenXML, mas a estrutura interna está inválida ou corrompida. "
            "Abra e salve novamente no Excel como .xlsx, ou verifique se o arquivo não foi apenas renomeado."
        )
    elif extension == "xlsb":
        details = "O arquivo parece ser binário (.xlsb). Verifique se ele foi exportado corretamente."
    elif extension == "xls":
        details = "O arquivo parece estar no formato legado (.xls)."
    elif extension == "ods":
        details = "O arquivo parece estar em formato OpenDocument (.ods)."
    else:
        details = (
            "O conteúdo enviado não corresponde a um workbook Excel reconhecido. "
            "Verifique se o arquivo é realmente .xlsx/.xlsb/.xls e não está corrompido."
        )

    return UploadWorkbookError(f"{base_message} {details} Erro técnico: {original_error}")


def _open_excel_file(workbook_bytes: bytes, filename: str | None = None) -> pd.ExcelFile:
    extension = _infer_extension(filename, workbook_bytes)
    last_error: Exception | None = None

    for engine in _candidate_engines(extension):
        try:
            return pd.ExcelFile(io.BytesIO(workbook_bytes), engine=engine)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue

    if last_error is None:
        raise UploadWorkbookError("Não foi possível identificar a estrutura do arquivo enviado.")
    raise _friendly_engine_error(filename, extension, last_error)


def inspect_workbook(contents: str, filename: str | None = None) -> dict[str, Any]:
    workbook_bytes = decode_upload(contents)
    excel_file = _open_excel_file(workbook_bytes, filename)

    sheets: list[dict[str, Any]] = []

    for sheet_name in excel_file.sheet_names:
        sample = pd.read_excel(excel_file, sheet_name=sheet_name, nrows=5)
        normalized_columns = [normalize_column_name(column) for column in sample.columns]
        matched_columns = sorted(
            {
                canonical
                for column in normalized_columns
                if (canonical := resolve_canonical_column(column))
            }
        )

        score = len(matched_columns)
        if "cmv" in normalize_column_name(sheet_name):
            score += 3

        sheets.append(
            {
                "name": sheet_name,
                "score": score,
                "matched_columns": matched_columns,
                "sample_columns": list(sample.columns),
            }
        )

    sheets.sort(key=lambda item: (item["score"], item["name"].lower()), reverse=True)
    preferred_sheet = sheets[0]["name"] if sheets else None
    warning = None

    if preferred_sheet and "cmv" not in normalize_column_name(preferred_sheet):
        warning = (
            "Nenhuma aba com nome CMV foi encontrada; a sugestão foi baseada na aderência "
            "das colunas encontradas."
        )

    return {
        "filename": filename,
        "sheet_count": len(sheets),
        "preferred_sheet": preferred_sheet,
        "warning": warning,
        "sheets": sheets,
    }


def load_sheet_from_upload(contents: str, sheet_name: str, filename: str | None = None) -> pd.DataFrame:
    workbook_bytes = decode_upload(contents)
    excel_file = _open_excel_file(workbook_bytes, filename)
    return pd.read_excel(excel_file, sheet_name=sheet_name)
