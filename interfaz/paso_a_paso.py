"""Vista del paso a paso: forma estándar e iteraciones de cualquiera de los dos métodos."""
from __future__ import annotations

from typing import Any

import streamlit as st

from forma_estandar import ARTIFICIAL, EXCESO, HOLGURA, FormaEstandar
from interfaz.componentes import (barra_progreso, html, lista_operaciones, tabla_simple, tablero_html,
                                  tarjeta)
from interfaz.notacion import (SIMBOLO_LATEX, chip_variable, html_fraccion, html_valor, latex_expresion,
                               latex_matriz, latex_valor, latex_vector_columna, latex_vector_fila,
                               nombre_latex, nombre_unicode)
from modelo import Problema

# ---------------------------------------------------------------- forma estándar

_EXPLICACION_TIPO = {
    HOLGURA: "holgura: lo que sobra del recurso (≤)",
    EXCESO: "exceso: lo que se pasa del mínimo (≥)",
    ARTIFICIAL: "artificial: arranque ficticio, penalizada con −M",
}


def forma_estandar(p: Problema, forma: FormaEstandar) -> None:
    """Explica, en orden, cómo se llega del problema original a la forma estándar."""
    html('<p class="leyenda">Tipos de variable: '
         + chip_variable("x", "x") + " original "
         + chip_variable("s", HOLGURA) + " holgura "
         + chip_variable("e", EXCESO) + " exceso "
         + chip_variable("a", ARTIFICIAL) + " artificial</p>")

    pasos = []
    if not p.maximize:
        pasos.append("Es un problema de <b>minimización</b>: se resuelve como maximización de "
                     "Z' = −Z (minimizar Z es lo mismo que maximizar −Z). Al final se cambia el signo.")
    for i, invertida in enumerate(forma.invertidas):
        if invertida:
            pasos.append(f"R{i + 1} tiene lado derecho negativo ({html_fraccion(p.b[i])}): se multiplica "
                         "por −1 y la desigualdad cambia de sentido, porque el simplex necesita b ≥ 0.")
    for i in range(p.m):
        agregadas = [j for j in range(p.n, forma.num_columnas) if forma.filas[i][j] != 0]
        descripcion = ", ".join(f"{chip_variable(forma.nombres[j], forma.tipos[j])} "
                                f"({_EXPLICACION_TIPO[forma.tipos[j]]})" for j in agregadas)
        pasos.append(f"En R{i + 1} se agrega {descripcion}.")
    if forma.artificiales:
        pasos.append("Las artificiales no existen en el problema real: se les pone costo −M (M muy grande) "
                     "para que el método las saque de la base. Si al final alguna sigue positiva, el problema "
                     "es infactible.")
    else:
        pasos.append("Todas las restricciones son ≤ con b ≥ 0: las holguras forman la base inicial y "
                     "no hacen falta artificiales.")
    html("<ol>" + "".join(f"<li>{paso}</li>" for paso in pasos) + "</ol>")

    objetivo = latex_expresion(forma.costos, forma.nombres, forma.tipos)
    restricciones = r" \\ ".join(
        f"{latex_expresion(fila, forma.nombres, forma.tipos)} &= {latex_valor(b)}"
        for fila, b in zip(forma.filas, forma.lados_derechos))
    variables = ", ".join(nombre_latex(n) for n in forma.nombres)
    st.latex(f"\\begin{{aligned}} \\max\\; Z' &= {objetivo} \\\\[2pt] {restricciones} \\\\[2pt] "
             f"{variables} &\\ge 0 \\end{{aligned}}")


# ---------------------------------------------------------------- navegación

def _etiquetas(res: dict[str, Any]) -> list[str]:
    total = len(res["steps"])
    return ["Inicio" if k == 0 else ("Final" if k == total - 1 else f"Iter. {k}") for k in range(total)]


def _mover(clave: str, delta: int, total: int) -> None:
    st.session_state[clave] = min(max(st.session_state.get(clave, 0) + delta, 0), total - 1)


def iteraciones(forma: FormaEstandar, res: dict[str, Any], clave: str) -> None:
    """Navegador de iteraciones (anterior / siguiente / deslizador) o todas a la vez."""
    pasos = res["steps"]
    total = len(pasos)
    etiquetas = _etiquetas(res)
    ver_todas = st.toggle("Mostrar todas las iteraciones seguidas", key=f"todas_{clave}")

    if ver_todas:
        for k in range(total):
            st.markdown(f"#### {_titulo_paso(res, k)}")
            _mostrar_paso(forma, res, k)
            st.divider()
        return

    clave_k = f"k_{clave}"
    st.session_state.setdefault(clave_k, 0)
    st.session_state[clave_k] = min(st.session_state[clave_k], total - 1)
    izquierda, centro, derecha = st.columns([1, 4, 1], vertical_alignment="center")
    izquierda.button("◀ Anterior", key=f"ant_{clave}", on_click=_mover, args=(clave_k, -1, total),
                     disabled=st.session_state[clave_k] == 0, width="stretch")
    derecha.button("Siguiente ▶", key=f"sig_{clave}", on_click=_mover, args=(clave_k, 1, total),
                   disabled=st.session_state[clave_k] == total - 1, width="stretch", type="primary")
    if total > 1:
        centro.slider("Iteración", 0, total - 1, key=clave_k, label_visibility="collapsed")
    k = st.session_state[clave_k]
    barra_progreso(total, k, etiquetas)
    st.markdown(f"#### {_titulo_paso(res, k)}")
    _mostrar_paso(forma, res, k)


