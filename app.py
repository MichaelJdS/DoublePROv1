# app.py — Double Blaze AI Dashboard v2
# WebSocket real-time + JWT auth + live game status + all Plotly bugs fixed
import os
import json
import logging
from datetime import datetime
from pathlib import Path

import dash
from dash import dcc, html, Input, Output, State, clientside_callback
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import dash_ag_grid as dag

from signal_engine import SignalEngine
from simulator import BettingSimulator
from data_fetcher import BlazeRealTimeFetcher

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Config / JWT ─────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), "blaze_double.db")

def load_config() -> dict:
    path = Path(__file__).parent / "config.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}

cfg = load_config()
JWT_TOKEN = cfg.get("jwt", "")

# ── Core modules ─────────────────────────────────────────────────────────────
engine    = SignalEngine(DB_PATH)
simulator = BettingSimulator(DB_PATH)
fetcher   = BlazeRealTimeFetcher(DB_PATH, jwt=JWT_TOKEN, poll_interval=15)
fetcher.start()

# ── Constants ─────────────────────────────────────────────────────────────────
COLOR_HEX   = {0: "#e2e8f0", 1: "#ef4444", 2: "#7c3aed"}
COLOR_NAMES = {0: "BRANCO",  1: "VERMELHO", 2: "PRETO"}
COLOR_CSS   = {0: "white",   1: "red",       2: "black"}
ENTRY_HEX   = {
    "AGUARDAR": "#64748b", "FRACO": "#f59e0b",
    "MÉDIO": "#3b82f6", "FORTE": "#10b981", "PREMIUM": "#8b5cf6",
}
STRAT_LABELS = {
    "flat": "📏 Flat (Fixo)", "gale": "⬆️ Gale",
    "martingale": "♾️ Martingale", "fibonacci": "🌀 Fibonacci", "dalembert": "📐 D'Alembert",
}
STATUS_ICONS = {
    "waiting":   ("⏳", "AGUARDANDO", "#64748b"),
    "rolling":   ("🎰", "GIRANDO...", "#f59e0b"),
    "completed": ("✅", "RESULTADO", "#10b981"),
    "complete":  ("✅", "RESULTADO", "#10b981"),
}

# ── Dash app ──────────────────────────────────────────────────────────────────
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.CYBORG],
    suppress_callback_exceptions=True,
    title="Double Blaze AI ⚡",
    update_title=None,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server

# ── Helpers ───────────────────────────────────────────────────────────────────

