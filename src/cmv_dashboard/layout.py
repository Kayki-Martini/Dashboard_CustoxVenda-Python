from __future__ import annotations

from dash import dash_table, dcc, html

from .charts import empty_figure
from .config import CRITICAL_INVOICE_COLUMNS, DETAIL_TABLE_COLUMNS, KPI_SPECS


def format_currency(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_number(value: float, decimals: int = 0) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def format_percent(value: float) -> str:
    return f"{value:.2f}%".replace(".", ",")


def build_kpi_cards(kpis: dict[str, float] | None = None) -> list[html.Div]:
    kpis = kpis or {}
    formatted_values = {
        "faturamento_total": format_currency(kpis.get("faturamento_total", 0.0)),
        "custo_total": format_currency(kpis.get("custo_total", 0.0)),
        "lucro_total": format_currency(kpis.get("lucro_total", 0.0)),
        "margem_media": format_percent(kpis.get("margem_media", 0.0)),
        "quantidade_total": format_number(kpis.get("quantidade_total", 0.0), 0),
        "ticket_medio": format_currency(kpis.get("ticket_medio", 0.0)),
        "valor_tabela_total": format_currency(kpis.get("valor_tabela_total", 0.0)),
        "desconto_medio": format_percent(kpis.get("desconto_medio", 0.0)),
    }

    cards: list[html.Div] = []
    for metric_key, title, subtitle in KPI_SPECS:
        cards.append(
            html.Div(
                className="kpi-card",
                children=[
                    html.Span(title, className="kpi-label"),
                    html.Strong(formatted_values[metric_key], className="kpi-value"),
                    html.Span(subtitle, className="kpi-subtitle"),
                ],
            )
        )
    return cards


def _build_table(columns: list[dict[str, str]], table_id: str) -> dash_table.DataTable:
    return dash_table.DataTable(
        id=table_id,
        columns=columns,
        data=[],
        page_action="native",
        page_size=12,
        sort_action="native",
        filter_action="none",
        style_as_list_view=True,
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#edf3fb",
            "border": "none",
            "color": "#132238",
            "fontWeight": 700,
            "padding": "12px",
        },
        style_cell={
            "padding": "12px",
            "border": "none",
            "fontFamily": "Bahnschrift, Segoe UI, sans-serif",
            "fontSize": "13px",
            "color": "#233548",
            "textAlign": "left",
            "maxWidth": 280,
            "whiteSpace": "normal",
        },
        style_data={
            "backgroundColor": "#ffffff",
            "borderBottom": "1px solid #edf1f7",
        },
        style_data_conditional=[
            {
                "if": {"filter_query": "{margem_percentual} < 0"},
                "backgroundColor": "#fff1f2",
                "color": "#b42318",
            },
            {
                "if": {"filter_query": "{lucro} < 0"},
                "backgroundColor": "#fff7ed",
                "color": "#9a3412",
            },
        ],
    )


