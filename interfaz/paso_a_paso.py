"""Vista del paso a paso: forma estándar e iteraciones de cualquiera de los dos métodos."""
from __future__ import annotations

from typing import Any

import streamlit as st

from optimizacion.forma_estandar import ARTIFICIAL, EXCESO, HOLGURA, FormaEstandar
from interfaz import prueba
from interfaz.componentes import (barra_progreso, cuadricula_tarjetas, html, leyenda_visual, lista_operaciones,
                                  muestra_color, tabla_simple, tablero_html, tarjeta, tarjeta_html)
from interfaz.notacion import (SIMBOLO_LATEX, chip_variable, html_fraccion, html_valor, latex_expresion,
                               latex_matriz, latex_valor, latex_vector_columna, latex_vector_fila,
                               nombre_latex, nombre_unicode)
from optimizacion.modelo import Problema

# ---------------------------------------------------------------- forma estándar

_EXPLICACION_TIPO = {
    HOLGURA: "holgura: lo que sobra del recurso (≤)",
    EXCESO: "exceso: lo que se pasa del mínimo (≥)",
    ARTIFICIAL: "artificial: arranque ficticio, penalizada con −M",
}


_TIPOS_LEYENDA = [("x", "x", "original"), ("s", HOLGURA, "holgura"), ("e", EXCESO, "exceso"),
                  ("a", ARTIFICIAL, "artificial")]


def _leyenda_tipos() -> str:
    elementos = [('<span class="titulo">Colores de las variables</span>', "")]
    elementos += [(chip_variable(letra, tipo), nombre) for letra, tipo, nombre in _TIPOS_LEYENDA]
    elementos.append(("", "· pase el cursor sobre cualquier variable para ver qué representa"))
    return leyenda_visual(elementos)


def forma_estandar(p: Problema, forma: FormaEstandar) -> None:
    """Explica, en orden, cómo se llega del problema original a la forma estándar."""
    html(_leyenda_tipos())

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


_GUIA_GRAN_M = """
1. **Mire la fila inferior zⱼ − cⱼ** (costos reducidos). Si hay algún valor negativo, Z todavía puede mejorar.
2. **La columna con el valor más negativo es la que entra** (azul, marcada con ↓ entra): es la variable que más
   mejora Z por cada unidad.
3. **Prueba de la razón mínima:** se divide cada lado derecho (LD) entre el número de esa columna, solo donde ese
   número es positivo. La fila con la menor razón es la que sale (amarilla, ← sale): su variable es la primera que
   llegaría a 0.
4. **El cruce entre la columna que entra y la fila que sale es el pivote** (naranja). Se divide su fila para
   volverlo 1 y se hacen ceros en el resto de la columna (tarjeta 4); así se obtiene el tablero siguiente.
5. **Cuando ningún zⱼ − cⱼ es negativo, el método se detiene.** Si no queda ninguna artificial positiva, esa es la
   solución óptima; si queda alguna, el problema es infactible.
"""

_GUIA_REVISADO = """
1. **B⁻¹ es la protagonista:** es la inversa de las columnas de las variables básicas. Con ella se calcula todo lo
   demás, sin guardar el tablero completo.
2. **x<sub>B</sub> = B⁻¹b** da el valor actual de las variables básicas, y **π = c<sub>B</sub>·B⁻¹** son los precios duales.
3. **Tarjeta 1:** con π se calcula el costo reducido de cada no básica, zⱼ − cⱼ = π·aⱼ − cⱼ. Entra la de valor
   más negativo: aparece encerrada en un círculo y con su fila en azul.
4. **Tarjeta 2:** solo para la variable que entra se calcula su columna **y = B⁻¹aⱼ**. La razón mínima
   x<sub>B</sub> ÷ y (solo donde y > 0) indica qué básica sale: su fila queda en amarillo.
5. **Tarjeta 3:** en lugar de invertir de nuevo, B⁻¹ se actualiza multiplicándola por la matriz **E**.
6. **Cuando ningún zⱼ − cⱼ es negativo, el método se detiene.** Si no queda ninguna artificial positiva, esa es la
   solución óptima; si queda alguna, el problema es infactible.
"""


