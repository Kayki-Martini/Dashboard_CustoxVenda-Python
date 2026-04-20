from __future__ import annotations

import sys
from pathlib import Path

from dash import Dash

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cmv_dashboard.callbacks import register_callbacks
from cmv_dashboard.layout import build_layout


app = Dash(
    __name__,
    title="Dashboard Custo x Venda",
    suppress_callback_exceptions=True,
)
server = app.server
app.layout = build_layout()

register_callbacks(app)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8050)
