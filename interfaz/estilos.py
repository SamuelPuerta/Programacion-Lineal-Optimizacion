"""Sistema de diseño: variables de color de los temas claro y oscuro y hoja de estilos.

Decisiones de diseño:

* Variables semánticas (`--bg-main`, `--bg-card`, `--text-primary`,
  `--border-subtle`, `--hl-*`...): el CSS nunca usa colores sueltos, solo
  variables, y cambiar de tema solo cambia sus valores.
* Claro: fondo papel cálido (#FAF9F6), tarjetas blancas y texto tinta
  (#0F172A). Oscuro: fondo pizarra (#0B1120), tarjetas elevadas (#1E293B) y
  texto hueso (#F1F5F9).
* Resaltados del tablero (columna que entra, fila que sale, pivote): en
  oscuro son fondos translúcidos con borde brillante, nunca amarillo
  sólido, para que el texto blanco siga legible. Todo texto de celda cumple
  WCAG AAA (≥ 7:1) sobre su resaltado, medido ya mezclado con la tarjeta.
* Los resaltados no dependen solo del color: llevan etiqueta (↓ entra,
  ← sale) y borde.
* Los números y términos con M del tablero usan una fuente monoespaciada con
  cifras tabulares, para que las columnas queden alineadas.

El tema elegido se guarda en `st.session_state["tema"]`.
"""
import streamlit as st

CLARO, OSCURO = "claro", "oscuro"

PALETAS = {
    CLARO: {
        # Superficies y texto
        "bg-main": "#FAF9F6", "bg-sidebar": "#F3F1EC", "bg-card": "#FFFFFF", "bg-subtle": "#F4F3EF",
        "bg-zrow": "#F5F3EE", "border-subtle": "#E5E2DB",
        "text-primary": "#0F172A", "text-secondary": "#475569",
        "accent": "#C2410C", "accent-contrast": "#FFFFFF",
        # Resaltados del tablero
        "hl-enter-bg": "#DBEAFE", "hl-enter-border": "#2563EB", "hl-enter-text": "#1E40AF",
        "hl-leave-bg": "#FEF3C7", "hl-leave-border": "#D97706", "hl-leave-text": "#78350F",
        "hl-pivot-bg": "#9A3412", "hl-pivot-border": "#431407", "hl-pivot-text": "#FFFFFF",
        # Estados
        "success": "#166534", "success-bg": "#DCFCE7", "danger": "#991B1B", "danger-bg": "#FEE2E2",
        "progress-done-bg": "#FED7AA", "progress-done-text": "#7C2D12",
        "shadow": "rgba(15, 23, 42, .06)",
    },
    OSCURO: {
        "bg-main": "#0B1120", "bg-sidebar": "#0F172A", "bg-card": "#1E293B", "bg-subtle": "#273449",
        "bg-zrow": "#172033", "border-subtle": "#334155",
        "text-primary": "#F1F5F9", "text-secondary": "#94A3B8",
        "accent": "#FB923C", "accent-contrast": "#0B1120",
        "hl-enter-bg": "rgba(59, 130, 246, .20)", "hl-enter-border": "#60A5FA", "hl-enter-text": "#93C5FD",
        "hl-leave-bg": "rgba(245, 158, 11, .16)", "hl-leave-border": "#FBBF24", "hl-leave-text": "#FCD34D",
        "hl-pivot-bg": "#FB923C", "hl-pivot-border": "#FED7AA", "hl-pivot-text": "#0B1120",
        "success": "#86EFAC", "success-bg": "rgba(34, 197, 94, .14)",
        "danger": "#FCA5A5", "danger-bg": "rgba(239, 68, 68, .14)",
        "progress-done-bg": "rgba(251, 146, 60, .22)", "progress-done-text": "#FED7AA",
        "shadow": "rgba(0, 0, 0, .40)",
    },
}

# Color de cada tipo de variable de la forma estándar: (texto, fondo).
COLORES_TIPO = {
    CLARO: {"x": ("#1E293B", "#EEF2F6"), "s": ("#14532D", "#DCFCE7"),
            "e": ("#1E3A8A", "#DBEAFE"), "a": ("#7F1D1D", "#FEE2E2")},
    OSCURO: {"x": ("#E2E8F0", "#334155"), "s": ("#86EFAC", "rgba(34, 197, 94, .16)"),
             "e": ("#93C5FD", "rgba(59, 130, 246, .20)"), "a": ("#FCA5A5", "rgba(239, 68, 68, .18)")},
}

# Fira Code se descarga de Google Fonts; sin conexión se usa la monoespaciada del sistema.
FUENTE_MONO = '"Fira Code", "JetBrains Mono", "Cascadia Mono", ui-monospace, Consolas, monospace'


def tema_actual() -> str:
    return st.session_state.get("tema", CLARO)