def hex_rgba(hex_color: str, alpha: float = 0.08) -> str:
    """Convert #rrggbb → rgba(r,g,b,alpha) correctly."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def dark_layout(**extra) -> dict:
    """Base Plotly dark layout — no conflicting keys."""
    base = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#94a3b8", size=11),
        margin=dict(l=10, r=10, t=36, b=10),
    )
    base.update(extra)
    return base


def bubble(color: int, roll=None, size: int = 38) -> html.Div:
    css = f"round-bubble bubble-{COLOR_CSS[color]}"
    label = str(roll) if roll is not None else COLOR_NAMES[color][0]
    return html.Div(label, className=css,
                    style={"width": f"{size}px", "height": f"{size}px"},
                    title=f"{COLOR_NAMES[color]} — {roll}")


def stat_card(value, label: str, cls: str = "stat-purple", id_: str = "") -> html.Div:
    kw = {"id": id_} if id_ else {}
    return html.Div([
        html.Div(value, className=f"stat-value {cls}", **kw),
        html.Div(label, className="stat-label"),
    ], className="stat-card")


def entry_badge(entry: str) -> html.Span:
    color = ENTRY_HEX.get(entry, "#64748b")
    icon  = {"AGUARDAR": "⏳", "FRACO": "⚡", "MÉDIO": "🎯", "FORTE": "🔥", "PREMIUM": "💎"}.get(entry, "")
    return html.Span(f"{icon} {entry}", className="entry-badge",
                     style={"background": f"{hex_rgba(color, 0.12)}",
                            "border": f"1px solid {color}88", "color": color})

# ── Layout sections ───────────────────────────────────────────────────────────

def build_header():
    return html.Div([
        dbc.Container([
            dbc.Row([
                dbc.Col([
                    html.Div("⚡ DOUBLE AI", className="app-logo"),
                    html.Div("Sistema Inteligente • Dados ao Vivo", className="app-subtitle"),
                ], width="auto"),
                dbc.Col([
                    # Live game status banner
                    html.Div(id="live-status-banner", className="text-center"),
                ], className="d-flex align-items-center justify-content-center"),
                dbc.Col([
                    html.Div([
                        html.Div(id="connection-status", className="text-end mb-1"),
                        html.Span(id="last-update-label", className="text-muted",
                                  style={"fontSize": "0.72rem"}),
                    ]),
                ], width="auto"),
            ], justify="between", align="center"),
        ], fluid=True),
    ], className="app-header mb-4")


def build_signal_panel():
    return html.Div([
        html.Div("🎯 SINAL ATUAL", className="card-header-custom"),
        html.Div(id="signal-main", style={"padding": "20px"}),
    ], className="glass-card mb-3", id="signal-card-wrapper")


def build_history_panel():
    return html.Div([
        html.Div([
            html.Span("🎰 HISTÓRICO DE RODADAS", className="card-header-custom d-inline"),
            html.Span(id="rounds-count-label", className="text-muted ms-auto",
                      style={"fontSize": "0.75rem"}),
        ], className="card-header-custom d-flex justify-content-between"),
        html.Div(id="rounds-history", className="rounds-container",
                 style={"padding": "16px", "maxHeight": "200px", "overflowY": "auto"}),
    ], className="glass-card mb-3")


def build_stats_sidebar():
    return html.Div([
        html.Div([
            html.Div("📊 PERFORMANCE", className="card-header-custom"),
            html.Div(id="performance-stats", style={"padding": "16px"}),
        ], className="glass-card mb-3"),
        html.Div([
            html.Div("⚪ HAZARD BRANCA", className="card-header-custom"),
            html.Div(id="white-hazard-panel", style={"padding": "16px"}),
        ], className="glass-card mb-3"),
        html.Div([
            html.Div("🌡️ REGIME DE MERCADO", className="card-header-custom"),
            html.Div(id="regime-panel", style={"padding": "16px"}),
        ], className="glass-card"),
    ])


def build_charts():
    return dbc.Row([
        dbc.Col([
            html.Div([
                html.Div("🎨 DISTRIBUIÇÃO", className="card-header-custom"),
                dcc.Graph(id="color-dist-chart", style={"height": "280px"},
                          config={"displayModeBar": False}),
            ], className="glass-card"),
        ], md=4),
        dbc.Col([
            html.Div([
                html.Div("📈 FREQUÊNCIA TEMPORAL", className="card-header-custom"),
                dcc.Graph(id="freq-chart", style={"height": "280px"},
                          config={"displayModeBar": False}),
            ], className="glass-card"),
        ], md=5),
        dbc.Col([
            html.Div([
                html.Div("🔄 MARKOV", className="card-header-custom"),
                dcc.Graph(id="markov-chart", style={"height": "280px"},
                          config={"displayModeBar": False}),
            ], className="glass-card"),
        ], md=3),
    ], className="mb-4 g-3")


def build_tabs():
    return html.Div([
        dbc.Tabs([
            dbc.Tab(label="🎰 Simulador",   tab_id="tab-sim"),
            dbc.Tab(label="📈 Estatísticas", tab_id="tab-stats"),
            dbc.Tab(label="🏆 Estratégias", tab_id="tab-strats"),
            dbc.Tab(label="⚙️ Config JWT",  tab_id="tab-cfg"),
        ], id="main-tabs", active_tab="tab-sim",
           style={"borderBottom": "1px solid rgba(255,255,255,0.08)"}),
        html.Div(id="tab-content", style={"paddingTop": "20px"}),
    ], className="glass-card", style={"padding": "16px"})


def build_simulator_tab():
    return html.Div([
        html.Div([
            html.Div("⚙️ CONFIGURAÇÕES", className="card-header-custom"),
            html.Div([
                dbc.Row([
                    dbc.Col([
                        html.Label("Cor para Apostar", className="form-label"),
                        dcc.Dropdown(
                            [{"label": "⚫ PRETO", "value": 2},
                             {"label": "🔴 VERMELHO", "value": 1},
                             {"label": "⚪ BRANCO", "value": 0}],
                            value=2, id="sim-color", clearable=False),
                    ], md=3),
                    dbc.Col([
                        html.Label("Estratégia", className="form-label"),
                        dcc.Dropdown(
                            [{"label": v, "value": k} for k, v in STRAT_LABELS.items()],
                            value="gale", id="sim-strategy", clearable=False),
                    ], md=3),
                    dbc.Col([
                        html.Label("Banca Inicial (R$)", className="form-label"),
                        dbc.Input(id="sim-bank", type="number", value=1000, min=100, step=100),
                    ], md=2),
                    dbc.Col([
                        html.Label("% por Aposta", className="form-label"),
                        dbc.Input(id="sim-pct", type="number", value=2, min=0.5, max=20, step=0.5),
                    ], md=2),
                    dbc.Col([
                        html.Label("Máx. Gale", className="form-label"),
                        dcc.Dropdown(
                            [{"label": f"{i} Gale{'s' if i>1 else ''}", "value": i} for i in range(5)],
                            value=2, id="sim-gale", clearable=False),
                    ], md=2),
                ], className="g-3 mb-3"),
                html.Button("▶ SIMULAR AGORA", id="sim-btn", className="btn-simulate", n_clicks=0),
            ], style={"padding": "16px"}),
        ], className="glass-card mb-3"),
        html.Div(id="sim-results"),
        html.Div(id="sim-comparison"),
    ])


def build_config_tab():
    """Tab para atualizar JWT sem reiniciar o app."""
    return html.Div([
        html.Div([
            html.Div("🔑 CONFIGURAÇÃO JWT", className="card-header-custom"),
            html.Div([
                html.P([
                    "O JWT expira após ~48h. ",
                    html.Span("Para obter novo token: ", style={"fontWeight": "600"}),
                    "entre em blaze.bet.br → F12 → Network → copie o header ",
                    html.Code("Authorization: Bearer ..."),
                ], style={"fontSize": "0.85rem", "color": "#94a3b8", "marginBottom": "16px"}),

                html.Label("JWT Token Atual:", className="form-label"),
                dbc.Textarea(
                    id="jwt-input",
                    value=JWT_TOKEN,
                    placeholder="Cole aqui seu novo JWT...",
                    rows=4,
                    style={"fontFamily": "monospace", "fontSize": "0.75rem",
                           "background": "rgba(255,255,255,0.05)", "color": "#e2e8f0",
                           "border": "1px solid rgba(255,255,255,0.1)"},
                ),
                html.Div([
                    html.Button("💾 Salvar & Aplicar JWT", id="jwt-save-btn",
                                className="btn-simulate mt-3", n_clicks=0),
                    html.Span(id="jwt-save-status", className="ms-3",
                              style={"fontSize": "0.85rem", "color": "#10b981"}),
                ]),

                html.Hr(style={"borderColor": "rgba(255,255,255,0.06)", "margin": "24px 0"}),

                html.H6("📡 Status da Conexão", style={"color": "#8b5cf6", "marginBottom": "12px"}),
                html.Div(id="connection-detail-panel"),
            ], style={"padding": "20px"}),
        ], className="glass-card"),
    ])

# ── App Layout ────────────────────────────────────────────────────────────────

app.layout = html.Div([
    dcc.Store(id="signal-store",     storage_type="memory"),
    dcc.Store(id="prev-entry-store", storage_type="memory", data=""),
    dcc.Store(id="prev-game-id",     storage_type="memory", data=""),

    # Fast interval: 5s — para live status e histórico
    dcc.Interval(id="fast-interval",    interval=5_000,  n_intervals=0),
    # Slow interval: 15s — para análise de sinal (mais pesado)
    dcc.Interval(id="refresh-interval", interval=15_000, n_intervals=0),

    build_header(),

    dbc.Container([
        dbc.Row([
            dbc.Col([build_signal_panel(), build_history_panel()], md=8),
            dbc.Col([build_stats_sidebar()], md=4),
        ], className="mb-4 g-3"),
        build_charts(),
        build_tabs(),
        html.Div([
            html.Hr(style={"borderColor": "rgba(255,255,255,0.06)", "margin": "32px 0 16px"}),
            html.P("⚡ Double Blaze AI • Dados Ao Vivo • Use com responsabilidade",
                   className="text-muted text-center mb-0",
                   style={"fontSize": "0.75rem"}),
        ]),
    ], fluid=True),
], style={"background": "#080810", "minHeight": "100vh", "fontFamily": "Inter, sans-serif"})

# ── CALLBACKS ────────────────────────────────────────────────────────────────

# 1. Live game status banner (fast interval)
@app.callback(
    Output("live-status-banner", "children"),
    Output("connection-status",  "children"),
    Output("last-update-label",  "children"),
    Input("fast-interval", "n_intervals"),
)
def update_live_status(_):
    st = fetcher.status()
    game = st.get("current_game", {})
    status = game.get("status", "waiting")
    icon, label, color = STATUS_ICONS.get(status, ("⏳", "AGUARDANDO", "#64748b"))

    # Banner central
    if status in ("completed", "complete") and game.get("color") is not None:
        c = game["color"]
        banner = html.Div([
            html.Span(f"{icon} {label}: ", style={"color": "#94a3b8", "fontSize": "0.9rem"}),
            html.Span(game.get("color_name", ""),
                      style={"color": COLOR_HEX.get(c, "#fff"), "fontWeight": "900",
                             "fontSize": "1.1rem"}),
            html.Span(f" (#{game.get('roll', '?')})",
                      style={"color": "#64748b", "fontSize": "0.85rem"}),
        ], className="live-result-pill")
    elif status == "rolling":
        banner = html.Div([
            html.Span("🎰 ", style={"fontSize": "1.2rem"}),
            html.Span("GIRANDO...",
                      style={"color": "#f59e0b", "fontWeight": "900",
                             "fontSize": "1.1rem", "animation": "pulse 1s infinite"}),
        ], className="live-result-pill rolling-anim")
    else:
        banner = html.Div([
            html.Span("⏳ AGUARDANDO PRÓXIMA RODADA",
                      style={"color": "#64748b", "fontSize": "0.9rem", "fontWeight": "600"}),
        ], className="live-result-pill")

    # Connection pill
    ws_ok = st.get("ws_connected", False)
    err   = st.get("last_error", "")
    if ws_ok:
        conn = html.Div([
            html.Div(className="live-dot"),
            html.Span("WebSocket AO VIVO",
                      style={"fontSize": "0.72rem", "fontWeight": "700", "color": "#10b981"}),
        ], className="live-pill d-inline-flex")
    elif err and "JWT" in err:
        conn = html.Span("🔑 JWT Expirado",
                         style={"color": "#ef4444", "fontSize": "0.75rem", "fontWeight": "700"})
    else:
        conn = html.Div([
            html.Div(className="live-dot", style={"background": "#f59e0b"}),
            html.Span("REST Polling (5s)",
                      style={"fontSize": "0.72rem", "fontWeight": "700", "color": "#f59e0b"}),
        ], className="live-pill d-inline-flex")

    ts = f"Atualizado: {datetime.now().strftime('%H:%M:%S')}"
    return banner, conn, ts


# 2. Fetch signal (slow refresh)
@app.callback(
    Output("signal-store", "data"),
    Input("refresh-interval", "n_intervals"),
)
def fetch_signal(_):
    try:
        return engine.get_signal().to_dict()
    except Exception as e:
        logger.error(f"Signal error: {e}")
        return {}


# 3. Render signal panel
@app.callback(
    Output("signal-main",         "children"),
    Output("signal-card-wrapper", "className"),
    Input("signal-store", "data"),
)
def render_signal(sig):
    if not sig:
        return html.Div("Carregando análise...", className="text-muted text-center py-4"), "glass-card mb-3"

    entry_type = sig.get("entry_type", "AGUARDAR")
    color_int  = sig.get("color", 2)
    color_name = sig.get("color_name", "PRETO")
    confidence = sig.get("confidence", 0)
    strategies = sig.get("strategies_firing", [])
    gale       = sig.get("gale_suggested", 2)
    votes      = sig.get("top_color_by_votes", {})

    conf_color  = ENTRY_HEX.get(entry_type, "#64748b")
    card_class  = f"glass-card mb-3 signal-{entry_type.lower()}" if entry_type in ("FORTE", "PREMIUM") else "glass-card mb-3"
    circle_cls  = f"color-circle color-{COLOR_CSS[color_int]}"

    content = html.Div([
        dbc.Row([
            # Left — cor + badge + confiança
            dbc.Col([
                html.Div([
                    html.Div(color_name[0], className=circle_cls),
                    html.H2(color_name, className="text-center mb-1",
                            style={"fontWeight": "900", "color": COLOR_HEX[color_int]}),
                    html.Div(entry_badge(entry_type), className="text-center mb-3"),

                    html.Div([
                        html.Div([
                            html.Span("Confiança", style={"fontSize": "0.78rem", "color": "#94a3b8"}),
                            html.Span(f"{confidence:.1f}%",
                                      style={"fontSize": "1.2rem", "fontWeight": "800", "color": conf_color}),
                        ], className="d-flex justify-content-between align-items-center mb-1"),
                        html.Div([
                            html.Div(style={
                                "height": "10px", "borderRadius": "999px",
                                "background": f"linear-gradient(90deg, {conf_color}, {hex_rgba(conf_color, 0.5)})",
                                "width": f"{min(confidence, 100)}%",
                                "transition": "width 0.8s ease",
                            }),
                        ], className="confidence-bar-container"),
                    ], className="mb-3"),

                    html.Div([
                        html.Span("🛡️ Gale: ", style={"color": "#94a3b8", "fontSize": "0.82rem"}),
                        html.Span(f"{gale}x", style={"fontWeight": "700", "color": "#f59e0b"}),
                    ], className="text-center"),
                ], className="text-center"),
            ], md=4),

            # Middle — estratégias
            dbc.Col([
                html.Div("⚡ ESTRATÉGIAS DISPARANDO",
                         style={"fontSize": "0.72rem", "color": "#64748b",
                                "textTransform": "uppercase", "letterSpacing": "0.5px",
                                "marginBottom": "8px", "fontWeight": "700"}),
                *([
                    html.Div([
                        html.Div([
                            html.Span(s["name"], style={"fontSize": "0.82rem", "fontWeight": "600"}),
                            html.Span(f" {s['acc']:.0f}%",
                                      style={"fontSize": "0.75rem", "color": "#10b981", "marginLeft": "6px"}),
                        ], className="d-flex align-items-center"),
                        html.Div(
                            html.Div(style={
                                "height": "3px", "borderRadius": "2px",
                                "background": "linear-gradient(90deg, #8b5cf6, #06b6d4)",
                                "width": f"{min(s['acc'], 100)}%",
                            }),
                            style={"background": "rgba(255,255,255,0.06)", "borderRadius": "2px",
                                   "height": "3px", "marginBottom": "6px"},
                        ),
                    ])
                    for s in strategies[:6]
                ] if strategies else [
                    html.Div("Nenhuma estratégia disparando",
                             className="text-muted", style={"fontSize": "0.82rem", "fontStyle": "italic"}),
                ]),
            ], md=5),

            # Right — Markov/votes
            dbc.Col([
                html.Div("🔄 PROBABILIDADES",
                         style={"fontSize": "0.72rem", "color": "#64748b",
                                "textTransform": "uppercase", "letterSpacing": "0.5px",
                                "marginBottom": "8px", "fontWeight": "700"}),
                *[
                    html.Div([
                        html.Div([
                            html.Span(name, style={"fontSize": "0.8rem", "fontWeight": "600",
                                                    "color": c_hex}),
                            html.Span(f" {pct:.1f}%",
                                      style={"fontSize": "0.75rem", "color": "#94a3b8",
                                             "marginLeft": "auto"}),
                        ], className="d-flex justify-content-between"),
                        html.Div(
                            html.Div(style={
                                "height": "5px", "borderRadius": "3px",
                                "background": c_hex,
                                "width": f"{min(pct, 100)}%",
                                "opacity": "0.85",
                                "transition": "width 0.6s ease",
                            }),
                            style={"background": "rgba(255,255,255,0.06)", "borderRadius": "3px",
                                   "height": "5px", "marginBottom": "8px"},
                        ),
                    ])
                    for (name, pct), c_hex in zip(
                        votes.items(),
                        [COLOR_HEX[0], COLOR_HEX[1], COLOR_HEX[2]],
                    )
                ],
            ], md=3),
        ], className="g-3"),
    ])

    return content, card_class


# 4. Rounds history
@app.callback(
    Output("rounds-history",    "children"),
    Output("rounds-count-label", "children"),
    Input("fast-interval", "n_intervals"),
)
def update_rounds(_):
    try:
        results = engine.get_recent_results(60)
        bubbles = [bubble(r["color"], r["roll"]) for r in results[:60]]
        count   = engine.get_total_count()
        return bubbles, f"{count:,} giros no banco"
    except Exception as e:
        logger.error(f"Rounds error: {e}")
        return [], ""


# 5. Performance sidebar
@app.callback(
    Output("performance-stats", "children"),
    Input("refresh-interval", "n_intervals"),
)
def update_perf(_):
    try:
        s     = engine.get_stats()
        total = s["pred_total"] or 0
        wins  = s["pred_wins"]  or 0
        rate  = s["pred_winrate"]
        losses = total - wins

        return html.Div([
            dbc.Row([
                dbc.Col(stat_card(wins,   "Acertos", "stat-green"), width=6),
                dbc.Col(stat_card(losses, "Erros",   "stat-red"),   width=6),
            ], className="g-2 mb-2"),
            dbc.Row([
                dbc.Col(stat_card(f"{rate:.1f}%", "Winrate", "stat-blue"),    width=6),
                dbc.Col(stat_card(total,           "Total",   "stat-purple"), width=6),
            ], className="g-2 mb-2"),
            html.Div("Por cor:", style={"fontSize": "0.72rem", "color": "#64748b",
                                        "textTransform": "uppercase", "marginTop": "8px",
                                        "marginBottom": "6px"}),
            *[
                html.Div([
                    html.Span(name, style={"fontSize": "0.78rem",
                                           "color": COLOR_HEX.get(i, "#fff"),
                                           "fontWeight": "600"}),
                    html.Span(f" {data['winrate']:.0f}% ({data['wins']}/{data['total']})",
                              style={"fontSize": "0.73rem", "color": "#94a3b8", "marginLeft": "auto"}),
                ], className="d-flex justify-content-between mb-1")
                for i, (name, data) in enumerate(s["color_perf"].items())
            ],
        ])
    except Exception as e:
        return html.Div(f"Erro: {e}", className="text-danger small")


# 6. White hazard
@app.callback(
    Output("white-hazard-panel", "children"),
    Input("signal-store", "data"),
)
def update_hazard(sig):
    if not sig:
        return html.Div("...", className="text-muted")
    hazard = sig.get("white_hazard", 0)
    dist   = sig.get("dist_last_white", 0)
    color  = "#10b981" if hazard < 40 else ("#f59e0b" if hazard < 70 else "#ef4444")
    msg    = ("⚠️ ALTA PRESSÃO!" if hazard > 70 else
              "⚡ Pressão moderada" if hazard > 45 else "✅ Pressão baixa")
    return html.Div([
        html.Div([
            html.Span(f"{hazard:.0f}%",
                      style={"fontSize": "2rem", "fontWeight": "900", "color": color}),
            html.Span(f"  ({dist} sem branca)",
                      style={"fontSize": "0.77rem", "color": "#64748b", "marginLeft": "6px"}),
        ], className="mb-2"),
        html.Div(className="hazard-bar",
                 style={"position": "relative"},
                 children=[html.Div(className="hazard-indicator",
                                    style={"left": f"{min(hazard, 98)}%"})]),
        html.Div(msg, style={"fontSize": "0.75rem", "color": color,
                              "marginTop": "8px", "fontWeight": "600"}),
    ])


# 7. Regime
@app.callback(
    Output("regime-panel", "children"),
    Input("signal-store", "data"),
)
def update_regime(sig):
    if not sig:
        return html.Div("...", className="text-muted")
    regime = sig.get("regime", "normal")
    info = {
        "normal":         ("NORMAL",          "✅", "#64748b", "Mercado estável. Estratégias padrão."),
        "trending":       ("TENDÊNCIA",        "📈", "#ef4444", "Sequência tendenciada. Continue na cor dominante."),
        "volatile":       ("VOLÁTIL",          "⚡", "#f59e0b", "Alta alternância. Cuidado ao dobrar."),
        "mean_reverting": ("REVERSÃO À MÉDIA", "🔄", "#10b981", "Reversão provável. Aposte contra a tendência."),
    }
    label, icon, color, desc = info.get(regime, ("NORMAL", "✅", "#64748b", ""))
    return html.Div([
        html.Div([
            html.Span(f"{icon} ", style={"fontSize": "1.4rem"}),
            html.Span(label, style={"color": color, "fontSize": "1rem", "fontWeight": "800"}),
        ], className="mb-2"),
        html.Div(desc, style={"fontSize": "0.78rem", "color": "#94a3b8"}),
    ])


# 8. Distribution chart
@app.callback(
    Output("color-dist-chart", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def dist_chart(_):
    try:
        s    = engine.get_stats()
        dist = s.get("dist_200", {})
        vals = [dist.get(0, 0), dist.get(1, 0), dist.get(2, 0)]
        fig  = go.Figure(go.Pie(
            labels=["BRANCO (14x)", "VERMELHO (2x)", "PRETO (2x)"],
            values=vals,
            marker_colors=["#e2e8f0", "#ef4444", "#7c3aed"],
            hole=0.55,
            textinfo="percent",
            textfont=dict(size=12),
            hovertemplate="%{label}<br>%{value} rodadas (%{percent})<extra></extra>",
        ))
        fig.update_layout(**dark_layout(
            title=dict(text="Últimas 200 rodadas", font=dict(size=12, color="#64748b"), x=0.5),
            showlegend=True,
            legend=dict(orientation="h", y=-0.18, font=dict(size=10)),
        ))
        fig.add_annotation(
            text=f"{sum(vals)}<br>total",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=13, color="#94a3b8"),
        )
        return fig
    except Exception as e:
        logger.error(f"Dist chart: {e}")
        return go.Figure()


# 9. Frequency chart
@app.callback(
    Output("freq-chart", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def freq_chart(_):
    try:
        data = engine.get_freq_history(40)
        if not data:
            return go.Figure()

        colors_map = [
            ("Vermelho", data["red"],   "#ef4444"),
            ("Preto",    data["black"], "#8b5cf6"),
            ("Branco",   data["white"], "#e2e8f0"),
        ]
        fig = go.Figure()
        for name, values, hex_c in colors_map:
            fig.add_trace(go.Scatter(
                y=values, mode="lines", name=name,
                line=dict(color=hex_c, width=2),
                fill="tozeroy",
                fillcolor=hex_rgba(hex_c, 0.07),
                hovertemplate=f"{name}: %{{y:.1f}}%<extra></extra>",
            ))
        fig.add_hline(y=46.4, line_dash="dot", line_color="rgba(239,68,68,0.3)",  line_width=1)
        fig.add_hline(y=7.1,  line_dash="dot", line_color="rgba(226,232,240,0.2)", line_width=1)
        fig.update_layout(**dark_layout(
            title=dict(text="Frequência (janela 20)", font=dict(size=12, color="#64748b"), x=0.5),
            showlegend=True,
            legend=dict(orientation="h", y=-0.2, font=dict(size=10)),
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.05)",
                       ticksuffix="%", range=[0, 80]),
        ))
        return fig
    except Exception as e:
        logger.error(f"Freq chart: {e}")
        return go.Figure()


# 10. Markov heatmap
@app.callback(
    Output("markov-chart", "figure"),
    Input("refresh-interval", "n_intervals"),
)
def markov_chart(_):
    try:
        matrix = engine.get_markov_matrix(500)
        labels = ["Branco", "Vermelho", "Preto"]
        z      = [[round(v * 100, 1) for v in row] for row in matrix]
        text   = [[f"{v:.0f}%" for v in row] for row in z]
        fig    = go.Figure(go.Heatmap(
            z=z, x=labels, y=labels, text=text, texttemplate="%{text}",
            textfont=dict(size=12, color="white"),
            colorscale=[[0, "#0f0f1a"], [0.5, "#6d28d9"], [1, "#c4b5fd"]],
            showscale=False,
            hovertemplate="De %{y} → Para %{x}: %{z:.1f}%<extra></extra>",
        ))
        fig.update_layout(**dark_layout(
            title=dict(text="De → Para (últimas 500)", font=dict(size=11, color="#64748b"), x=0.5),
            xaxis=dict(title="Para", side="bottom",
                       gridcolor="transparent", zerolinecolor="transparent"),
            yaxis=dict(title="De",
                       gridcolor="transparent", zerolinecolor="transparent"),
        ))
        return fig
    except Exception as e:
        logger.error(f"Markov chart: {e}")
        return go.Figure()


# 11. Tab content
@app.callback(
    Output("tab-content", "children"),
    Input("main-tabs", "active_tab"),
)
def switch_tab(tab):
    if tab == "tab-sim":    return build_simulator_tab()
    if tab == "tab-stats":  return html.Div(id="stats-full-content")
    if tab == "tab-strats": return build_strategies_tab()
    if tab == "tab-cfg":    return build_config_tab()
    return html.Div()


def build_strategies_tab():
    col_defs = [
        {"field": "rank",        "headerName": "#",           "width": 55},
        {"field": "name",        "headerName": "Estratégia",  "width": 200},
        {"field": "family",      "headerName": "Família",     "width": 120},
        {"field": "target_name", "headerName": "Alvo",        "width": 100},
        {"field": "train_acc",   "headerName": "Train %",     "width": 100, "type": "numericColumn"},
        {"field": "wf_acc",      "headerName": "WalkFwd %",   "width": 110, "type": "numericColumn",
         "cellStyle": {"color": "#10b981", "fontWeight": "700"}},
        {"field": "recent_acc",  "headerName": "Recente %",  "width": 105, "type": "numericColumn"},
        {"field": "wf_matches",  "headerName": "Matches",     "width": 100, "type": "numericColumn"},
        {"field": "weight",      "headerName": "Peso",        "width": 90,  "type": "numericColumn"},
    ]
    strats = engine.get_top_strategies(50)
    return html.Div([
        html.Div([
            html.Span(f"🏆 {len(strats)} Estratégias Ativas", style={"color": "#10b981", "fontWeight": "600"}),
            html.Span(" — Walk-Forward Accuracy", style={"color": "#64748b", "fontSize": "0.8rem"}),
        ], style={"marginBottom": "12px"}),
        dag.AgGrid(
            id="strategies-grid",
            rowData=strats,
            columnDefs=col_defs,
            defaultColDef={"resizable": True, "filter": True, "sortable": True},
            dashGridOptions={"pagination": True, "paginationPageSize": 20, "animateRows": True},
            className="ag-theme-alpine-dark",
            style={"height": "420px"},
        ),
    ])


# 12. Stats tab
@app.callback(
    Output("stats-full-content", "children"),
    Input("refresh-interval", "n_intervals"),
    Input("main-tabs", "active_tab"),
    prevent_initial_call=False,
)
def stats_tab(_, tab):
    if tab != "tab-stats":
        return html.Div()
    try:
        s      = engine.get_stats()
        total  = s["total_rounds"]
        df     = s["dist_full"]
        d200   = s.get("dist_200", {})
        pct    = lambda d, k: round(d.get(k, 0) / max(sum(d.values()), 1) * 100, 1)
        return dbc.Row([
            dbc.Col([
                html.H6("📊 Distribuição Global", className="mb-3",
                        style={"color": "#8b5cf6", "fontWeight": "700"}),
                dbc.Row([
                    dbc.Col(stat_card(total, "Total Giros", "stat-purple"), width=6),
                    dbc.Col(stat_card(f"{pct(df,1):.1f}%", "% Vermelho", "stat-red"), width=6),
                ], className="g-2 mb-2"),
                dbc.Row([
                    dbc.Col(stat_card(f"{pct(df,2):.1f}%", "% Preto",   "stat-purple"), width=6),
                    dbc.Col(stat_card(f"{pct(df,0):.1f}%", "% Branco",  "stat-yellow"), width=6),
                ], className="g-2 mb-2"),
                html.Hr(style={"borderColor": "rgba(255,255,255,0.06)"}),
                html.H6("Últimas 200", style={"color": "#64748b", "fontSize": "0.8rem"}),
                dbc.Row([
                    dbc.Col(stat_card(f"{pct(d200,1):.1f}%", "Verm.", "stat-red"),    width=4),
                    dbc.Col(stat_card(f"{pct(d200,2):.1f}%", "Pret.", "stat-purple"), width=4),
                    dbc.Col(stat_card(f"{pct(d200,0):.1f}%", "Bran.", "stat-yellow"), width=4),
                ], className="g-2"),
            ], md=4),
            dbc.Col([
                html.H6("🏆 Performance por Cor", className="mb-3",
                        style={"color": "#10b981", "fontWeight": "700"}),
                *[
                    html.Div([
                        html.Div([
                            html.Span(name, style={"fontWeight": "700", "color": COLOR_HEX.get(i, "#fff")}),
                            html.Span(f" {data['winrate']:.1f}%",
                                      style={"fontWeight": "800", "color": "#10b981",
                                             "fontSize": "1.1rem", "marginLeft": "auto"}),
                        ], className="d-flex justify-content-between mb-1"),
                        html.Div(
                            html.Div(style={
                                "height": "6px", "borderRadius": "3px",
                                "background": COLOR_HEX.get(i, "#fff"),
                                "width": f"{min(data['winrate'], 100)}%",
                                "opacity": "0.85",
                            }),
                            style={"background": "rgba(255,255,255,0.06)", "borderRadius": "3px",
                                   "height": "6px", "marginBottom": "10px"},
                        ),
                        html.Div(f"{data['wins']} vitórias / {data['total']} apostas",
                                 style={"fontSize": "0.75rem", "color": "#64748b", "marginBottom": "14px"}),
                    ])
                    for i, (name, data) in enumerate(s["color_perf"].items())
                ],
                dbc.Row([
                    dbc.Col(stat_card(s["current_win_streak"],  "Seq. Win",  "stat-green"), width=6),
                    dbc.Col(stat_card(s["current_loss_streak"], "Seq. Loss", "stat-red"),   width=6),
                ], className="g-2"),
            ], md=4),
            dbc.Col([
                html.H6("⚙️ Status Sistema", className="mb-3",
                        style={"color": "#06b6d4", "fontWeight": "700"}),
                html.Div(id="connection-detail-panel"),
            ], md=4),
        ], className="g-3")
    except Exception as e:
        return html.Div(f"Erro: {e}", className="text-danger")


# 13. Connection detail panel
@app.callback(
    Output("connection-detail-panel", "children"),
    Input("fast-interval", "n_intervals"),
)
def connection_panel(_):
    st = fetcher.status()
    rows = [
        ("WS Conectado",   "🟢 SIM" if st["ws_connected"] else "🔴 NÃO"),
        ("Último Fetch",   st["last_fetch"] or "—"),
        ("Total Fetches",  str(st["fetch_count"])),
        ("Novos Giros",    str(st["new_since_start"])),
        ("Último Round",   st["last_round_id"][:12] + "..." if len(st.get("last_round_id",""))>12 else st.get("last_round_id","—")),
        ("Erro",           st["last_error"] or "Nenhum"),
    ]
    return html.Div([
        html.Div([
            html.Span(k, style={"color": "#64748b", "fontSize": "0.8rem"}),
            html.Span(v, style={"fontSize": "0.8rem",
                                 "color": "#ef4444" if k == "Erro" and v != "Nenhum" else "#e2e8f0",
                                 "marginLeft": "auto", "fontWeight": "600" if k == "WS Conectado" else "400"}),
        ], className="d-flex justify-content-between mb-2")
        for k, v in rows
    ], style={"padding": "16px", "background": "rgba(255,255,255,0.03)",
               "borderRadius": "12px", "border": "1px solid rgba(255,255,255,0.06)"})


# 14. Simulator
@app.callback(
    Output("sim-results",    "children"),
    Output("sim-comparison", "children"),
    Input("sim-btn", "n_clicks"),
    State("sim-color",    "value"),
    State("sim-strategy", "value"),
    State("sim-bank",     "value"),
    State("sim-pct",      "value"),
    State("sim-gale",     "value"),
    prevent_initial_call=True,
)
def run_sim(n, color, strategy, bank, pct, gale):
    if not n:
        return html.Div(), html.Div()
    try:
        bank  = float(bank or 1000)
        pct   = float(pct  or 2.0)
        gale  = int(gale   or 2)
        color = int(color  or 2)

        result = simulator.simulate(
            signal_color=color, strategy=strategy,
            initial_bank=bank, bet_pct=pct, max_gale=gale,
        )
        s = result.summary()

        profit_color = "#10b981" if s["net_profit"] >= 0 else "#ef4444"
        sign = "+" if s["net_profit"] >= 0 else ""

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            y=s["bank_history"], mode="lines",
            line=dict(color="#8b5cf6", width=2),
            fill="tozeroy", fillcolor=hex_rgba("#8b5cf6", 0.08),
            name="Banca",
            hovertemplate="R$ %{y:.2f}<extra></extra>",
        ))
        fig.add_hline(y=bank, line_dash="dot",
                      line_color="rgba(255,255,255,0.2)", line_width=1,
                      annotation_text="Banca inicial", annotation_font_size=10)
        fig.update_layout(**dark_layout(
            title=dict(text=f"Evolução da Banca — {STRAT_LABELS.get(strategy, strategy)}",
                       font=dict(size=13, color="#94a3b8"), x=0.5),
            yaxis=dict(tickprefix="R$ ",
                       gridcolor="rgba(255,255,255,0.05)",
                       zerolinecolor="rgba(255,255,255,0.05)"),
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)",
                       zerolinecolor="rgba(255,255,255,0.05)"),
            height=300,
        ))

        col_defs = [
            {"field": "round",      "headerName": "#",        "width": 65},
            {"field": "predicted",  "headerName": "Aposta",   "width": 110},
            {"field": "actual",     "headerName": "Result.",  "width": 110},
            {"field": "action",     "headerName": "Ação",     "width": 90,  "cellStyle": {"fontWeight": "700"}},
            {"field": "gale_level", "headerName": "Gale",     "width": 75},
            {"field": "bet",        "headerName": "Valor",    "width": 110, "type": "numericColumn",
             "valueFormatter": {"function": "params.value.toFixed(2)"}},
            {"field": "pnl",        "headerName": "P&L",      "width": 110, "type": "numericColumn",
             "cellStyle": {"function": "params.value >= 0 ? {'color':'#10b981','fontWeight':'700'} : {'color':'#ef4444','fontWeight':'700'}"}},
            {"field": "bank",       "headerName": "Banca",    "width": 110, "type": "numericColumn"},
        ]

        results_section = html.Div([
            dbc.Row([
                dbc.Col(html.Div([
                    html.Div(f"{sign}R$ {s['net_profit']:.2f}",
                             style={"fontSize": "2rem", "fontWeight": "900", "color": profit_color}),
                    html.Div("Lucro / Prejuízo", className="stat-label"),
                ], className="stat-card text-center"), md=2),
                dbc.Col(stat_card(f"{s['roi']:.1f}%",  "ROI",      "stat-green" if s["roi"] >= 0 else "stat-red"), md=2),
                dbc.Col(stat_card(f"{s['winrate']:.1f}%", "Winrate", "stat-blue"),    md=2),
                dbc.Col(stat_card(s["wins"],   "Vitórias", "stat-green"),  md=2),
                dbc.Col(stat_card(s["losses"], "Derrotas", "stat-red"),    md=2),
                dbc.Col(stat_card(f"{s['max_drawdown_pct']:.1f}%", "Max DD", "stat-yellow"), md=2),
            ], className="g-2 mb-3"),
            dbc.Row([
                dbc.Col(stat_card(s["max_win_streak"],  "Seq. Win",    "stat-green"),  md=3),
                dbc.Col(stat_card(s["max_loss_streak"], "Seq. Loss",   "stat-red"),    md=3),
                dbc.Col(stat_card(s["total_bets"],      "Apostas",     "stat-purple"), md=3),
                dbc.Col(stat_card(f"R$ {s['final_bank']:.0f}", "Banca Final", "stat-blue"), md=3),
            ], className="g-2 mb-3"),
            dcc.Graph(figure=fig, config={"displayModeBar": False}, className="mb-3"),
            html.Div("📋 Rodadas Simuladas",
                     style={"fontSize": "0.75rem", "color": "#64748b",
                            "textTransform": "uppercase", "marginBottom": "8px"}),
            dag.AgGrid(
                rowData=s["records"],
                columnDefs=col_defs,
                defaultColDef={"resizable": True, "sortable": True, "filter": True},
                dashGridOptions={"pagination": True, "paginationPageSize": 15, "animateRows": True},
                className="ag-theme-alpine-dark",
                style={"height": "360px"},
            ),
        ])

        # Compare all strategies
        comp = simulator.compare_strategies(signal_color=color, initial_bank=bank, bet_pct=pct, max_gale=gale)
        comp_cols = [
            {"field": "strategy", "headerName": "Estratégia",  "width": 180},
            {"field": "winrate",  "headerName": "Winrate %",   "width": 120, "type": "numericColumn"},
            {"field": "roi",      "headerName": "ROI %",       "width": 100, "type": "numericColumn",
             "cellStyle": {"function": "params.value >= 0 ? {'color':'#10b981','fontWeight':'700'} : {'color':'#ef4444','fontWeight':'700'}"}},
            {"field": "profit",   "headerName": "Lucro (R$)",  "width": 130, "type": "numericColumn"},
            {"field": "drawdown", "headerName": "Max DD %",    "width": 115, "type": "numericColumn"},
            {"field": "wins",     "headerName": "Vitórias",    "width": 95,  "type": "numericColumn"},
            {"field": "losses",   "headerName": "Derrotas",    "width": 95,  "type": "numericColumn"},
        ]
        comp_rows = [
            {"strategy": STRAT_LABELS.get(k, k), "winrate": v["winrate"],
             "roi": round(v["roi"], 2), "profit": round(v["net_profit"], 2),
             "drawdown": v["max_drawdown_pct"], "wins": v["wins"], "losses": v["losses"]}
            for k, v in comp.items()
        ]
        comparison_section = html.Div([
            html.Div("🔬 COMPARAÇÃO DE ESTRATÉGIAS", className="card-header-custom mt-3 mb-3"),
            dag.AgGrid(rowData=comp_rows, columnDefs=comp_cols,
                       defaultColDef={"resizable": True, "sortable": True},
                       dashGridOptions={"animateRows": True},
                       className="ag-theme-alpine-dark",
                       style={"height": "220px"}),
        ])

        return results_section, comparison_section

    except Exception as e:
        logger.error(f"Sim error: {e}", exc_info=True)
        return html.Div(f"Erro: {e}", className="text-danger"), html.Div()


# 15. JWT save callback
@app.callback(
    Output("jwt-save-status", "children"),
    Input("jwt-save-btn", "n_clicks"),
    State("jwt-input", "value"),
    prevent_initial_call=True,
)
def save_jwt(n, new_jwt):
    if not n or not new_jwt:
        return ""
    new_jwt = new_jwt.strip()
    if len(new_jwt) < 50:
        return "❌ Token muito curto"
    fetcher.update_jwt(new_jwt)
    return f"✅ JWT atualizado às {datetime.now().strftime('%H:%M:%S')}"


# 16. Sound alert (clientside)
clientside_callback(
    """
    function(sig, prevEntry) {
        if (!sig || !sig.entry_type) return sig ? sig.entry_type : '';
        var entry = sig.entry_type;
        if (entry === prevEntry) return prevEntry;
        if (entry !== 'FORTE' && entry !== 'PREMIUM') return entry;

        try {
            var ctx = new (window.AudioContext || window.webkitAudioContext)();
            var freqs = entry === 'PREMIUM'
                ? [[880,0],[660,0.12],[880,0.24],[1100,0.36]]
                : [[660,0],[880,0.15]];
            freqs.forEach(function(f) {
                var osc = ctx.createOscillator();
                var gain = ctx.createGain();
                osc.connect(gain); gain.connect(ctx.destination);
                osc.frequency.value = f[0];
                gain.gain.setValueAtTime(0.25, ctx.currentTime + f[1]);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + f[1] + 0.2);
                osc.start(ctx.currentTime + f[1]);
                osc.stop(ctx.currentTime + f[1] + 0.25);
            });
        } catch(e) {}

        var card = document.getElementById('signal-card-wrapper');
        if (card) {
            var glow = entry === 'PREMIUM'
                ? '0 0 60px rgba(139,92,246,0.9)'
                : '0 0 40px rgba(16,185,129,0.8)';
            card.style.boxShadow = glow;
            setTimeout(function() { card.style.boxShadow = ''; }, 1500);
        }
        return entry;
    }
    """,
    Output("prev-entry-store", "data"),
    Input("signal-store",      "data"),
    State("prev-entry-store",  "data"),
)

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  ⚡  DOUBLE BLAZE AI — SISTEMA AO VIVO  ⚡")
    print("=" * 60)
    print(f"  📊 Banco de dados : {DB_PATH}")
    print(f"  🔑 JWT carregado  : {'✅ SIM' if JWT_TOKEN else '❌ NÃO — configure config.json'}")
    print(f"  🌐 Dashboard      : http://127.0.0.1:8050")
    print(f"  ⚡ WebSocket      : wss://api-gaming.blaze.bet.br")
    print(f"  🔄 REST fallback  : a cada 15s")
    print("=" * 60 + "\n")
    app.run(debug=False, host="127.0.0.1", port=8050)
