"""Paletas (claro y oscuro) y hoja de estilos de la aplicación.

Decisiones de diseño:

* Modo claro sin blanco puro: fondo marfil suave (#F3F1EC) y tarjetas apenas
  más claras, para reducir el deslumbramiento sin perder contraste.
* Modo oscuro según Material Design: superficie #121212 (no negro puro) y
  texto blanco roto (#E7E2DA), con colores de acento menos saturados.
* Todos los pares texto/fondo cumplen al menos 4.5:1 (WCAG AA) y los
  resaltados del paso a paso llevan además una etiqueta (↓ entra, ← sale).

Los colores se exponen como variables CSS; cambiar de tema solo cambia sus
valores. El tema elegido se guarda en `st.session_state["tema"]`.
"""
import streamlit as st

CLARO, OSCURO = "claro", "oscuro"

PALETAS = {
    CLARO: {
        "fondo": "#F3F1EC", "lateral": "#ECE9E2", "superficie": "#FBFAF7", "superficie-2": "#EFECE6",
        "borde": "#D6D1C7", "texto": "#1F1D1A", "texto-suave": "#57534E", "acento": "#C2410C",
        "entra": "#1D4ED8", "entra-fondo": "#DBEAFE", "sale": "#92400E", "sale-fondo": "#FDEFC3",
        "pivote-fondo": "#C2410C", "pivote-texto": "#FFFFFF", "pivote-borde": "#7C2D12",
        "exito": "#15803D", "exito-fondo": "#E3F6E8", "alerta": "#B91C1C", "alerta-fondo": "#FBE9E9",
        "progreso-hecho": "#FED7AA", "progreso-hecho-texto": "#7C2D12", "fila-z": "#F1EEE8",
        "sombra": "rgba(31, 29, 26, .07)",
    },
    OSCURO: {
        "fondo": "#121212", "lateral": "#181818", "superficie": "#1E1E1E", "superficie-2": "#2A2A2A",
        "borde": "#3A3734", "texto": "#E7E2DA", "texto-suave": "#A8A29E", "acento": "#FB923C",
        "entra": "#93C5FD", "entra-fondo": "#1E3A5F", "sale": "#FCD34D", "sale-fondo": "#45360F",
        "pivote-fondo": "#FB923C", "pivote-texto": "#1C1917", "pivote-borde": "#FED7AA",
        "exito": "#86EFAC", "exito-fondo": "#14321F", "alerta": "#FCA5A5", "alerta-fondo": "#3B1A1A",
        "progreso-hecho": "#5A3415", "progreso-hecho-texto": "#FED7AA", "fila-z": "#242424",
        "sombra": "rgba(0, 0, 0, .35)",
    },
}

# Color de cada tipo de variable de la forma estándar: (texto, fondo).
COLORES_TIPO = {
    CLARO: {"x": ("#292524", "#ECE9E3"), "s": ("#166534", "#D7F5E0"),
            "e": ("#1E40AF", "#DCE7FB"), "a": ("#991B1B", "#FBE0E0")},
    OSCURO: {"x": ("#E7E5E4", "#33302D"), "s": ("#86EFAC", "#163A24"),
             "e": ("#93C5FD", "#1E3358"), "a": ("#FCA5A5", "#4A1E1E")},
}


def tema_actual() -> str:
    return st.session_state.get("tema", CLARO)


def paleta() -> dict[str, str]:
    return PALETAS[tema_actual()]


def color_tipo(tipo: str) -> str:
    """Color de texto del tipo de variable en el tema actual (para LaTeX)."""
    return COLORES_TIPO[tema_actual()][tipo][0]


def _variables_css(tema: str) -> str:
    colores = {**PALETAS[tema]}
    for tipo, (texto, fondo) in COLORES_TIPO[tema].items():
        colores[f"tipo-{tipo}"], colores[f"tipo-{tipo}-fondo"] = texto, fondo
    return ":root {" + " ".join(f"--{nombre}: {valor};" for nombre, valor in colores.items()) + "}"


