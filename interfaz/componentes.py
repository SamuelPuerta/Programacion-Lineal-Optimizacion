"""Componentes visuales reutilizables: tarjetas, tablero resaltado y tarjetas de decisión."""
from __future__ import annotations

import re
from html import escape
from typing import Any, Optional, Sequence

import streamlit as st

from interfaz.notacion import chip_variable, html_fraccion, html_valor, nombre_unicode


def html(contenido: str) -> None:
    st.markdown(contenido, unsafe_allow_html=True)


def pod(clave: str):
    """Contenedor con estilo de tarjeta (el CSS lo reconoce por el prefijo de la key)."""
    return st.container(border=True, key=f"pod_{clave}")


def titulo_pod(titulo: str, subtitulo: str = "") -> None:
    sub = f'<span class="sub">{escape(subtitulo)}</span>' if subtitulo else ""
    html(f'<div class="pod-titulo"><span>{escape(titulo)}</span>{sub}</div>')


def tarjeta_html(clase: str, titulo: str, cuerpo_html: str, numero: int | None = None) -> str:
    """HTML de una tarjeta de decisión; la clase da el color del borde.

    Clases: entra (azul), razon (ámbar), pivote (naranja), filas (índigo,
    operaciones de fila), optimo (verde) y alerta (rojo).
    """
    marca = f'<span class="paso-num">{numero}</span>' if numero else ""
    return f'<div class="decision {clase}"><h4>{marca}{titulo}</h4>{cuerpo_html}</div>'


def tarjeta(clase: str, titulo: str, cuerpo_html: str, numero: int | None = None) -> None:
    html(tarjeta_html(clase, titulo, cuerpo_html, numero))


def cuadricula_tarjetas(tarjetas: Sequence[str]) -> None:
    """Tarjetas en una cuadrícula de 2 columnas que pasa a 1 en pantallas angostas."""
    html(f'<div class="tarjetas-grid">{"".join(tarjetas)}</div>')


def muestra_color(clase: str) -> str:
    """Pequeño rectángulo con el mismo color de un resaltado del tablero (entra, sale, pivote, fila-z)."""
    return f'<span class="muestra {clase}"></span>'


def leyenda_visual(elementos: Sequence[tuple[str, str]]) -> str:
    """Leyenda de una línea: cada elemento es (muestra en HTML, explicación)."""
    items = "".join(f'<span class="item">{muestra}<span>{texto}</span></span>' for muestra, texto in elementos)
    return f'<div class="leyenda-visual">{items}</div>'


def barra_progreso(total: int, actual: int, etiquetas: Sequence[str]) -> None:
    """Fila de casillas: iteraciones ya hechas, la actual y las que faltan."""
    casillas = []
    for k in range(total):
        clase = "actual" if k == actual else ("hecho" if k < actual else "")
        casillas.append(f'<span class="{clase}">{escape(etiquetas[k])}</span>')
    html(f'<div class="progreso">{"".join(casillas)}</div>')


Marca = tuple[int, bool]  # (columna o fila elegida por el estudiante, ¿acertó?)


def _clases(*clases: str) -> str:
    return " ".join(c for c in clases if c)