def _leyenda_resaltados(es_revisado: bool) -> str:
    titulo = ('<span class="titulo">Cómo leer los resaltados</span>', "")
    elegida = (chip_variable("x1", "x", marcado=True), "variable que entra (encerrada en un círculo)")
    if es_revisado:
        elementos = [titulo, elegida,
                     (muestra_color("entra"), "su fila en la tabla de costos reducidos"),
                     (muestra_color("sale"), "básica que sale (menor razón)")]
    else:
        elementos = [titulo,
                     (muestra_color("entra"), "↓ columna de la variable que entra"),
                     (muestra_color("sale"), "← fila de la variable que sale"),
                     (muestra_color("pivote"), "pivote"),
                     (muestra_color("fila-z"), "fila z<sub>j</sub> − c<sub>j</sub>: costos reducidos"),
                     elegida]
    return leyenda_visual(elementos)


def iteraciones(forma: FormaEstandar, res: dict[str, Any], clave: str) -> None:
    """Navegador de iteraciones (anterior / siguiente / deslizador) o todas a la vez.

    Antes de las iteraciones muestra la guía de lectura del método y una
    leyenda con los colores reales de cada resaltado.
    """
    pasos = res["steps"]
    total = len(pasos)
    etiquetas = _etiquetas(res)
    es_revisado = "B_inv" in pasos[0]
    with st.expander("¿Cómo leer cada iteración?"):
        st.markdown(_GUIA_REVISADO if es_revisado else _GUIA_GRAN_M, unsafe_allow_html=True)
    html(_leyenda_resaltados(es_revisado) + _leyenda_tipos())

    modo_prueba = st.toggle("🧪 Modo Pon a prueba: decida usted qué entra y qué sale", key=f"prueba_{clave}")
    with st.expander("¿De qué se trata el modo Pon a prueba?"):
        st.markdown(prueba.EXPLICACION)
    if modo_prueba:
        _marcador_prueba(clave, total)
    ver_todas = st.toggle("Mostrar todas las iteraciones seguidas", key=f"todas_{clave}", disabled=modo_prueba,
                          help="No disponible en el modo Pon a prueba, que va iteración por iteración.")

    if ver_todas and not modo_prueba:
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
    marcas = prueba.marcas(clave, k) if modo_prueba else (None, None)
    if modo_prueba and not _pregunta_resuelta(forma, res, clave, k, marcas):
        return
    _mostrar_paso(forma, res, k, *marcas)


# ---------------------------------------------------------------- modo Pon a prueba

def _marcador_prueba(clave: str, total: int) -> None:
    """Insignias de aciertos, racha actual y mejor racha, con el botón para reiniciar."""
    aciertos, intentos, racha, mejor = prueba.puntaje(clave)
    izquierda, derecha = st.columns([3, 1], vertical_alignment="center")
    with izquierda:
        if intentos:
            clase_racha = "insignia racha-activa" if racha else "insignia"
            html(f'<div class="insignias"><span class="insignia">Aciertos <b>{aciertos} de {intentos}</b></span>'
                 f'<span class="{clase_racha}">Racha <b>{racha}</b></span>'
                 f'<span class="insignia">Mejor racha <b>{mejor}</b></span></div>')
        else:
            html('<div class="insignias"><span class="insignia">Aciertos <b>0</b></span>'
                 '<span class="leyenda">Responda la primera pregunta para empezar.</span></div>')
    derecha.button("Reiniciar prueba", key=f"pq_reinicio_{clave}", on_click=prueba.reiniciar,
                   args=(clave, total), width="stretch")