def paleta() -> dict[str, str]:
    return PALETAS[tema_actual()]


def color_tipo(tipo: str) -> str:
    """Color de texto del tipo de variable en el tema actual (para LaTeX)."""
    return COLORES_TIPO[tema_actual()][tipo][0]


def _variables_css(tema: str) -> str:
    variables = {**PALETAS[tema], "font-mono": FUENTE_MONO}
    for tipo, (texto, fondo) in COLORES_TIPO[tema].items():
        variables[f"var-{tipo}"], variables[f"var-{tipo}-bg"] = texto, fondo
    return ":root {" + " ".join(f"--{nombre}: {valor};" for nombre, valor in variables.items()) + "}"


_FUENTES = "@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500;600;700&display=swap');"

_CSS_BASE = """
/* Página */
.stApp, [data-testid="stAppViewContainer"] { background: var(--bg-main); color: var(--text-primary); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: var(--bg-sidebar); border-right: 1px solid var(--border-subtle); }
.block-container { max-width: 1180px; padding-top: 1.6rem; }
h1, h2, h3, h4, h5, [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"], .katex { color: var(--text-primary); }
[data-testid="stCaptionContainer"] { color: var(--text-secondary); }

/* Encabezado */
.encabezado { display: flex; align-items: center; gap: .9rem; }
.encabezado .logo { background: var(--accent); color: var(--accent-contrast); font-weight: 800; font-size: 1.5rem;
  width: 3rem; height: 3rem; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
.encabezado h1 { font-size: 1.9rem; margin: 0; padding: 0; line-height: 1.1; }
.encabezado p { margin: .1rem 0 0; color: var(--text-secondary); font-size: 1rem; }

/* Selector de tema */
[class*="st-key-tema"] [data-testid="stButtonGroup"] { justify-content: flex-end; }
[class*="st-key-tema"] button { border-radius: 999px !important; font-weight: 600; cursor: pointer;
  background: var(--bg-card) !important; color: var(--text-primary) !important;
  border: 1px solid var(--border-subtle) !important; transition: background .2s, color .2s, border-color .2s; }
[class*="st-key-tema"] button:hover { border-color: var(--accent) !important; }
[class*="st-key-tema"] button[aria-checked="true"] { background: var(--accent) !important;
  color: var(--accent-contrast) !important; border-color: var(--accent) !important; }

/* Tarjetas ("pods") */
[class*="st-key-pod"] { background: var(--bg-card); border: 1px solid var(--border-subtle) !important;
  border-radius: 12px !important; box-shadow: 0 1px 3px var(--shadow); }
.pod-titulo { display: flex; justify-content: space-between; align-items: baseline;
  border-bottom: 1px solid var(--border-subtle); padding: 0 0 .5rem; margin-bottom: .4rem; }
.pod-titulo span:first-child { font-weight: 700; color: var(--text-primary); font-size: 1.02rem; }
.pod-titulo span.sub { color: var(--text-secondary); font-size: .85rem; }

/* Números: monoespaciados y con cifras tabulares (columnas alineadas) */
.cifra { font-family: var(--font-mono); font-variant-numeric: tabular-nums lining-nums; }

/* Fracciones apiladas */
.fr { display: inline-flex; flex-direction: column; vertical-align: middle; text-align: center;
  font-size: .82em; line-height: 1.05; margin: 0 .08em; }
.fr .num { border-bottom: 1px solid currentColor; padding: 0 .15em; }
.fr .den { padding: 0 .15em; }

/* Etiquetas de variables */
.chip { display: inline-block; padding: .08rem .55rem; border-radius: 999px; font-size: .82rem;
  font-weight: 600; margin: .1rem .15rem; border: 1px solid transparent; white-space: nowrap; }
.chip.marcado { border-color: currentColor; box-shadow: 0 0 0 2px currentColor inset; }
.chip.tipo-x { color: var(--var-x); background: var(--var-x-bg); }
.chip.tipo-s { color: var(--var-s); background: var(--var-s-bg); }
.chip.tipo-e { color: var(--var-e); background: var(--var-e-bg); }
.chip.tipo-a { color: var(--var-a); background: var(--var-a-bg); }
.chip[title] { cursor: help; }
.leyenda { color: var(--text-secondary); font-size: .85rem; }

/* Leyenda visual del paso a paso: muestra el color real de cada resaltado */
.leyenda-visual { display: flex; flex-wrap: wrap; gap: .45rem 1.2rem; align-items: center; font-size: .86rem;
  color: var(--text-primary); background: var(--bg-subtle); border: 1px solid var(--border-subtle);
  border-radius: 10px; padding: .55rem .85rem; margin: .2rem 0 .8rem; }
.leyenda-visual .item { display: inline-flex; align-items: center; gap: .4rem; }
.leyenda-visual .titulo { font-weight: 700; margin-right: .2rem; }
.muestra { display: inline-block; width: 1.7rem; height: 1.05rem; border-radius: 4px;
  border: 1px solid var(--border-subtle); }
.muestra.entra { background: var(--hl-enter-bg); border: 2px solid var(--hl-enter-border); }
.muestra.sale { background: var(--hl-leave-bg); border: 2px solid var(--hl-leave-border); }
.muestra.pivote { background: var(--hl-pivot-bg); border: 2px solid var(--hl-pivot-border); }
.muestra.fila-z { background: var(--bg-zrow); border-top: 3px solid var(--text-secondary); }

/* Tablas */
.tabla-wrap { overflow-x: auto; }
table.tablero { border-collapse: collapse; font-variant-numeric: tabular-nums; margin: .3rem 0 .8rem;
  font-size: .95rem; min-width: 60%; }
table.tablero th, table.tablero td { border: 1px solid var(--border-subtle); padding: .4rem .65rem;
  text-align: center; color: var(--text-primary); }
table.tablero thead th { background: var(--bg-subtle); font-weight: 700; }
table.tablero tr.fila-sale td { background: var(--hl-leave-bg); box-shadow: inset 0 2px 0 var(--hl-leave-border),
  inset 0 -2px 0 var(--hl-leave-border); }
table.tablero tr.fila-entra td { background: var(--hl-enter-bg); box-shadow: inset 0 2px 0 var(--hl-enter-border),
  inset 0 -2px 0 var(--hl-enter-border); }

/* Tablero simplex y sus tablas de apoyo: cifras y términos con M en monoespaciada tabular.
   La primera columna (variable básica) conserva la fuente normal. */
table.tablero-simplex td:not(:first-child) { font-family: var(--font-mono);
  font-variant-numeric: tabular-nums lining-nums; font-size: .9rem; }
table.tablero th.marca { font-size: .72rem; font-weight: 700; border: none; background: transparent; padding: 0 .2rem; }
table.tablero th.marca.entra { color: var(--hl-enter-text); }
table.tablero td.base { font-weight: 700; background: var(--bg-zrow); }
table.tablero .col-entra { background: var(--hl-enter-bg); box-shadow: inset 2px 0 0 var(--hl-enter-border),
  inset -2px 0 0 var(--hl-enter-border); }
table.tablero tr.fila-sale td.marca-sale { color: var(--hl-leave-text); font-weight: 700; }
table.tablero tr.fila-z td { background: var(--bg-zrow); font-weight: 600; border-top: 2px solid var(--text-secondary); }
table.tablero td.razon-min { color: var(--hl-leave-text); font-weight: 800; }
table.tablero tbody tr td.pivote { background: var(--hl-pivot-bg); color: var(--hl-pivot-text); font-weight: 800;
  box-shadow: none; outline: 3px solid var(--hl-pivot-border); outline-offset: -3px; }

/* Enunciado de los ejemplos con historia */
.historia { background: var(--bg-subtle); border-left: 5px solid var(--accent); border-radius: 8px;
  padding: .8rem 1rem; font-size: 1rem; line-height: 1.6; color: var(--text-primary); margin-bottom: .7rem; }

/* Revisión del reto de planteamiento */
ul.revision { list-style: none; padding-left: .2rem; margin: .4rem 0; }
ul.revision li { padding: .3rem .6rem; border-radius: 6px; margin-bottom: .3rem; color: var(--text-primary); }
ul.revision li.rev-ok { background: var(--success-bg); }
ul.revision li.rev-mal { background: var(--danger-bg); }
ul.revision li.rev-nota { background: var(--hl-enter-bg); }

/* Tarjetas de decisión del paso a paso */
.decision { border-left: 5px solid var(--text-secondary); background: var(--bg-subtle); border-radius: 8px;
  padding: .65rem .85rem; margin-bottom: .6rem; color: var(--text-primary); }
.decision h4 { margin: 0 0 .3rem; font-size: .98rem; color: var(--text-primary); }
.decision p { margin: .2rem 0; font-size: .92rem; }
.decision.entra { border-color: var(--hl-enter-border); }
.decision.sale { border-color: var(--hl-leave-border); }
.decision.pivote { border-color: var(--accent); }
.decision.optimo { border-color: var(--success); background: var(--success-bg); }
.decision.alerta { border-color: var(--danger); background: var(--danger-bg); }
.paso-num { display: inline-flex; width: 1.5rem; height: 1.5rem; border-radius: 50%; background: var(--text-primary);
  color: var(--bg-main); align-items: center; justify-content: center; font-size: .8rem; margin-right: .4rem; }
.operaciones { font-family: var(--font-mono); font-variant-numeric: tabular-nums; font-size: .88rem;
  background: var(--bg-zrow); border-radius: 8px; padding: .5rem .8rem; color: var(--text-primary); }
.operaciones div { padding: .1rem 0; }

/* Resultado */
.z-optimo { font-size: 2.3rem; font-weight: 800; color: var(--accent); line-height: 1.1; }
.z-optimo small { font-size: 1rem; color: var(--text-secondary); font-weight: 600; }
.valores { display: flex; flex-wrap: wrap; gap: .5rem; margin: .6rem 0 .2rem; }
.valor { border: 1px solid var(--border-subtle); border-radius: 10px; padding: .35rem .8rem;
  background: var(--bg-subtle); font-size: 1.05rem; color: var(--text-primary); }
.valor .aprox { color: var(--text-secondary); font-size: .8rem; margin-left: .3rem; }
.estado-activa { color: var(--hl-leave-text); font-weight: 700; }
.estado-libre { color: var(--success); font-weight: 700; }

/* Barra de progreso de iteraciones */
.progreso { display: flex; gap: .3rem; margin: .2rem 0 .8rem; flex-wrap: wrap; }
.progreso span { flex: 1; min-width: 2.2rem; text-align: center; font-size: .75rem; padding: .2rem 0;
  border-radius: 6px; background: var(--bg-subtle); color: var(--text-secondary); font-weight: 600; }
.progreso span.hecho { background: var(--progress-done-bg); color: var(--progress-done-text); }
.progreso span.actual { background: var(--accent); color: var(--accent-contrast); }

/* Pestañas */
.stTabs [data-baseweb="tab-list"] { gap: .3rem; border-bottom: 2px solid var(--border-subtle); }
.stTabs [data-baseweb="tab"] { font-weight: 600; padding: .4rem .9rem; color: var(--text-secondary); }
.stTabs [data-baseweb="tab"][aria-selected="true"] { color: var(--accent); }
"""