def tablero_html(res: dict[str, Any], paso: dict[str, Any], columna_elegida: Optional[Marca] = None,
                 fila_elegida: Optional[Marca] = None, columnas_binv: Sequence[int] = ()) -> str:
    """Tablero de la Gran M con la columna que entra, la fila que sale y el pivote resaltados.

    Además del color, la columna lleva "↓ entra" y la fila "← sale", para que
    la información no dependa solo de distinguir colores.

    Args:
        columna_elegida: En el modo Pon a prueba, la columna que eligió el
            estudiante para entrar y si acertó: se marca con borde verde y ✓,
            o con fondo rojo suave y ✗.
        fila_elegida: Igual, para la fila que eligió para salir.
        columnas_binv: Columnas de la base inicial, que en el tablero contienen
            B⁻¹; se marcan con borde punteado al comparar con el simplex revisado.
    """
    nombres, tipos = res["names"], res["kinds"]
    entra, sale = paso["enter"], paso["leave"]
    hay_pivote = entra is not None and sale is not None
    razones = paso["ratios"] or [None] * len(paso["T"])
    validas = [r for r in razones if r is not None]
    razon_min = min(validas) if validas and hay_pivote else None
    marca_col = {columna_elegida[0]: columna_elegida[1]} if columna_elegida else {}
    marca_fila = {fila_elegida[0]: fila_elegida[1]} if fila_elegida else {}
    binv = set(columnas_binv)

    def clase_binv(j: int) -> str:
        return "col-binv" if j in binv else ""

    def clase_columna(j: int) -> str:
        if j not in marca_col:
            return ""
        return "prueba-ok" if marca_col[j] else "prueba-mal"

    def texto_marca(j: int) -> str:
        texto = "↓ entra" if j == entra else ""
        if j in marca_col:
            texto += " ✓" if marca_col[j] else "✗ su elección"
        return texto.strip()

    marcas = "".join(f'<th class="{_clases("marca entra", clase_columna(j) and clase_columna(j) + "-txt")}">'
                     f'{texto_marca(j)}</th>' for j in range(len(nombres)))
    encabezado_marcas = f'<tr><th class="marca"></th>{marcas}<th class="marca"></th><th class="marca"></th><th class="marca"></th></tr>'
    columnas = "".join(f'<th class="{_clases("col-entra" if j == entra else "", clase_columna(j), clase_binv(j))}">'
                       f'{chip_variable(n, t)}</th>' for j, (n, t) in enumerate(zip(nombres, tipos)))
    encabezado = f"<tr><th>Base</th>{columnas}<th>LD</th><th>Razón</th><th></th></tr>"

    filas = []
    for i, fila in enumerate(paso["T"]):
        es_sale = hay_pivote and i == sale
        celdas = []
        for j, valor in enumerate(fila):
            clase = "pivote" if (es_sale and j == entra) else ("col-entra" if j == entra else "")
            celdas.append(f'<td class="{_clases(clase, clase_columna(j), clase_binv(j))}">{html_fraccion(valor)}</td>')
        razon = razones[i]
        clase_razon = "razon-min" if razon is not None and razon == razon_min else ""
        texto_razon = "—" if razon is None else html_fraccion(razon)
        marca = "← sale" if es_sale else ""
        clase_fila = "fila-sale" if es_sale else ""
        if i in marca_fila:
            acerto = marca_fila[i]
            marca = (marca + " ✓").strip() if acerto else "✗ su elección"
            clase_fila = _clases(clase_fila, "prueba-fila-ok" if acerto else "prueba-fila-mal")
        basica = nombres[paso["basis"][i]]
        filas.append(f'<tr class="{clase_fila}"><td class="base">'
                     f'{chip_variable(basica, tipos[paso["basis"][i]])}</td>{"".join(celdas)}'
                     f'<td>{html_fraccion(paso["rhs"][i])}</td><td class="{clase_razon}">{texto_razon}</td>'
                     f'<td class="marca-sale">{marca}</td></tr>')

    costos = "".join(f'<td class="{_clases("col-entra" if j == entra else "", clase_columna(j), clase_binv(j))}">'
                     f'{html_valor(d)}</td>'
                     for j, d in enumerate(paso["d"]))
    filas.append(f'<tr class="fila-z"><td>z<sub>j</sub> − c<sub>j</sub></td>{costos}'
                 f'<td>{html_valor(paso["z"])}</td><td></td><td></td></tr>')
    return (f'<div class="tabla-wrap"><table class="tablero tablero-simplex"><thead>{encabezado_marcas}{encabezado}'
            f'</thead><tbody>{"".join(filas)}</tbody></table></div>')


def tabla_simple(encabezado: Sequence[str], filas: Sequence[Sequence[str]],
                 resaltar_fila: int | None = None, clase_resaltado: str = "fila-sale",
                 numerica: bool = False, fila_elegida: Optional[Marca] = None) -> str:
    """Tabla HTML con el estilo del tablero; las celdas ya vienen como HTML.

    Args:
        resaltar_fila: Índice de la fila a destacar (None para ninguna).
        clase_resaltado: "fila-sale" (amarillo) o "fila-entra" (azul).
        numerica: True para usar cifras monoespaciadas y tabulares desde la
            segunda columna, como en el tablero simplex.
        fila_elegida: En el modo Pon a prueba, la fila que eligió el
            estudiante y si acertó (borde verde o fondo rojo suave).
    """
    def clase_de(i: int) -> str:
        clase = clase_resaltado if i == resaltar_fila else ""
        if fila_elegida and fila_elegida[0] == i:
            clase = _clases(clase, "prueba-fila-ok" if fila_elegida[1] else "prueba-fila-mal")
        return clase

    cabeza = "".join(f"<th>{c}</th>" for c in encabezado)
    cuerpo = "".join(
        f'<tr class="{clase_de(i)}">' + "".join(f"<td>{c}</td>" for c in fila) + "</tr>"
        for i, fila in enumerate(filas))
    clases = "tablero tablero-simplex" if numerica else "tablero"
    return (f'<div class="tabla-wrap"><table class="{clases}"><thead><tr>{cabeza}</tr></thead>'
            f'<tbody>{cuerpo}</tbody></table></div>')


def lista_operaciones(operaciones: Sequence[str]) -> str:
    filas = "".join(f"<div>{escape(_con_subindices(op))}</div>" for op in operaciones)
    return f'<div class="operaciones">{filas}</div>'


def _con_subindices(texto: str) -> str:
    return re.sub(r"R\d+", lambda m: nombre_unicode(m.group()), texto)
