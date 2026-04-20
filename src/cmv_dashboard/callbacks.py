from __future__ import annotations

from typing import Any

from dash import Input, Output, State, html

from .charts import (
    create_client_chart,
    create_origin_chart,
    create_product_chart,
    create_profit_ranking_chart,
    create_temporal_chart,
    create_vendor_chart,
    empty_figure,
)
from .data_loader import UploadWorkbookError, inspect_workbook, load_sheet_from_upload
from .data_processing import dataframe_from_store, dataframe_to_store, prepare_cmv_dataframe
from .layout import build_kpi_cards
from .metrics import (
    aggregate_critical_invoices,
    aggregate_dimension,
    aggregate_monthly,
    aggregate_products,
    apply_filters,
    compute_kpis,
)


def _build_dropdown_options(values: list[str]) -> list[dict[str, str]]:
    unique_values = sorted({value for value in values if value})
    return [{"label": value, "value": value} for value in unique_values]


def _build_upload_status(metadata: dict[str, Any]) -> html.Div:
    filename = metadata.get("filename") or "Arquivo sem nome"
    preferred_sheet = metadata.get("preferred_sheet") or "Não identificada"
    warning = metadata.get("warning")

    children = [
        html.Div(
            className="status-item",
            children=[
                html.Strong(filename),
                html.Span(f"{metadata.get('sheet_count', 0)} abas encontradas"),
            ],
        ),
        html.Div(
            className="status-item",
            children=[
                html.Strong("Aba sugerida"),
                html.Span(preferred_sheet),
            ],
        ),
    ]

    if warning:
        children.append(html.Div(className="status-warning", children=warning))

    return html.Div(children=children)


def _build_data_summary(sheet_name: str, info: dict[str, Any]) -> html.Div:
    period = "Período não identificado"
    if info.get("date_min") and info.get("date_max"):
        period = f"{info['date_min']} até {info['date_max']}"

    missing = info.get("missing_required") or []
    missing_text = ", ".join(missing) if missing else "Nenhuma"

    return html.Div(
        className="summary-card-list",
        children=[
            html.Div(
                className="summary-item",
                children=[html.Span("Aba em uso"), html.Strong(sheet_name)],
            ),
            html.Div(
                className="summary-item",
                children=[html.Span("Linhas válidas"), html.Strong(str(info.get("row_count", 0)))],
            ),
            html.Div(
                className="summary-item",
                children=[html.Span("Período"), html.Strong(period)],
            ),
            html.Div(
                className="summary-item",
                children=[html.Span("Colunas críticas ausentes"), html.Strong(missing_text)],
            ),
        ],
    )


def _build_quality_badges(info: dict[str, Any]) -> list[html.Div]:
    return [
        html.Div(className="quality-badge", children=f"Custo zerado: {info.get('zero_cost_rows', 0)}"),
        html.Div(className="quality-badge", children=f"Venda zerada: {info.get('zero_sales_rows', 0)}"),
        html.Div(
            className="quality-badge",
            children=f"Margem negativa: {info.get('negative_margin_rows', 0)}",
        ),
        html.Div(
            className="quality-badge",
            children=f"Margem < 5%: {info.get('low_margin_rows', 0)}",
        ),
    ]


def _serialize_detail_table(df):
    if df.empty:
        return []

    table = df[
        [
            "numero",
            "emissao",
            "nome",
            "vendedor_nome",
            "origem",
            "produto",
            "descricao",
            "quantidade",
            "custo_total",
            "total_venda",
            "lucro",
            "margem_percentual",
        ]
    ].copy()
    table["emissao"] = table["emissao"].dt.strftime("%d/%m/%Y").fillna("")

    for column in ["quantidade", "custo_total", "total_venda", "lucro", "margem_percentual"]:
        table[column] = table[column].round(2)

    return table.to_dict("records")


def _serialize_critical_table(df):
    if df.empty:
        return []

    table = df.copy()
    table["emissao"] = table["emissao"].dt.strftime("%d/%m/%Y").fillna("")
    for column in ["custo_total", "total_venda", "lucro", "margem_percentual"]:
        table[column] = table[column].round(2)
    return table.to_dict("records")