def _titulo_paso(res: dict[str, Any], k: int) -> str:
    unidad = "Base" if "B_inv" in res["steps"][k] else "Tablero"
    es_final = k == len(res["steps"]) - 1
    if k == 0:
        return f"{unidad} inicial" + (" (y final)" if es_final else "")
    return f"Iteración {k}" + (f" — {unidad.lower()} final" if es_final else "")


def _mostrar_paso(forma: FormaEstandar, res: dict[str, Any], k: int) -> None:
    paso = res["steps"][k]
    if "B_inv" in paso:
        _paso_revisado(forma, res, k)
    else:
        _paso_gran_m(res, paso)


# ---------------------------------------------------------------- Gran M

def _paso_gran_m(res: dict[str, Any], paso: dict[str, Any]) -> None:
    html(tablero_html(res, paso))
    html('<p class="leyenda">Columna azul (↓ entra): variable que entra · fila amarilla (← sale): '
         'variable que sale · celda naranja con borde: pivote · fila inferior: costos reducidos z<sub>j</sub> − c<sub>j</sub>.</p>')
    columna = None if paso["enter"] is None else [fila[paso["enter"]] for fila in paso["T"]]
    _decisiones(res, paso, columna, paso["rhs"])
    if paso.get("operaciones"):
        tarjeta("pivote", "Operaciones de fila para el siguiente tablero",
                "<p>Se divide la fila del pivote para volverlo 1 y se anulan los demás valores de su columna:</p>"
                + lista_operaciones(paso["operaciones"]), numero=4)


def _decisiones(res: dict[str, Any], paso: dict[str, Any], columna, lados_derechos) -> None:
    """Tarjetas ①②③: quién entra, prueba de la razón mínima y quién sale."""
    nombres, tipos = res["names"], res["kinds"]
    entra, sale = paso["enter"], paso["leave"]

    if entra is None:
        tarjeta("optimo", "Prueba de optimalidad: ¡óptimo!",
                f"<p>{paso['texto']}</p>" + _solucion_del_tablero(res, paso["basis"], lados_derechos))
        return

    negativos = [j for j, d in enumerate(paso["d"]) if d < 0]
    chips = " ".join(f'{chip_variable(nombres[j], tipos[j], marcado=j == entra)} {html_valor(paso["d"][j])}'
                     for j in negativos)
    uno, dos, tres = st.columns(3)
    with uno:
        tarjeta("entra", f"Entra {nombre_unicode(nombres[entra])}",
                f"<p>Costos reducidos negativos (aún se puede mejorar Z): {chips}</p>"
                f"<p>{paso['motivo_entrada']}</p>", numero=1)
    with dos:
        filas = []
        for i, razon in enumerate(paso["ratios"]):
            basica = chip_variable(nombres[paso["basis"][i]], tipos[paso["basis"][i]])
            cuenta = ("no participa (coef. ≤ 0)" if razon is None else
                      f"{html_fraccion(lados_derechos[i])} ÷ {html_fraccion(columna[i])} = <b>{html_fraccion(razon)}</b>")
            filas.append([basica, cuenta])
        tarjeta("sale", "Prueba de la razón mínima",
                tabla_simple(["Básica", "LD ÷ coeficiente"], filas, resaltar_fila=sale), numero=2)
    with tres:
        if sale is None:
            tarjeta("alerta", "Sin razón mínima: no acotado", f"<p>{paso['motivo_salida']}</p>", numero=3)
        else:
            sale_nombre = nombres[paso["basis"][sale]]
            tarjeta("sale", f"Sale {nombre_unicode(sale_nombre)} · pivote {html_fraccion(paso['pivot'])}",
                    f"<p>Tiene la menor razón: es la primera básica que llega a 0 cuando "
                    f"{nombre_unicode(nombres[entra])} crece. Más allá de ese valor se volvería negativa.</p>"
                    + ("<p><b>Empate en la razón mínima:</b> la próxima solución será degenerada.</p>"
                       if "empate" in paso["motivo_salida"] else ""), numero=3)


def _solucion_del_tablero(res: dict[str, Any], base: list[int], valores: list) -> str:
    nombres, tipos = res["names"], res["kinds"]
    chips = " ".join(f"{chip_variable(nombres[j], tipos[j])} = {html_fraccion(v)}" for j, v in zip(base, valores))
    return f"<p>Variables básicas: {chips}. Las demás valen 0.</p>"