# Streamlit dibuja sus widgets con el tema del config.toml (claro). En modo
# oscuro se repintan aquí con las variables del tema.
_CSS_OSCURO = """
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div,
.stApp textarea, .stApp input { background: var(--bg-subtle) !important; color: var(--text-primary) !important;
  border-color: var(--border-subtle) !important; }
[data-testid="stNumberInputContainer"], [data-testid="stNumberInputContainer"] button,
[data-testid="stFileUploaderDropzone"], [data-testid="stBaseButton-secondary"] {
  background: var(--bg-subtle) !important; color: var(--text-primary) !important;
  border-color: var(--border-subtle) !important; }
[data-testid="stExpander"] details, [data-testid="stExpander"] summary { background: var(--bg-card);
  border-color: var(--border-subtle) !important; color: var(--text-primary); }
[data-testid="stFileUploaderDropzone"] *, [data-testid="stToolbar"] *, [data-testid="stSidebarCollapseButton"] *,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] * { color: var(--text-primary) !important; }
[data-testid="stCheckbox"] input:not(:checked) + div { background: var(--border-subtle) !important; }
[data-testid="stAlertContainer"] { background: var(--bg-subtle) !important; border: 1px solid var(--border-subtle); }
[data-testid="stAlertContainer"] * { color: var(--text-primary) !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] li { background: var(--bg-subtle); color: var(--text-primary); }
/* La tabla editable se dibuja en un canvas que no admite CSS; se invierte su
   color y se corrige el tono para que quede oscura y legible. */
[data-testid="stDataFrame"] { filter: invert(0.9) hue-rotate(180deg); }
"""


def aplicar_estilos() -> None:
    """Inyecta la fuente, las variables del tema actual y la hoja de estilos."""
    tema = tema_actual()
    extra = _CSS_OSCURO if tema == OSCURO else ""
    st.markdown(f"<style>{_FUENTES}{_variables_css(tema)}{_CSS_BASE}{extra}</style>", unsafe_allow_html=True)


def estilo_grafico(figura) -> None:
    """Ajusta textos, rejilla y control deslizante de una figura Plotly al tema."""
    colores = paleta()
    figura.update_layout(font_color=colores["text-primary"], title_font_color=colores["text-primary"],
                         legend_bordercolor=colores["border-subtle"])
    figura.update_xaxes(gridcolor=colores["border-subtle"], zerolinecolor=colores["text-secondary"])
    figura.update_yaxes(gridcolor=colores["border-subtle"], zerolinecolor=colores["text-secondary"])
    for deslizador in figura.layout.sliders:
        deslizador.font = {"color": colores["text-primary"]}
        deslizador.bgcolor = colores["bg-subtle"]
        deslizador.bordercolor = colores["border-subtle"]
        deslizador.activebgcolor = colores["accent"]
        deslizador.currentvalue.font.color = colores["text-primary"]