_CSS_BASE = """
/* Página */
.stApp, [data-testid="stAppViewContainer"] { background: var(--fondo); color: var(--texto); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: var(--lateral); border-right: 1px solid var(--borde); }
.block-container { max-width: 1180px; padding-top: 1.6rem; }
h1, h2, h3, h4, h5, [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"], .katex { color: var(--texto); }
[data-testid="stCaptionContainer"] { color: var(--texto-suave); }

/* Encabezado */
.encabezado { display: flex; align-items: center; gap: .9rem; }
.encabezado .logo { background: var(--acento); color: var(--pivote-texto); font-weight: 800; font-size: 1.5rem;
  width: 3rem; height: 3rem; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
.encabezado h1 { font-size: 1.9rem; margin: 0; padding: 0; line-height: 1.1; }
.encabezado p { margin: .1rem 0 0; color: var(--texto-suave); font-size: 1rem; }

/* Selector de tema */
[class*="st-key-tema"] [data-testid="stButtonGroup"] { justify-content: flex-end; }
[class*="st-key-tema"] button { border-radius: 999px !important; font-weight: 600;
  background: var(--superficie) !important; color: var(--texto) !important; border: 1px solid var(--borde) !important;
  transition: background .2s, color .2s; }
[class*="st-key-tema"] button:hover { border-color: var(--acento) !important; }
[class*="st-key-tema"] button[aria-checked="true"] { background: var(--acento) !important;
  color: var(--pivote-texto) !important; border-color: var(--acento) !important; }

/* Tarjetas ("pods") */
[class*="st-key-pod"] { background: var(--superficie); border: 1px solid var(--borde) !important;
  border-radius: 12px !important; box-shadow: 0 1px 3px var(--sombra); }
.pod-titulo { display: flex; justify-content: space-between; align-items: baseline;
  border-bottom: 1px solid var(--borde); padding: 0 0 .5rem; margin-bottom: .4rem; }
.pod-titulo span:first-child { font-weight: 700; color: var(--texto); font-size: 1.02rem; }
.pod-titulo span.sub { color: var(--texto-suave); font-size: .85rem; }

/* Fracciones apiladas */
.fr { display: inline-flex; flex-direction: column; vertical-align: middle; text-align: center;
  font-size: .82em; line-height: 1.05; margin: 0 .08em; }
.fr .num { border-bottom: 1px solid currentColor; padding: 0 .15em; }
.fr .den { padding: 0 .15em; }

/* Etiquetas de variables */
.chip { display: inline-block; padding: .08rem .55rem; border-radius: 999px; font-size: .82rem;
  font-weight: 600; margin: .1rem .15rem; border: 1px solid transparent; white-space: nowrap; }
.chip.marcado { border-color: currentColor; box-shadow: 0 0 0 2px currentColor inset; }
.chip.tipo-x { color: var(--tipo-x); background: var(--tipo-x-fondo); }
.chip.tipo-s { color: var(--tipo-s); background: var(--tipo-s-fondo); }
.chip.tipo-e { color: var(--tipo-e); background: var(--tipo-e-fondo); }
.chip.tipo-a { color: var(--tipo-a); background: var(--tipo-a-fondo); }
.chip[title] { cursor: help; }
.leyenda { color: var(--texto-suave); font-size: .85rem; }

/* Leyenda visual del paso a paso: muestra el color real de cada resaltado */
.leyenda-visual { display: flex; flex-wrap: wrap; gap: .45rem 1.2rem; align-items: center; font-size: .86rem;
  color: var(--texto); background: var(--superficie-2); border: 1px solid var(--borde); border-radius: 10px;
  padding: .55rem .85rem; margin: .2rem 0 .8rem; }
.leyenda-visual .item { display: inline-flex; align-items: center; gap: .4rem; }
.leyenda-visual .titulo { font-weight: 700; margin-right: .2rem; }
.muestra { display: inline-block; width: 1.7rem; height: 1.05rem; border-radius: 4px; border: 1px solid var(--borde); }
.muestra.entra { background: var(--entra-fondo); border: 2px solid var(--entra); }
.muestra.sale { background: var(--sale-fondo); border: 2px solid var(--sale); }
.muestra.pivote { background: var(--pivote-fondo); border: 2px solid var(--pivote-borde); }
.muestra.fila-z { background: var(--fila-z); border-top: 3px solid var(--texto-suave); }

/* Tablero simplex y tablas */
.tabla-wrap { overflow-x: auto; }
table.tablero { border-collapse: collapse; font-variant-numeric: tabular-nums; margin: .3rem 0 .8rem;
  font-size: .95rem; min-width: 60%; }
table.tablero th, table.tablero td { border: 1px solid var(--borde); padding: .4rem .65rem; text-align: center;
  color: var(--texto); }
table.tablero thead th { background: var(--superficie-2); font-weight: 700; }
table.tablero th.marca { font-size: .72rem; font-weight: 700; border: none; background: transparent; padding: 0 .2rem; }
table.tablero th.marca.entra { color: var(--entra); }
table.tablero td.base { font-weight: 700; background: var(--fila-z); }
table.tablero .col-entra { background: var(--entra-fondo); }
table.tablero tr.fila-sale td { background: var(--sale-fondo); }
table.tablero tr.fila-entra td { background: var(--entra-fondo); }
table.tablero tr.fila-sale td.marca-sale { color: var(--sale); font-weight: 700; }
table.tablero tr.fila-z td { background: var(--fila-z); font-weight: 600; border-top: 2px solid var(--texto-suave); }
table.tablero td.razon-min { color: var(--sale); font-weight: 800; }
table.tablero tbody tr td.pivote { background: var(--pivote-fondo); color: var(--pivote-texto); font-weight: 800;
  outline: 3px solid var(--pivote-borde); outline-offset: -3px; }

/* Enunciado de los ejemplos con historia */
.historia { background: var(--superficie-2); border-left: 5px solid var(--acento); border-radius: 8px;
  padding: .8rem 1rem; font-size: 1rem; line-height: 1.6; color: var(--texto); margin-bottom: .7rem; }

/* Revisión del reto de planteamiento */
ul.revision { list-style: none; padding-left: .2rem; margin: .4rem 0; }
ul.revision li { padding: .3rem .6rem; border-radius: 6px; margin-bottom: .3rem; color: var(--texto); }
ul.revision li.rev-ok { background: var(--exito-fondo); }
ul.revision li.rev-mal { background: var(--alerta-fondo); }
ul.revision li.rev-nota { background: var(--entra-fondo); }

/* Tarjetas de decisión del paso a paso */
.decision { border-left: 5px solid var(--texto-suave); background: var(--superficie-2); border-radius: 8px;
  padding: .65rem .85rem; margin-bottom: .6rem; color: var(--texto); }
.decision h4 { margin: 0 0 .3rem; font-size: .98rem; color: var(--texto); }
.decision p { margin: .2rem 0; font-size: .92rem; }
.decision.entra { border-color: var(--entra); }
.decision.sale { border-color: var(--sale); }
.decision.pivote { border-color: var(--acento); }
.decision.optimo { border-color: var(--exito); background: var(--exito-fondo); }
.decision.alerta { border-color: var(--alerta); background: var(--alerta-fondo); }
.paso-num { display: inline-flex; width: 1.5rem; height: 1.5rem; border-radius: 50%; background: var(--texto);
  color: var(--fondo); align-items: center; justify-content: center; font-size: .8rem; margin-right: .4rem; }
.operaciones { font-family: ui-monospace, Consolas, monospace; font-size: .9rem; background: var(--fila-z);
  border-radius: 8px; padding: .5rem .8rem; color: var(--texto); }
.operaciones div { padding: .1rem 0; }

/* Resultado */
.z-optimo { font-size: 2.3rem; font-weight: 800; color: var(--acento); line-height: 1.1; }
.z-optimo small { font-size: 1rem; color: var(--texto-suave); font-weight: 600; }
.valores { display: flex; flex-wrap: wrap; gap: .5rem; margin: .6rem 0 .2rem; }
.valor { border: 1px solid var(--borde); border-radius: 10px; padding: .35rem .8rem; background: var(--superficie-2);
  font-size: 1.05rem; color: var(--texto); }
.valor .aprox { color: var(--texto-suave); font-size: .8rem; margin-left: .3rem; }
.estado-activa { color: var(--sale); font-weight: 700; }
.estado-libre { color: var(--exito); font-weight: 700; }

/* Barra de progreso de iteraciones */
.progreso { display: flex; gap: .3rem; margin: .2rem 0 .8rem; flex-wrap: wrap; }
.progreso span { flex: 1; min-width: 2.2rem; text-align: center; font-size: .75rem; padding: .2rem 0;
  border-radius: 6px; background: var(--superficie-2); color: var(--texto-suave); font-weight: 600; }
.progreso span.hecho { background: var(--progreso-hecho); color: var(--progreso-hecho-texto); }
.progreso span.actual { background: var(--acento); color: var(--pivote-texto); }

/* Pestañas */
.stTabs [data-baseweb="tab-list"] { gap: .3rem; border-bottom: 2px solid var(--borde); }
.stTabs [data-baseweb="tab"] { font-weight: 600; padding: .4rem .9rem; color: var(--texto-suave); }
.stTabs [data-baseweb="tab"][aria-selected="true"] { color: var(--acento); }
"""

