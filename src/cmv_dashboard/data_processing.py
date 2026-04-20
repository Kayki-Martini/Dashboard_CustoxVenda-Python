from __future__ import annotations

import io
import re
import unicodedata
from typing import Any

import numpy as np
import pandas as pd

from .config import (
    CANONICAL_COLUMNS,
    COLUMN_ALIASES,
    IDENTIFIER_COLUMNS,
    NUMERIC_COLUMNS,
    REQUIRED_COLUMNS,
    TEXT_COLUMNS,
)


def normalize_column_name(value: Any) -> str:
    text = "" if value is None else str(value)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def resolve_canonical_column(normalized_name: str) -> str | None:
    if not normalized_name:
        return None

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if normalized_name == alias:
                return canonical
            if normalized_name.startswith(f"{alias}_") or normalized_name.endswith(f"_{alias}"):
                return canonical
    return None


def clean_text(series: pd.Series, title_case: bool = False) -> pd.Series:
    cleaned = (
        series.fillna("")
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace({"nan": "", "None": ""})
    )
    if title_case:
        cleaned = cleaned.str.title()
    return cleaned


def clean_identifier(series: pd.Series) -> pd.Series:
    cleaned = clean_text(series)
    return cleaned.str.replace(r"\.0$", "", regex=True)


def parse_numeric_series(series: pd.Series) -> pd.Series:
    if series.empty:
        return pd.Series(dtype="float64")

    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    cleaned = (
        series.fillna("")
        .astype(str)
        .str.replace(r"[R$\s]", "", regex=True)
        .str.replace("%", "", regex=False)
        .str.strip()
    )

    both_separators = cleaned.str.contains(r"\.", regex=True) & cleaned.str.contains(",", regex=False)
    cleaned = cleaned.where(~both_separators, cleaned.str.replace(".", "", regex=False))
    cleaned = cleaned.str.replace(",", ".", regex=False)
    cleaned = cleaned.replace({"": np.nan, "-": np.nan})
    return pd.to_numeric(cleaned, errors="coerce")


def parse_date_series(series: pd.Series) -> pd.Series:
    if series.empty:
        return pd.Series(dtype="datetime64[ns]")

    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")

    numeric_values = parse_numeric_series(series)
    excel_serial_mask = numeric_values.between(20000, 80000, inclusive="both")
    if excel_serial_mask.any():
        parsed.loc[excel_serial_mask] = pd.to_datetime(
            numeric_values.loc[excel_serial_mask],
            unit="D",
            origin="1899-12-30",
            errors="coerce",
        )

    remaining_mask = parsed.isna()
    if remaining_mask.any():
        remaining_values = series.loc[remaining_mask]
        parsed.loc[remaining_mask] = pd.to_datetime(
            remaining_values,
            errors="coerce",
            dayfirst=True,
        )

    return parsed


def standardize_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    renamed: dict[str, str] = {}
    occupied: set[str] = set()

    for column in df.columns:
        normalized = normalize_column_name(column)
        canonical = resolve_canonical_column(normalized)

        if canonical and canonical not in occupied:
            renamed[column] = canonical
            occupied.add(canonical)
        else:
            renamed[column] = normalized or f"coluna_{len(renamed) + 1}"

    standardized = df.rename(columns=renamed).copy()
    missing_required = [column for column in REQUIRED_COLUMNS if column not in standardized.columns]

    for column in CANONICAL_COLUMNS:
        if column not in standardized.columns:
            standardized[column] = np.nan if column in NUMERIC_COLUMNS else ""

    return standardized, missing_required


def prepare_cmv_dataframe(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = df_raw.copy()
    df = df.dropna(how="all")
    df, missing_required = standardize_columns(df)

    for column in IDENTIFIER_COLUMNS:
        df[column] = clean_identifier(df[column])

    for column in TEXT_COLUMNS:
        df[column] = clean_text(
            df[column],
            title_case=column in {"nome", "vendedor_nome", "origem"},
        )

    df["emissao"] = parse_date_series(df["emissao"])

    for column in NUMERIC_COLUMNS:
        df[column] = parse_numeric_series(df[column]).fillna(0.0)

    empty_line_mask = (
        df["numero"].eq("")
        & df["produto"].eq("")
        & df["descricao"].eq("")
        & df["total_venda"].eq(0)
        & df["custo_total"].eq(0)
        & df["quantidade"].eq(0)
    )
    df = df.loc[~empty_line_mask].copy()

    df["lucro"] = df["total_venda"] - df["custo_total"]
    df["margem_percentual"] = np.where(
        df["total_venda"].ne(0),
        (df["lucro"] / df["total_venda"]) * 100,
        np.nan,
    )
    df["diferenca_tabela_venda"] = df["total_tabela"] - df["total_venda"]
    df["desconto_percentual"] = np.where(
        df["total_tabela"].gt(0),
        (df["diferenca_tabela_venda"] / df["total_tabela"]) * 100,
        np.nan,
    )
    df["mes_referencia"] = df["emissao"].dt.to_period("M").dt.to_timestamp()
    df["flag_custo_zerado"] = df["custo_total"].eq(0)
    df["flag_venda_zerada"] = df["total_venda"].eq(0)
    df["flag_margem_negativa"] = df["lucro"].lt(0)
    df["flag_margem_baixa"] = df["margem_percentual"].fillna(0).lt(5)

    date_min = df["emissao"].min()
    date_max = df["emissao"].max()
    info = {
        "row_count": int(len(df)),
        "missing_required": missing_required,
        "date_min": date_min.date().isoformat() if pd.notna(date_min) else None,
        "date_max": date_max.date().isoformat() if pd.notna(date_max) else None,
        "zero_cost_rows": int(df["flag_custo_zerado"].sum()),
        "zero_sales_rows": int(df["flag_venda_zerada"].sum()),
        "negative_margin_rows": int(df["flag_margem_negativa"].sum()),
        "low_margin_rows": int(df["flag_margem_baixa"].sum()),
        "valid_dates": int(df["emissao"].notna().sum()),
    }

    return df, info


def dataframe_to_store(df: pd.DataFrame, info: dict[str, Any]) -> dict[str, Any]:
    return {
        "data": df.to_json(date_format="iso", orient="split"),
        "info": info,
    }


def dataframe_from_store(store: dict[str, Any] | None) -> tuple[pd.DataFrame, dict[str, Any]]:
    if not store or "data" not in store:
        return pd.DataFrame(), {}

    df = pd.read_json(io.StringIO(store["data"]), orient="split")
    if "emissao" in df.columns:
        df["emissao"] = pd.to_datetime(df["emissao"], errors="coerce")
    if "mes_referencia" in df.columns:
        df["mes_referencia"] = pd.to_datetime(df["mes_referencia"], errors="coerce")
    return df, store.get("info", {})