def _pregunta_resuelta(forma: FormaEstandar, res: dict[str, Any], clave: str, k: int, marcas) -> bool:
    """Muestra la pregunta pendiente de la iteración k. Devuelve True si ya se puede revelar todo.

    `marcas` es (columna elegida, fila elegida): lo que el estudiante ya eligió se marca en el
    tablero con borde verde y ✓ (acierto) o fondo rojo suave y ✗ (error).
    """
    paso = res["steps"][k]
    datos = prueba.estado(clave, k)
    prueba.mostrar_evaluacion(datos["entra"])
    prueba.mostrar_evaluacion(datos["sale"])
    if datos["etapa"] == prueba.REVELADO:
        return True

    es_revisado = "B_inv" in paso
    eligiendo_entrada = datos["etapa"] == prueba.ELIGE_ENTRA
    if es_revisado:
        _revisado_resumen(res, paso)
        _revisado_costos(forma, res, paso, revelar=not eligiendo_entrada, columna_elegida=marcas[0])
        if not eligiendo_entrada:
            nombre = nombre_latex(res["names"][paso["enter"]])
            st.latex(f"y = B^{{-1}}a_{{{nombre}}} = {latex_vector_columna(paso['columna'])}")
    else:
        parcial = {**paso, "leave": None, "ratios": None, "enter": None if eligiendo_entrada else paso["enter"]}
        html(tablero_html(res, parcial, columna_elegida=marcas[0]))

    if eligiendo_entrada:
        pregunta, opciones = "¿Qué variable entra a la base?", prueba.opciones_entrada(res, paso)
        pista = "Pista: busque el costo reducido z<sub>j</sub> − c<sub>j</sub> más negativo."
    else:
        pregunta, opciones = "¿Qué variable sale de la base?", prueba.opciones_salida(res, paso)
        pista = ("Pista: divida cada " + ("x<sub>B</sub> entre y" if es_revisado else "lado derecho entre el número "
                 "de la columna azul") + ", solo donde ese número sea positivo, y busque la menor razón.")
    html(f'<p class="leyenda">{pista}</p>')
    widget = f"pq_opcion_{clave}_{k}_{datos['etapa']}"
    st.radio(pregunta, opciones, index=None, key=widget, horizontal=True)
    comprobar, ver = st.columns([1, 1])
    comprobar.button("Comprobar", type="primary", key=f"pq_comprobar_{clave}_{k}_{datos['etapa']}",
                     on_click=prueba.comprobar, args=(clave, k, res, widget, datos["etapa"]),
                     disabled=st.session_state.get(widget) is None, width="stretch")
    ver.button("Ver la respuesta", key=f"pq_ver_{clave}_{k}", on_click=prueba.revelar, args=(clave, k),
               width="stretch")
    return False


def _titulo_paso(res: dict[str, Any], k: int) -> str:
    unidad = "Base" if "B_inv" in res["steps"][k] else "Tablero"
    es_final = k == len(res["steps"]) - 1
    if k == 0:
        return f"{unidad} inicial" + (" (y final)" if es_final else "")
    return f"Iteración {k}" + (f" — {unidad.lower()} final" if es_final else "")


def _punto_actual(res: dict[str, Any], paso: dict[str, Any]) -> str:
    """Con dos variables, el vértice (x1, x2) que corresponde a esta solución básica."""
    if res["kinds"].count("x") != 2:
        return ""
    valores = dict(zip(paso["basis"], paso["rhs"] if "rhs" in paso else paso["xB"]))
    x1, x2 = valores.get(0, 0), valores.get(1, 0)
    fuera = any(valores.get(j, 0) > 0 for j in res["art"])
    nota = " Todavía está fuera de la región factible porque quedan artificiales positivas." if fuera else ""
    return (f'<p class="leyenda">Esta solución básica es el punto (x₁, x₂) = ({html_fraccion(x1)}, '
            f'{html_fraccion(x2)}).{nota} En la pestaña <b>Método gráfico</b> se ve el recorrido completo.</p>')


def _mostrar_paso(forma: FormaEstandar, res: dict[str, Any], k: int, columna_elegida=None,
                  fila_elegida=None) -> None:
    """Dibuja la iteración k dentro de un contenedor propio.

    La key cambia con cada iteración, así que Streamlit crea el contenedor de
    nuevo y la animación de entrada (fadeSlideIn, en estilos.py) se repite al
    pulsar Anterior o Siguiente.
    """
    paso = res["steps"][k]
    es_revisado = "B_inv" in paso
    with st.container(key=f"anim_paso_{'r' if es_revisado else 'g'}_{k}"):
        html(_punto_actual(res, paso))
        if es_revisado:
            _paso_revisado(forma, res, k, columna_elegida, fila_elegida)
        else:
            _paso_gran_m(res, paso, columna_elegida, fila_elegida)


# ---------------------------------------------------------------- Gran M

