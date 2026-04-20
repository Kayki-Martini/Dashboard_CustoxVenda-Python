from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import COLORS


def empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 15, "color": COLORS["muted"]},
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(
        template="plotly_white",
        margin={"l": 30, "r": 30, "t": 40, "b": 30},
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig


def _apply_standard_layout(fig: go.Figure, height: int = 420) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin={"l": 30, "r": 30, "t": 60, "b": 30},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font={"family": "Bahnschrift, Segoe UI, sans-serif", "color": COLORS["text"]},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
        },
        hoverlabel={"bgcolor": "#ffffff"},
    )
    fig.update_xaxes(showgrid=False, linecolor=COLORS["border"])
    fig.update_yaxes(gridcolor="#e8eef5", zerolinecolor="#e8eef5")
    return fig


def _truncate_labels(series: pd.Series, max_length: int = 42) -> pd.Series:
    return series.apply(lambda value: value if len(value) <= max_length else f"{value[: max_length - 1]}…")


def create_temporal_chart(monthly: pd.DataFrame) -> go.Figure:
    if monthly.empty:
        return empty_figure("Carregue uma base válida para visualizar a evolução temporal.")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=monthly["mes_referencia"],
            y=monthly["total_venda"],
            mode="lines+markers",
            name="Total Venda",
            line={"color": COLORS["sales"], "width": 3},
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["mes_referencia"],
            y=monthly["custo_total"],
            mode="lines+markers",
            name="Custo Total",
            line={"color": COLORS["cost"], "width": 3},
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["mes_referencia"],
            y=monthly["lucro"],
            mode="lines+markers",
            name="Lucro Total",
            line={"color": COLORS["profit"], "width": 3},
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["mes_referencia"],
            y=monthly["margem_media"],
            mode="lines+markers",
            name="Margem Média %",
            line={"color": COLORS["margin"], "width": 2, "dash": "dot"},
        ),
        secondary_y=True,
    )

    fig.update_yaxes(title_text="Valores financeiros", secondary_y=False)
    fig.update_yaxes(title_text="Margem %", secondary_y=True)
    fig.update_xaxes(title_text="Mês de emissão")
    return _apply_standard_layout(fig, height=420)


def create_product_chart(products: pd.DataFrame, top_n: int = 15) -> go.Figure:
    if products.empty:
        return empty_figure("Sem dados suficientes para comparar custo e venda por produto.")

    view = products.sort_values("total_venda", ascending=False).head(top_n).copy()
    view["produto_label"] = _truncate_labels(view["produto_label"])

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=view["custo_total"],
            y=view["produto_label"],
            name="Custo Total",
            orientation="h",
            marker_color=COLORS["cost"],
        )
    )
    fig.add_trace(
        go.Bar(
            x=view["total_venda"],
            y=view["produto_label"],
            name="Total Venda",
            orientation="h",
            marker_color=COLORS["sales"],
        )
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(autorange="reversed")
    return _apply_standard_layout(fig, height=520)


def create_profit_ranking_chart(products: pd.DataFrame, top_n: int = 10) -> go.Figure:
    if products.empty:
        return empty_figure("Sem dados suficientes para montar o ranking de lucratividade.")

    top_profit = products.nlargest(top_n, "lucro").copy()
    bottom_profit = products.nsmallest(top_n, "lucro").copy()
    lowest_margin = products.nsmallest(top_n, "margem_media").copy()
    negative_margin = products.loc[products["margem_media"].lt(0)].nsmallest(top_n, "margem_media").copy()

    for frame in (top_profit, bottom_profit, lowest_margin, negative_margin):
        if not frame.empty:
            frame["produto_label"] = _truncate_labels(frame["produto_label"])

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "Maior lucro",
            "Menor lucro",
            "Menor margem",
            "Margem negativa",
        ),
        vertical_spacing=0.16,
        horizontal_spacing=0.1,
    )

    panels = [
        (top_profit.sort_values("lucro"), "lucro", COLORS["profit"], 1, 1),
        (bottom_profit.sort_values("lucro"), "lucro", COLORS["danger"], 1, 2),
        (lowest_margin.sort_values("margem_media"), "margem_media", COLORS["warning"], 2, 1),
        (negative_margin.sort_values("margem_media"), "margem_media", COLORS["danger"], 2, 2),
    ]

    for frame, value_column, color, row, col in panels:
        fig.add_trace(
            go.Bar(
                x=frame[value_column],
                y=frame["produto_label"],
                orientation="h",
                marker_color=color,
                showlegend=False,
            ),
            row=row,
            col=col,
        )
        fig.update_yaxes(autorange="reversed", row=row, col=col)

    if negative_margin.empty:
        fig.add_annotation(
            text="Nenhum produto com margem negativa nos filtros atuais.",
            x=0.77,
            y=0.18,
            xref="paper",
            yref="paper",
            showarrow=False,
            font={"size": 12, "color": COLORS["muted"]},
        )

    return _apply_standard_layout(fig, height=760)


def create_vendor_chart(vendors: pd.DataFrame, top_n: int = 12) -> go.Figure:
    if vendors.empty:
        return empty_figure("Sem dados suficientes para analisar vendedores.")

    view = vendors.head(top_n).copy()
    view["vendedor_nome"] = _truncate_labels(view["vendedor_nome"], max_length=30)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=view["vendedor_nome"],
            y=view["total_venda"],
            name="Faturamento",
            marker_color=COLORS["sales"],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=view["vendedor_nome"],
            y=view["custo_total"],
            name="Custo",
            marker_color=COLORS["cost"],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=view["vendedor_nome"],
            y=view["lucro"],
            name="Lucro",
            marker_color=COLORS["profit"],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=view["vendedor_nome"],
            y=view["margem_media"],
            name="Margem %",
            mode="lines+markers",
            line={"color": COLORS["margin"], "width": 3},
        ),
        secondary_y=True,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Valores financeiros", secondary_y=False)
    fig.update_yaxes(title_text="Margem %", secondary_y=True)
    return _apply_standard_layout(fig, height=500)


def create_client_chart(clients: pd.DataFrame, top_n: int = 12) -> go.Figure:
    if clients.empty:
        return empty_figure("Sem dados suficientes para analisar clientes.")

    view = clients.head(top_n).copy()
    view["nome"] = _truncate_labels(view["nome"], max_length=34)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=view["total_venda"],
            y=view["nome"],
            name="Faturamento",
            orientation="h",
            marker_color=COLORS["sales"],
        )
    )
    fig.add_trace(
        go.Bar(
            x=view["lucro"],
            y=view["nome"],
            name="Lucro",
            orientation="h",
            marker_color=COLORS["profit"],
        )
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(autorange="reversed")
    return _apply_standard_layout(fig, height=500)


def create_origin_chart(origins: pd.DataFrame) -> go.Figure:
    if origins.empty:
        return empty_figure("Sem dados suficientes para comparar as origens de venda.")

    view = origins.copy()
    view["origem"] = _truncate_labels(view["origem"], max_length=24)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=view["origem"],
            y=view["total_venda"],
            name="Faturamento",
            marker_color=COLORS["sales"],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=view["origem"],
            y=view["lucro"],
            name="Lucro",
            marker_color=COLORS["profit"],
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=view["origem"],
            y=view["margem_media"],
            name="Margem %",
            mode="lines+markers",
            line={"color": COLORS["margin"], "width": 3},
        ),
        secondary_y=True,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Valores financeiros", secondary_y=False)
    fig.update_yaxes(title_text="Margem %", secondary_y=True)
    return _apply_standard_layout(fig, height=480)