def build_layout() -> html.Div:
    return html.Div(
        className="page-shell",
        children=[
            dcc.Store(id="workbook-meta-store"),
            dcc.Store(id="cmv-data-store"),
            html.Section(
                className="hero-card",
                children=[
                    html.Div(
                        className="hero-copy",
                        children=[
                            html.Div("Dashboard Executivo", className="eyebrow"),
                            html.H1("Custo x Venda com foco analítico na CMV"),
                            html.P(
                                "Importe um Excel, selecione a aba principal da CMV e acompanhe "
                                "margem, faturamento, custo, desconto e rentabilidade por produto, "
                                "cliente, vendedor e origem."
                            ),
                        ],
                    ),
                    html.Div(
                        className="hero-metrics",
                        children=[
                            html.Div(
                                className="hero-chip",
                                children=["Upload de Excel", html.Span(".xlsx")],
                            ),
                            html.Div(
                                className="hero-chip",
                                children=["Visual executivo", html.Span("Plotly + Dash")],
                            ),
                            html.Div(
                                className="hero-chip",
                                children=["Base prioritária", html.Span("CMV")],
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                className="intro-grid",
                children=[
                    html.Section(
                        className="card upload-card",
                        children=[
                            html.Div("Ingestão", className="section-kicker"),
                            html.H2("Importação do arquivo Excel"),
                            html.P(
                                "O sistema lê múltiplas abas, sugere automaticamente a melhor "
                                "fonte para análise e permite trocar a aba caso necessário."
                            ),
                            dcc.Upload(
                                id="excel-upload",
                                className="upload-box",
                                children=html.Div(
                                    [
                                        html.Span("Arraste o arquivo aqui ou "),
                                        html.Strong("clique para selecionar"),
                                    ]
                                ),
                                multiple=False,
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Aba principal para análise"),
                                    dcc.Dropdown(
                                        id="sheet-selector",
                                        options=[],
                                        value=None,
                                        placeholder="Aguardando upload do Excel",
                                        clearable=False,
                                        disabled=True,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Section(
                        className="card status-card",
                        children=[
                            html.Div("Qualidade da base", className="section-kicker"),
                            html.H2("Resumo do processamento"),
                            html.Div(
                                id="upload-status",
                                className="status-stack",
                                children=[
                                    html.Div(
                                        className="empty-state",
                                        children="Nenhum arquivo carregado até o momento.",
                                    )
                                ],
                            ),
                            html.Div(id="data-summary", className="summary-stack"),
                            html.Div(id="quality-alerts", className="badge-row"),
                        ],
                    ),
                ],
            ),
            html.Section(
                className="card filters-card",
                children=[
                    html.Div("Filtros", className="section-kicker"),
                    html.H2("Recortes interativos"),
                    html.Div(
                        className="filters-grid",
                        children=[
                            html.Div(
                                className="field-block field-span-2",
                                children=[
                                    html.Label("Período de emissão"),
                                    dcc.DatePickerRange(
                                        id="filter-date",
                                        start_date=None,
                                        end_date=None,
                                        min_date_allowed=None,
                                        max_date_allowed=None,
                                        display_format="DD/MM/YYYY",
                                        className="date-range",
                                    ),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Cliente"),
                                    dcc.Dropdown(id="filter-cliente", options=[], multi=True),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Vendedor"),
                                    dcc.Dropdown(id="filter-vendedor", options=[], multi=True),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Origem"),
                                    dcc.Dropdown(id="filter-origem", options=[], multi=True),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Produto"),
                                    dcc.Dropdown(id="filter-produto", options=[], multi=True),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Descrição"),
                                    dcc.Dropdown(id="filter-descricao", options=[], multi=True),
                                ],
                            ),
                            html.Div(
                                className="field-block",
                                children=[
                                    html.Label("Tipo de documento"),
                                    dcc.Dropdown(id="filter-tipo", options=[], multi=True),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            html.Section(id="kpi-grid", className="kpi-grid", children=build_kpi_cards()),
            html.Section(
                className="chart-grid",
                children=[
                    html.Div(
                        className="card chart-card chart-span-2",
                        children=[
                            html.Div("Evolução temporal", className="section-kicker"),
                            dcc.Graph(id="temporal-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                    html.Div(
                        className="card chart-card chart-span-2",
                        children=[
                            html.Div("Custo x venda por produto", className="section-kicker"),
                            dcc.Graph(id="product-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                    html.Div(
                        className="card chart-card chart-span-2",
                        children=[
                            html.Div("Ranking de lucratividade", className="section-kicker"),
                            dcc.Graph(id="ranking-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                    html.Div(
                        className="card chart-card",
                        children=[
                            html.Div("Análise por vendedor", className="section-kicker"),
                            dcc.Graph(id="vendor-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                    html.Div(
                        className="card chart-card",
                        children=[
                            html.Div("Análise por cliente", className="section-kicker"),
                            dcc.Graph(id="client-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                    html.Div(
                        className="card chart-card chart-span-2",
                        children=[
                            html.Div("Análise por origem", className="section-kicker"),
                            dcc.Graph(id="origin-chart", figure=empty_figure("Aguardando dados.")),
                        ],
                    ),
                ],
            ),
            html.Section(
                className="card table-card",
                children=[
                    html.Div("NF-es críticas", className="section-kicker"),
                    html.H2("Margens baixas ou negativas"),
                    html.P(
                        "Notas agrupadas com margem abaixo de 5% ou lucro negativo para priorização comercial."
                    ),
                    _build_table(CRITICAL_INVOICE_COLUMNS, "critical-invoice-table"),
                ],
            ),
            html.Section(
                className="card table-card",
                children=[
                    html.Div("Tabela analítica", className="section-kicker"),
                    html.H2("Detalhamento transacional"),
                    html.Div(id="filtered-summary", className="summary-inline"),
                    _build_table(DETAIL_TABLE_COLUMNS, "detail-table"),
                ],
            ),
        ],
    )