def _paso_gran_m(res: dict[str, Any], paso: dict[str, Any], columna_elegida=None, fila_elegida=None) -> None:
    html(tablero_html(res, paso, columna_elegida, fila_elegida))
    if paso["enter"] is None:
        _cierre(res, paso, paso["rhs"])
        return
    columna = [fila[paso["enter"]] for fila in paso["T"]]
    tarjetas = _tarjetas_decision(res, paso, columna, paso["rhs"], fila_elegida)
    if paso.get("operaciones"):
        tarjetas.append(tarjeta_html(
            "filas", "Operaciones de fila para el siguiente tablero",
            "<p>Se divide la fila del pivote para volverlo 1 y se anulan los demás valores de su columna:</p>"
            + lista_operaciones(paso["operaciones"]), numero=4))
    cuadricula_tarjetas(tarjetas)


def _tarjetas_decision(res: dict[str, Any], paso: dict[str, Any], columna, lados_derechos,
                       fila_elegida=None) -> list[str]:
    """Tarjetas ①②③: quién entra (azul), prueba de la razón mínima (ámbar) y quién sale (naranja)."""
    nombres, tipos = res["names"], res["kinds"]
    entra, sale = paso["enter"], paso["leave"]
    negativos = [j for j, d in enumerate(paso["d"]) if d < 0]
    chips = " ".join(f'{chip_variable(nombres[j], tipos[j], marcado=j == entra)} {html_valor(paso["d"][j])}'
                     for j in negativos)
    tarjetas = [tarjeta_html("entra", f"Entra {nombre_unicode(nombres[entra])}",
                             f"<p>Costos reducidos negativos (aún se puede mejorar Z): {chips}</p>"
                             f"<p>{paso['motivo_entrada']}</p>", numero=1)]

    filas = []
    for i, razon in enumerate(paso["ratios"]):
        basica = chip_variable(nombres[paso["basis"][i]], tipos[paso["basis"][i]])
        cuenta = ("no participa (coef. ≤ 0)" if razon is None else
                  f"{html_fraccion(lados_derechos[i])} ÷ {html_fraccion(columna[i])} = <b>{html_fraccion(razon)}</b>")
        filas.append([basica, cuenta])
    tarjetas.append(tarjeta_html("razon", "Prueba de la razón mínima",
                                 tabla_simple(["Básica", "LD ÷ coeficiente"], filas, resaltar_fila=sale,
                                              numerica=True, fila_elegida=fila_elegida), numero=2))

    if sale is None:
        tarjetas.append(tarjeta_html("alerta", "Sin razón mínima: no acotado",
                                     f"<p>{paso['motivo_salida']}</p>", numero=3))
    else:
        sale_nombre = nombres[paso["basis"][sale]]
        tarjetas.append(tarjeta_html(
            "pivote", f"Sale {nombre_unicode(sale_nombre)} · pivote {html_fraccion(paso['pivot'])}",
            f"<p>Tiene la menor razón: es la primera básica que llega a 0 cuando "
            f"{nombre_unicode(nombres[entra])} crece. Más allá de ese valor se volvería negativa.</p>"
            + ("<p><b>Empate en la razón mínima:</b> la próxima solución será degenerada.</p>"
               if "empate" in paso["motivo_salida"] else ""), numero=3))
    return tarjetas


def _cierre(res: dict[str, Any], paso: dict[str, Any], valores: list) -> None:
    """Tarjeta del último paso: óptimo, o infactible si quedó una artificial positiva."""
    solucion = _solucion_del_tablero(res, paso["basis"], valores)
    if paso.get("infactible"):
        tarjeta("alerta", "El método se detuvo, pero el problema es infactible",
                f"<p>{paso['motivo_entrada']}</p><p>{paso['motivo_salida']}</p>" + solucion)
    else:
        tarjeta("optimo", "Prueba de optimalidad: ¡óptimo!", f"<p>{paso['texto']}</p>" + solucion)


def _solucion_del_tablero(res: dict[str, Any], base: list[int], valores: list) -> str:
    nombres, tipos = res["names"], res["kinds"]
    chips = " ".join(f"{chip_variable(nombres[j], tipos[j])} = {html_fraccion(v)}" for j, v in zip(base, valores))
    return f"<p>Variables básicas: {chips}. Las demás valen 0.</p>"


