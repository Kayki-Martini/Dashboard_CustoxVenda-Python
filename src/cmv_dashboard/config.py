from __future__ import annotations

CANONICAL_COLUMNS = [
    "numero",
    "tipo",
    "emissao",
    "cliente",
    "nome",
    "vendedor",
    "vendedor_nome",
    "origem",
    "produto",
    "descricao",
    "quantidade",
    "un",
    "custo_unitario",
    "custo_total",
    "unit_venda",
    "unit_tabela",
    "total_venda",
    "total_tabela",
]

REQUIRED_COLUMNS = [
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
]

NUMERIC_COLUMNS = [
    "quantidade",
    "custo_unitario",
    "custo_total",
    "unit_venda",
    "unit_tabela",
    "total_venda",
    "total_tabela",
]

TEXT_COLUMNS = [
    "tipo",
    "nome",
    "vendedor_nome",
    "origem",
    "descricao",
    "un",
]

IDENTIFIER_COLUMNS = [
    "numero",
    "cliente",
    "vendedor",
    "produto",
]

COLUMN_ALIASES = {
    "numero": [
        "numero",
        "numero_nfe",
        "numero_nf_e",
        "numero_nf",
        "nota_fiscal",
        "nfe",
        "nf_e",
        "nf",
    ],
    "tipo": [
        "tipo",
        "tipo_documento",
        "documento",
        "doc_tipo",
    ],
    "emissao": [
        "emissao",
        "data_emissao",
        "dt_emissao",
        "emissao_data",
        "data",
    ],
    "cliente": [
        "cliente",
        "codigo_cliente",
        "cliente_codigo",
        "cod_cliente",
        "cliente_id",
    ],
    "nome": [
        "nome",
        "nome_cliente",
        "cliente_nome",
        "razao_social",
        "fantasia",
    ],
    "vendedor": [
        "vendedor",
        "codigo_vendedor",
        "vendedor_codigo",
        "cod_vendedor",
        "vendedor_id",
    ],
    "vendedor_nome": [
        "vendedornome",
        "vendedor_nome",
        "nome_vendedor",
        "representante",
        "representante_nome",
    ],
    "origem": [
        "origem",
        "origem_venda",
        "canal",
        "canal_venda",
        "tipo_origem",
    ],
    "produto": [
        "produto",
        "codigo_produto",
        "produto_codigo",
        "cod_produto",
        "sku",
        "item",
    ],
    "descricao": [
        "descricao",
        "descricao_produto",
        "produto_descricao",
        "desc_produto",
        "item_descricao",
    ],
    "quantidade": [
        "quantidade",
        "qtd",
        "qtde",
        "quant",
    ],
    "un": [
        "un",
        "und",
        "unidade",
        "u_m",
    ],
    "custo_unitario": [
        "custo_unitario",
        "custo_unit",
        "vl_custo_unitario",
        "valor_custo_unitario",
    ],
    "custo_total": [
        "custo_total",
        "total_custo",
        "vl_custo_total",
        "valor_custo_total",
    ],
    "unit_venda": [
        "unit_venda",
        "valor_unit_venda",
        "preco_venda_unitario",
        "preco_unitario_venda",
    ],
    "unit_tabela": [
        "unit_tabela",
        "valor_unit_tabela",
        "preco_tabela_unitario",
        "preco_unitario_tabela",
    ],
    "total_venda": [
        "total_venda",
        "venda_total",
        "valor_total_venda",
        "vl_venda_total",
        "faturamento",
    ],
    "total_tabela": [
        "total_tabela",
        "tabela_total",
        "valor_total_tabela",
        "vl_tabela_total",
    ],
}

KPI_SPECS = [
    ("faturamento_total", "Faturamento Total", "Soma de Total Venda"),
    ("custo_total", "Custo Total", "Soma de Custo Total"),
    ("lucro_total", "Lucro Total", "Venda menos custo"),
    ("margem_media", "Margem % Média", "Média da margem por linha"),
    ("quantidade_total", "Quantidade Vendida", "Volume total comercializado"),
    ("ticket_medio", "Ticket Médio por NF-e", "Total Venda por nota"),
    ("valor_tabela_total", "Valor Total de Tabela", "Referência comercial"),
    ("desconto_medio", "Desconto Médio", "Diferença média vs. tabela"),
]

DETAIL_TABLE_COLUMNS = [
    {"name": "Número", "id": "numero"},
    {"name": "Emissão", "id": "emissao"},
    {"name": "Nome", "id": "nome"},
    {"name": "Vendedor", "id": "vendedor_nome"},
    {"name": "Origem", "id": "origem"},
    {"name": "Produto", "id": "produto"},
    {"name": "Descrição", "id": "descricao"},
    {"name": "Quantidade", "id": "quantidade"},
    {"name": "Custo Total", "id": "custo_total"},
    {"name": "Total Venda", "id": "total_venda"},
    {"name": "Lucro", "id": "lucro"},
    {"name": "Margem %", "id": "margem_percentual"},
]

CRITICAL_INVOICE_COLUMNS = [
    {"name": "Número", "id": "numero"},
    {"name": "Emissão", "id": "emissao"},
    {"name": "Cliente", "id": "nome"},
    {"name": "Vendedor", "id": "vendedor_nome"},
    {"name": "Origem", "id": "origem"},
    {"name": "Custo Total", "id": "custo_total"},
    {"name": "Total Venda", "id": "total_venda"},
    {"name": "Lucro", "id": "lucro"},
    {"name": "Margem %", "id": "margem_percentual"},
]

COLORS = {
    "background": "#f4f7fb",
    "panel": "#ffffff",
    "panel_alt": "#eef4fb",
    "text": "#132238",
    "muted": "#61738c",
    "border": "#d7e0ea",
    "sales": "#2563eb",
    "cost": "#f59e0b",
    "profit": "#0f766e",
    "margin": "#7c3aed",
    "danger": "#dc2626",
    "success": "#059669",
    "warning": "#c2410c",
}
