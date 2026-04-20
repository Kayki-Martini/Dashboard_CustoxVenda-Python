from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


def _safe_mean(series: pd.Series) -> float:
    return float(series.dropna().mean()) if not series.dropna().empty else 0.0


def _safe_sum(series: pd.Series) -> float:
    return float(series.fillna(0).sum())


def compute_kpis(df: pd.DataFrame) -> dict[str, float]:
    faturamento_total = _safe_sum(df["total_venda"])
    custo_total = _safe_sum(df["custo_total"])
    lucro_total = _safe_sum(df["lucro"])
    quantidade_total = _safe_sum(df["quantidade"])
    valor_tabela_total = _safe_sum(df["total_tabela"])
    margem_media = _safe_mean(df["margem_percentual"])
    desconto_medio = _safe_mean(df["desconto_percentual"])

    nfe_validas = df["numero"].replace("", pd.NA).dropna().nunique()
    ticket_medio = faturamento_total / nfe_validas if nfe_validas else 0.0

    return {
        "faturamento_total": faturamento_total,
        "custo_total": custo_total,
        "lucro_total": lucro_total,
        "margem_media": margem_media,
        "quantidade_total": quantidade_total,
        "ticket_medio": ticket_medio,
        "valor_tabela_total": valor_tabela_total,
        "desconto_medio": desconto_medio,
    }


def aggregate_monthly(df: pd.DataFrame) -> pd.DataFrame:
    valid = df.loc[df["mes_referencia"].notna()].copy()
    if valid.empty:
        return pd.DataFrame(
            columns=["mes_referencia", "custo_total", "total_venda", "lucro", "margem_media"]
        )

    monthly = (
        valid.groupby("mes_referencia", as_index=False)
        .agg(
            custo_total=("custo_total", "sum"),
            total_venda=("total_venda", "sum"),
            lucro=("lucro", "sum"),
            margem_media=("margem_percentual", "mean"),
        )
        .sort_values("mes_referencia")
    )
    return monthly


def aggregate_products(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "produto",
                "descricao",
                "produto_label",
                "quantidade",
                "custo_total",
                "total_venda",
                "lucro",
                "margem_media",
            ]
        )

    grouped = (
        df.groupby(["produto", "descricao"], dropna=False, as_index=False)
        .agg(
            quantidade=("quantidade", "sum"),
            custo_total=("custo_total", "sum"),
            total_venda=("total_venda", "sum"),
            total_tabela=("total_tabela", "sum"),
            lucro=("lucro", "sum"),
            margem_media=("margem_percentual", "mean"),
        )
        .sort_values("lucro", ascending=False)
    )
    grouped["descricao"] = grouped["descricao"].replace("", "Sem descrição")
    grouped["produto"] = grouped["produto"].replace("", "Sem código")
    grouped["produto_label"] = grouped["produto"] + " | " + grouped["descricao"]
    return grouped


def aggregate_dimension(df: pd.DataFrame, column: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[column, "quantidade", "custo_total", "total_venda", "lucro"])

    normalized = df.copy()
    normalized[column] = normalized[column].replace("", "Não informado").fillna("Não informado")

    grouped = (
        normalized.groupby(column, dropna=False, as_index=False)
        .agg(
            quantidade=("quantidade", "sum"),
            custo_total=("custo_total", "sum"),
            total_venda=("total_venda", "sum"),
            total_tabela=("total_tabela", "sum"),
            lucro=("lucro", "sum"),
            margem_media=("margem_percentual", "mean"),
            desconto_medio=("desconto_percentual", "mean"),
            notas=("numero", "nunique"),
        )
        .sort_values("total_venda", ascending=False)
    )
    return grouped


def aggregate_critical_invoices(df: pd.DataFrame, low_margin_threshold: float = 5.0) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "numero",
                "emissao",
                "nome",
                "vendedor_nome",
                "origem",
                "custo_total",
                "total_venda",
                "lucro",
                "margem_percentual",
            ]
        )

    working = df.copy()
    working["numero"] = working["numero"].replace("", "Sem número")
    working["nome"] = working["nome"].replace("", "Não informado")
    working["vendedor_nome"] = working["vendedor_nome"].replace("", "Não informado")
    working["origem"] = working["origem"].replace("", "Não informado")

    grouped = (
        working.groupby(
            ["numero", "nome", "vendedor_nome", "origem"],
            as_index=False,
            dropna=False,
        )
        .agg(
            emissao=("emissao", "min"),
            custo_total=("custo_total", "sum"),
            total_venda=("total_venda", "sum"),
            lucro=("lucro", "sum"),
        )
    )
    grouped["margem_percentual"] = np.where(
        grouped["total_venda"].ne(0),
        (grouped["lucro"] / grouped["total_venda"]) * 100,
        np.nan,
    )
    critical = grouped.loc[
        grouped["margem_percentual"].lt(low_margin_threshold) | grouped["lucro"].lt(0)
    ].sort_values(["margem_percentual", "lucro"], ascending=[True, True])

    return critical.head(20)


def apply_filters(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    cliente: Iterable[str] | None = None,
    vendedor: Iterable[str] | None = None,
    origem: Iterable[str] | None = None,
    produto: Iterable[str] | None = None,
    descricao: Iterable[str] | None = None,
    tipo: Iterable[str] | None = None,
) -> pd.DataFrame:
    filtered = df.copy()

    if start_date:
        filtered = filtered.loc[filtered["emissao"].ge(pd.to_datetime(start_date))]
    if end_date:
        filtered = filtered.loc[filtered["emissao"].le(pd.to_datetime(end_date))]

    selections = {
        "nome": list(cliente or []),
        "vendedor_nome": list(vendedor or []),
        "origem": list(origem or []),
        "produto": list(produto or []),
        "descricao": list(descricao or []),
        "tipo": list(tipo or []),
    }

    for column, values in selections.items():
        if values:
            filtered = filtered.loc[filtered[column].isin(values)]

    return filtered