# Streamlit dibuja sus widgets con el tema del config.toml (claro). En modo
# oscuro se repintan aquí con las variables del tema.
_CSS_OSCURO = """
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div,
.stApp textarea, .stApp input { background: var(--superficie-2) !important; color: var(--texto) !important;
  border-color: var(--borde) !important; }
[data-testid="stNumberInputContainer"], [data-testid="stNumberInputContainer"] button,
[data-testid="stFileUploaderDropzone"], [data-testid="stBaseButton-secondary"] {
  background: var(--superficie-2) !important; color: var(--texto) !important; border-color: var(--borde) !important; }
[data-testid="stExpander"] details, [data-testid="stExpander"] summary { background: var(--superficie);
  border-color: var(--borde) !important; color: var(--texto); }
[data-testid="stFileUploaderDropzone"] *, [data-testid="stToolbar"] *, [data-testid="stSidebarCollapseButton"] *,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] * { color: var(--texto) !important; }
[data-testid="stCheckbox"] input:not(:checked) + div { background: var(--borde) !important; }
[data-testid="stAlertContainer"] { background: var(--superficie-2) !important; border: 1px solid var(--borde); }
[data-testid="stAlertContainer"] * { color: var(--texto) !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] li { background: var(--superficie-2); color: var(--texto); }
/* La tabla editable se dibuja en un canvas que no admite CSS; se invierte su
   color y se corrige el tono para que quede oscura y legible. */
[data-testid="stDataFrame"] { filter: invert(0.9) hue-rotate(180deg); }
"""


def aplicar_estilos() -> None:
    """Inyecta las variables del tema actual y la hoja de estilos."""
    tema = tema_actual()
    extra = _CSS_OSCURO if tema == OSCURO else ""
    st.markdown(f"<style>{_variables_css(tema)}{_CSS_BASE}{extra}</style>", unsafe_allow_html=True)


def estilo_grafico(figura) -> None:
    """Ajusta textos, rejilla y control deslizante de una figura Plotly al tema."""
    colores = paleta()
    figura.update_layout(font_color=colores["texto"], title_font_color=colores["texto"],
                         legend_bordercolor=colores["borde"])
    figura.update_xaxes(gridcolor=colores["borde"], zerolinecolor=colores["texto-suave"])
    figura.update_yaxes(gridcolor=colores["borde"], zerolinecolor=colores["texto-suave"])
    for deslizador in figura.layout.sliders:
        deslizador.font = {"color": colores["texto"]}
        deslizador.bgcolor = colores["superficie-2"]
        deslizador.bordercolor = colores["borde"]
        deslizador.activebgcolor = colores["acento"]
        deslizador.currentvalue.font.color = colores["texto"]