# ---------------------------------------------------------------- simplex revisado

def _revisado_resumen(res: dict[str, Any], paso: dict[str, Any]) -> None:
    """Base actual, B⁻¹, x_B, c_B, π y Z' de una iteración del simplex revisado."""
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


def _revisado_costos(forma: FormaEstandar, res: dict[str, Any], paso: dict[str, Any], revelar: bool,
                     columna_elegida=None) -> None:
    """Tarjeta 1: costos reducidos de las no básicas; con `revelar` se marca la que entra y por qué."""
    nombres, tipos = res["names"], res["kinds"]
    entra = paso["enter"] if revelar else None
    no_basicas = [j for j in range(len(nombres)) if j not in paso["basis"]]
    fila_elegida = None
    if columna_elegida and columna_elegida[0] in no_basicas:
        fila_elegida = (no_basicas.index(columna_elegida[0]), columna_elegida[1])
    filas = [[chip_variable(nombres[j], tipos[j], marcado=j == entra), html_valor(forma.costos[j]),
              html_valor(paso["d"][j] + forma.costos[j]), f"<b>{html_valor(paso['d'][j])}</b>"] for j in no_basicas]
    fila_entra = no_basicas.index(entra) if entra is not None else None
    tarjeta("entra", "Costos reducidos de las no básicas: z<sub>j</sub> − c<sub>j</sub> = π·a<sub>j</sub> − c<sub>j</sub>",
            tabla_simple(["Variable", "c<sub>j</sub>", "π·a<sub>j</sub>", "z<sub>j</sub> − c<sub>j</sub>"], filas,
                         resaltar_fila=fila_entra, clase_resaltado="fila-entra", numerica=True,
                         fila_elegida=fila_elegida)
            + (f"<p>{paso['motivo_entrada']}</p>" if revelar else ""), numero=1)


def _paso_revisado(forma: FormaEstandar, res: dict[str, Any], k: int, columna_elegida=None,
                   fila_elegida=None) -> None:
    """Iteración del revisado: resumen de B⁻¹ y luego las tarjetas en 2x2 (con sus fórmulas al lado)."""
    paso = res["steps"][k]
    nombres, tipos = res["names"], res["kinds"]
    base = paso["basis"]
    _revisado_resumen(res, paso)
    entra, sale = paso["enter"], paso["leave"]
    if entra is None:
        _revisado_costos(forma, res, paso, revelar=True, columna_elegida=columna_elegida)
        _cierre(res, paso, paso["xB"])
        return

    costos, razon = st.columns(2)
    with costos:
        _revisado_costos(forma, res, paso, revelar=True, columna_elegida=columna_elegida)
    with razon:
        st.latex(f"y = B^{{-1}}a_{{{nombre_latex(nombres[entra])}}} = {latex_vector_columna(paso['columna'])}")
        filas = []
        for i, valor in enumerate(paso["ratios"]):
            cuenta = ("no participa (y ≤ 0)" if valor is None else
                      f"{html_fraccion(paso['xB'][i])} ÷ {html_fraccion(paso['columna'][i])} = <b>{html_fraccion(valor)}</b>")
            filas.append([chip_variable(nombres[base[i]], tipos[base[i]]), cuenta])
        tarjeta("razon", "Prueba de la razón mínima con x<sub>B</sub> ÷ y",
                tabla_simple(["Básica", "x<sub>B</sub> ÷ y"], filas, resaltar_fila=sale, numerica=True,
                             fila_elegida=fila_elegida), numero=2)

    salida, actualizacion = st.columns(2)
    with salida:
        if sale is None:
            tarjeta("alerta", "Sin razón mínima: no acotado", f"<p>{paso['motivo_salida']}</p>", numero=3)
            return
        tarjeta("pivote", f"Sale {nombre_unicode(nombres[base[sale]])} · pivote {html_fraccion(paso['pivot'])}",
                "<p>B⁻¹ se actualiza con la matriz elemental E: es la identidad con la columna del pivote "
                "cambiada por −y<sub>i</sub>/y<sub>r</sub> (y 1/y<sub>r</sub> en el pivote).</p>", numero=3)
    with actualizacion:
        siguiente = res["steps"][k + 1]["B_inv"]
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