def register_callbacks(app) -> None:
    @app.callback(
        Output("sheet-selector", "options"),
        Output("sheet-selector", "value"),
        Output("sheet-selector", "disabled"),
        Output("workbook-meta-store", "data"),
        Output("upload-status", "children"),
        Input("excel-upload", "contents"),
        State("excel-upload", "filename"),
    )
    def handle_upload(contents: str | None, filename: str | None):
        if not contents:
            return [], None, True, None, html.Div(
                className="empty-state",
                children="Nenhum arquivo carregado até o momento.",
            )

        try:
            metadata = inspect_workbook(contents, filename)
            options = [
                {
                    "label": f"{sheet['name']} ({len(sheet['matched_columns'])} colunas aderentes)",
                    "value": sheet["name"],
                }
                for sheet in metadata["sheets"]
            ]
            return (
                options,
                metadata["preferred_sheet"],
                False,
                metadata,
                _build_upload_status(metadata),
            )
        except UploadWorkbookError as exc:
            message = html.Div(
                className="status-warning",
                children=str(exc),
            )
            return [], None, True, None, message
        except Exception as exc:  # noqa: BLE001
            message = html.Div(
                className="status-warning",
                children=f"Falha ao ler o arquivo Excel: {exc}",
            )
            return [], None, True, None, message

    @app.callback(
        Output("cmv-data-store", "data"),
        Output("data-summary", "children"),
        Output("quality-alerts", "children"),
        Input("excel-upload", "contents"),
        Input("sheet-selector", "value"),
        State("excel-upload", "filename"),
    )
    def load_selected_sheet(contents: str | None, sheet_name: str | None, filename: str | None):

        if not contents or not sheet_name:
            return None, html.Div(className="empty-state", children="Aguardando seleção da aba."), []

        try:
            raw_df = load_sheet_from_upload(contents, sheet_name, filename)
            prepared_df, info = prepare_cmv_dataframe(raw_df)
            return (
                dataframe_to_store(prepared_df, info),
                _build_data_summary(sheet_name, info),
                _build_quality_badges(info),
            )
        except UploadWorkbookError as exc:
            return (
                None,
                html.Div(
                    className="status-warning",
                    children=str(exc),
                ),
                [],
            )
        except Exception as exc:  # noqa: BLE001
            return (
                None,
                html.Div(
                    className="status-warning",
                    children=f"Erro ao processar a aba selecionada: {exc}",
                ),
                [],
            )

    @app.callback(
        Output("filter-date", "start_date"),
        Output("filter-date", "end_date"),
        Output("filter-date", "min_date_allowed"),
        Output("filter-date", "max_date_allowed"),
        Output("filter-cliente", "options"),
        Output("filter-cliente", "value"),
        Output("filter-vendedor", "options"),
        Output("filter-vendedor", "value"),
        Output("filter-origem", "options"),
        Output("filter-origem", "value"),
        Output("filter-produto", "options"),
        Output("filter-produto", "value"),
        Output("filter-descricao", "options"),
        Output("filter-descricao", "value"),
        Output("filter-tipo", "options"),
        Output("filter-tipo", "value"),
        Input("cmv-data-store", "data"),
    )
    def populate_filters(store: dict[str, Any] | None):
        df, info = dataframe_from_store(store)

        if df.empty:
            return (None, None, None, None, [], [], [], [], [], [], [], [], [], [], [], [])

        return (
            info.get("date_min"),
            info.get("date_max"),
            info.get("date_min"),
            info.get("date_max"),
            _build_dropdown_options(df["nome"].tolist()),
            [],
            _build_dropdown_options(df["vendedor_nome"].tolist()),
            [],
            _build_dropdown_options(df["origem"].tolist()),
            [],
            _build_dropdown_options(df["produto"].tolist()),
            [],
            _build_dropdown_options(df["descricao"].tolist()),
            [],
            _build_dropdown_options(df["tipo"].tolist()),
            [],
        )

    @app.callback(
        Output("kpi-grid", "children"),
        Output("temporal-chart", "figure"),
        Output("product-chart", "figure"),
        Output("ranking-chart", "figure"),
        Output("vendor-chart", "figure"),
        Output("client-chart", "figure"),
        Output("origin-chart", "figure"),
        Output("detail-table", "data"),
        Output("critical-invoice-table", "data"),
        Output("filtered-summary", "children"),
        Input("cmv-data-store", "data"),
        Input("filter-date", "start_date"),
        Input("filter-date", "end_date"),
        Input("filter-cliente", "value"),
        Input("filter-vendedor", "value"),
        Input("filter-origem", "value"),
        Input("filter-produto", "value"),
        Input("filter-descricao", "value"),
        Input("filter-tipo", "value"),
    )
    def update_dashboard(
        store: dict[str, Any] | None,
        start_date: str | None,
        end_date: str | None,
        cliente: list[str] | None,
        vendedor: list[str] | None,
        origem: list[str] | None,
        produto: list[str] | None,
        descricao: list[str] | None,
        tipo: list[str] | None,
    ):
        df, _ = dataframe_from_store(store)

        if df.empty:
            empty = empty_figure("Importe e processe uma base CMV para visualizar o dashboard.")
            return (
                build_kpi_cards(),
                empty,
                empty,
                empty,
                empty,
                empty,
                empty,
                [],
                [],
                "Nenhum registro disponível.",
            )

        filtered = apply_filters(
            df,
            start_date=start_date,
            end_date=end_date,
            cliente=cliente,
            vendedor=vendedor,
            origem=origem,
            produto=produto,
            descricao=descricao,
            tipo=tipo,
        )

        if filtered.empty:
            empty = empty_figure("Nenhum dado encontrado para os filtros selecionados.")
            return (
                build_kpi_cards(),
                empty,
                empty,
                empty,
                empty,
                empty,
                empty,
                [],
                [],
                "Nenhum registro encontrado para os filtros aplicados.",
            )

        kpis = compute_kpis(filtered)
        monthly = aggregate_monthly(filtered)
        products = aggregate_products(filtered)
        vendors = aggregate_dimension(filtered, "vendedor_nome")
        clients = aggregate_dimension(filtered, "nome")
        origins = aggregate_dimension(filtered, "origem")
        critical_invoices = aggregate_critical_invoices(filtered)

        detail_table = _serialize_detail_table(filtered.sort_values("emissao", ascending=False).head(5000))
        critical_table = _serialize_critical_table(critical_invoices)
        total_records = len(filtered)
        visible_records = len(detail_table)
        summary_text = (
            f"{total_records} registros após filtros. "
            f"Exibindo {visible_records} linhas na tabela detalhada."
        )

        return (
            build_kpi_cards(kpis),
            create_temporal_chart(monthly),
            create_product_chart(products),
            create_profit_ranking_chart(products),
            create_vendor_chart(vendors),
            create_client_chart(clients),
            create_origin_chart(origins),
            detail_table,
            critical_table,
            summary_text,
        )