# ---------------------------------------------------------------- simplex revisado

def _paso_revisado(forma: FormaEstandar, res: dict[str, Any], k: int) -> None:
    paso = res["steps"][k]
    nombres, tipos = res["names"], res["kinds"]
    base = paso["basis"]
    html("<p>Base actual: " + " ".join(chip_variable(nombres[j], tipos[j]) for j in base)
         + ". En el simplex revisado no se guarda el tablero: todo sale de B⁻¹.</p>")

    nombres_base = [nombre_latex(nombres[j]) for j in base]
    a, b = st.columns(2)
    with a:
        st.latex(f"B^{{-1}} = {latex_matriz(paso['B_inv'])}")
        st.latex(f"x_B = B^{{-1}}b = {latex_vector_columna(paso['xB'])}"
                 f"\\;\\; ({', '.join(nombres_base)})")
    with b:
        st.latex(f"c_B = {latex_vector_fila(paso['cB'])}")
        st.latex(f"\\pi = c_B B^{{-1}} = {latex_vector_fila(paso['pi'])}")
        st.latex(f"Z' = c_B\\, x_B = {latex_valor(paso['z'])}")

    entra, sale = paso["enter"], paso["leave"]
    no_basicas = [j for j in range(len(nombres)) if j not in base]
    filas = [[chip_variable(nombres[j], tipos[j], marcado=j == entra), html_valor(forma.costos[j]),
              html_valor(paso["d"][j] + forma.costos[j]), f"<b>{html_valor(paso['d'][j])}</b>"] for j in no_basicas]
    fila_entra = no_basicas.index(entra) if entra is not None else None
    tarjeta("entra", "Costos reducidos de las no básicas: z<sub>j</sub> − c<sub>j</sub> = π·a<sub>j</sub> − c<sub>j</sub>",
            tabla_simple(["Variable", "c<sub>j</sub>", "π·a<sub>j</sub>", "z<sub>j</sub> − c<sub>j</sub>"], filas,
                         resaltar_fila=fila_entra, clase_resaltado="fila-entra")
            + f"<p>{paso['motivo_entrada']}</p>", numero=1)

    if entra is None:
        tarjeta("optimo", "Prueba de optimalidad: ¡óptimo!", _solucion_del_tablero(res, base, paso["xB"]))
        return

    dos, tres = st.columns(2)
    with dos:
        st.latex(f"y = B^{{-1}}a_{{{nombre_latex(nombres[entra])}}} = {latex_vector_columna(paso['columna'])}")
        filas = []
        for i, razon in enumerate(paso["ratios"]):
            cuenta = ("no participa (y ≤ 0)" if razon is None else
                      f"{html_fraccion(paso['xB'][i])} ÷ {html_fraccion(paso['columna'][i])} = <b>{html_fraccion(razon)}</b>")
            filas.append([chip_variable(nombres[base[i]], tipos[base[i]]), cuenta])
        tarjeta("sale", "Prueba de la razón mínima con x<sub>B</sub> ÷ y",
                tabla_simple(["Básica", "x<sub>B</sub> ÷ y"], filas, resaltar_fila=sale), numero=2)
    with tres:
        if sale is None:
            tarjeta("alerta", "Sin razón mínima: no acotado", f"<p>{paso['motivo_salida']}</p>", numero=3)
            return
        siguiente = res["steps"][k + 1]["B_inv"]
        tarjeta("pivote", f"Sale {nombre_unicode(nombres[base[sale]])} · pivote {html_fraccion(paso['pivot'])}",
                "<p>B⁻¹ se actualiza con la matriz elemental E: es la identidad con la columna del pivote "
                "cambiada por −y<sub>i</sub>/y<sub>r</sub> (y 1/y<sub>r</sub> en el pivote).</p>", numero=3)
        st.latex(f"E = {latex_matriz(paso['eta'])}")
        st.latex(f"B^{{-1}}_{{\\text{{nueva}}}} = E\\,B^{{-1}} = {latex_matriz(siguiente)}")


def interpretacion_latex(p: Problema) -> str:
    """Modelo del usuario en LaTeX, como en un libro de texto."""
    nombres = [f"x{j + 1}" for j in range(p.n)]
    restricciones = r" \\ ".join(
        f"{latex_expresion(fila, nombres)} &{SIMBOLO_LATEX[s]} {latex_valor(b)}"
        for fila, s, b in zip(p.A, p.sense, p.b))
    variables = ", ".join(nombre_latex(n) for n in nombres)
    return (f"\\begin{{aligned}} \\{'max' if p.maximize else 'min'}\\; Z &= {latex_expresion(p.c, nombres)} \\\\[2pt] "
            f"\\text{{s.a.}}\\quad {restricciones} \\\\[2pt] {variables} &\\ge 0 \\end{{aligned}}")
