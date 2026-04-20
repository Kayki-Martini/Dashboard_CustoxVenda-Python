# Dashboard Custo x Venda

Aplicação em `Dash + Plotly` para análise comercial com foco na tabela `CMV`, leitura de Excel, padronização de dados e exploração executiva de custo, venda, lucro, margem e desconto.

## Estrutura sugerida

```text
c:\Projetos\Teste
|-- app.py
|-- requirements.txt
|-- README.md
|-- assets/
|   `-- style.css
`-- src/
    `-- cmv_dashboard/
        |-- __init__.py
        |-- callbacks.py
        |-- charts.py
        |-- config.py
        |-- data_loader.py
        |-- data_processing.py
        |-- layout.py
        `-- metrics.py
```

## O que o projeto entrega

- Upload de arquivo Excel `.xlsx`
- Leitura de múltiplas abas
- Sugestão automática da aba principal com base em nome e aderência das colunas
- Tratamento da tabela `CMV` com padronização de colunas
- Conversão de datas e campos numéricos
- Cálculo de `Lucro`, `Margem Percentual`, `Diferença Tabela x Venda` e `Desconto Percentual`
- KPIs executivos no topo
- Filtros dinâmicos por período, cliente, vendedor, origem, produto, descrição e tipo
- Visualizações interativas de evolução temporal, produto, lucratividade, vendedor, cliente e origem
- Tabela detalhada e tabela de NF-es críticas

## Regras principais de tratamento

- Padronização dos nomes das colunas removendo acentos, espaços e variações de escrita
- Conversão de `Emissão` para data
- Conversão robusta de números com vírgula ou ponto decimal
- Tratamento de nulos com preenchimento operacional em colunas numéricas
- Flags de qualidade para custo zerado, venda zerada, margem negativa e margem baixa

## Como rodar localmente

1. Criar e ativar um ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Instalar as dependências:

```powershell
pip install -r requirements.txt
```

3. Iniciar a aplicação:

```powershell
python app.py
```

4. Abrir no navegador:

```text
http://127.0.0.1:8050
```

## Fluxo de uso

1. Faça upload do Excel.
2. Revise a aba sugerida automaticamente.
3. Ajuste a aba principal se necessário.
4. Explore os KPIs e os filtros.
5. Use a tabela de NF-es críticas para identificar margens baixas ou negativas.

## Melhorias futuras recomendadas

- Persistência de histórico de uploads e parâmetros de filtro
- Exportação para Excel ou PDF dos recortes filtrados
- Cadastro de regras de exceção por cliente, produto ou origem
- Catálogo de qualidade de dados com score por arquivo
- Drill-down por NF-e e por família de produto
- Camada de autenticação e publicação em ambiente corporativo
