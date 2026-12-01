"""Paleta y hoja de estilos de la aplicación.

Todos los pares texto/fondo cumplen al menos contraste 4.5:1 (WCAG AA). Los
resaltados del paso a paso no dependen solo del color: también llevan una
etiqueta o un símbolo (↓ entra, ← sale, borde en el pivote).
"""
import streamlit as st

COLORES = {
    "texto": "#1C1917",
    "texto_suave": "#57534E",
    "borde": "#D6D3D1",
    "fondo_suave": "#F5F5F4",
    "acento": "#C2410C",
    "entra": "#1D4ED8",
    "entra_fondo": "#DBEAFE",
    "sale": "#92400E",
    "sale_fondo": "#FEF3C7",
    "exito": "#15803D",
    "exito_fondo": "#DCFCE7",
}

# Color de cada tipo de variable de la forma estándar (texto, fondo).
COLOR_TIPO = {
    "x": ("#292524", "#F5F5F4"),
    "s": ("#166534", "#DCFCE7"),
    "e": ("#1E40AF", "#DBEAFE"),
    "a": ("#991B1B", "#FEE2E2"),
}

_CSS = """
<style>
.block-container { max-width: 1180px; padding-top: 1.6rem; }
h1, h2, h3, h4 { color: #1C1917; }

/* Encabezado */
.encabezado { display: flex; align-items: center; gap: .9rem; margin-bottom: .4rem; }
.encabezado .logo { background: #C2410C; color: #fff; font-weight: 800; font-size: 1.5rem;
  width: 3rem; height: 3rem; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
.encabezado h1 { font-size: 1.9rem; margin: 0; padding: 0; line-height: 1.1; }
.encabezado p { margin: .1rem 0 0; color: #57534E; font-size: 1rem; }

/* Tarjetas ("pods") */
[class*="st-key-pod"] { background: #FFFFFF; border: 1px solid #D6D3D1 !important;
  border-radius: 12px !important; box-shadow: 0 1px 3px rgba(28, 25, 23, .06); }
.pod-titulo { display: flex; justify-content: space-between; align-items: baseline;
  border-bottom: 1px solid #E7E5E4; padding: 0 0 .5rem; margin-bottom: .4rem; }
.pod-titulo span:first-child { font-weight: 700; color: #1C1917; font-size: 1.02rem; }
.pod-titulo span.sub { color: #57534E; font-size: .85rem; }

/* Fracciones apiladas */
.fr { display: inline-flex; flex-direction: column; vertical-align: middle; text-align: center;
  font-size: .82em; line-height: 1.05; margin: 0 .08em; }
.fr .num { border-bottom: 1px solid currentColor; padding: 0 .15em; }
.fr .den { padding: 0 .15em; }

/* Etiquetas */
.chip { display: inline-block; padding: .08rem .55rem; border-radius: 999px; font-size: .82rem;
  font-weight: 600; margin: .1rem .15rem; border: 1px solid transparent; white-space: nowrap; }
.chip.marcado { border-color: currentColor; box-shadow: 0 0 0 2px currentColor inset; }
.leyenda { color: #57534E; font-size: .85rem; }

/* Tablero simplex */
.tabla-wrap { overflow-x: auto; }
table.tablero { border-collapse: collapse; font-variant-numeric: tabular-nums; margin: .3rem 0 .8rem;
  font-size: .95rem; min-width: 60%; }
table.tablero th, table.tablero td { border: 1px solid #E7E5E4; padding: .4rem .65rem; text-align: center;
  color: #1C1917; }
table.tablero thead th { background: #F5F5F4; font-weight: 700; }
table.tablero th.marca { font-size: .72rem; font-weight: 700; border: none; background: transparent; padding: 0 .2rem; }
table.tablero th.marca.entra { color: #1D4ED8; }
table.tablero td.base { font-weight: 700; background: #FAFAF9; }
table.tablero .col-entra { background: #DBEAFE; }
table.tablero tr.fila-sale td { background: #FEF3C7; }
table.tablero tr.fila-entra td { background: #DBEAFE; }
table.tablero tr.fila-sale td.marca-sale { color: #92400E; font-weight: 700; }
table.tablero tr.fila-z td { background: #FAFAF9; font-weight: 600; border-top: 2px solid #A8A29E; }
table.tablero td.razon-min { color: #92400E; font-weight: 800; }
table.tablero tbody tr td.pivote { background: #C2410C; color: #FFFFFF; font-weight: 800; outline: 3px solid #7C2D12;
  outline-offset: -3px; }

/* Tarjetas de decisión del paso a paso */
.decision { border-left: 5px solid #A8A29E; background: #FAFAF9; border-radius: 8px; padding: .65rem .85rem;
  margin-bottom: .6rem; color: #1C1917; }
.decision h4 { margin: 0 0 .3rem; font-size: .98rem; }
.decision p { margin: .2rem 0; font-size: .92rem; }
.decision.entra { border-color: #1D4ED8; }
.decision.sale { border-color: #B45309; }
.decision.pivote { border-color: #C2410C; }
.decision.optimo { border-color: #15803D; background: #F0FDF4; }
.decision.alerta { border-color: #B91C1C; background: #FEF2F2; }
.paso-num { display: inline-flex; width: 1.5rem; height: 1.5rem; border-radius: 50%; background: #1C1917;
  color: #fff; align-items: center; justify-content: center; font-size: .8rem; margin-right: .4rem; }
.operaciones { font-family: ui-monospace, Consolas, monospace; font-size: .9rem; background: #F5F5F4;
  border-radius: 8px; padding: .5rem .8rem; color: #1C1917; }
.operaciones div { padding: .1rem 0; }

/* Resultado */
.z-optimo { font-size: 2.3rem; font-weight: 800; color: #C2410C; line-height: 1.1; }
.z-optimo small { font-size: 1rem; color: #57534E; font-weight: 600; }
.valores { display: flex; flex-wrap: wrap; gap: .5rem; margin: .6rem 0 .2rem; }
.valor { border: 1px solid #D6D3D1; border-radius: 10px; padding: .35rem .8rem; background: #FAFAF9;
  font-size: 1.05rem; }
.valor b { color: #1C1917; }
.valor .aprox { color: #57534E; font-size: .8rem; margin-left: .3rem; }
.estado-activa { color: #92400E; font-weight: 700; }
.estado-libre { color: #166534; font-weight: 700; }

/* Barra de progreso de iteraciones */
.progreso { display: flex; gap: .3rem; margin: .2rem 0 .8rem; flex-wrap: wrap; }
.progreso span { flex: 1; min-width: 2.2rem; text-align: center; font-size: .75rem; padding: .2rem 0;
  border-radius: 6px; background: #F5F5F4; color: #57534E; font-weight: 600; }
.progreso span.hecho { background: #FED7AA; color: #7C2D12; }
.progreso span.actual { background: #C2410C; color: #FFFFFF; }

/* Pestañas más visibles */
.stTabs [data-baseweb="tab-list"] { gap: .3rem; border-bottom: 2px solid #E7E5E4; }
.stTabs [data-baseweb="tab"] { font-weight: 600; padding: .4rem .9rem; }
</style>
"""


def aplicar_estilos() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
