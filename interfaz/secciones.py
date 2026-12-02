"""Secciones de resultados: solución, gráfico, sensibilidad, comparación y exportación."""
from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from html import escape
from typing import Any, Optional

import streamlit as st

from optimizacion.comparacion import Trabajo, comparar, proyeccion
from optimizacion.entrada_texto import a_texto
from optimizacion.formato import expresion_lineal
from optimizacion.grafico import grafico
from datos.historias import Historia
from datos.historias import interpretar as interpretar_historia
from interfaz.componentes import html, pod, tabla_simple, tablero_html, tarjeta, titulo_pod
from interfaz.estilos import estilo_grafico
from interfaz.notacion import (html_fraccion, html_valor, latex_expresion, latex_matriz, latex_vector_columna,
                               latex_vector_fila, nombre_unicode, subindice)
from optimizacion.modelo import SIMB, Problema, construir, desde_dict
from interfaz.planteamiento import ERROR, OK, Revision, opciones_de_variables
from optimizacion.reporte import pdf_bytes, texto
from optimizacion.simplex import resolver


# ---------------------------------------------------------------- resultado

def estado(res: dict[str, Any]) -> None:
    """Mensaje principal según cómo terminó el método (con su explicación)."""
    if res["status"] == "infeasible":
        st.error("**El problema no tiene solución factible.** Al terminar, una variable artificial sigue "
                 "en la base con valor positivo: no existe ningún punto que cumpla todas las restricciones "
                 "a la vez.", icon="⛔")
    elif res["status"] == "unbounded":
        st.warning("**Solución no acotada:** Z puede mejorar indefinidamente. La variable que debía entrar "
                   "no tiene ninguna restricción que la limite (su columna no tiene valores positivos).", icon="♾️")
    elif res["status"] == "error":
        st.error("No se pudo resolver el problema: se superó el número máximo de iteraciones.")
    else:
        st.success(f"Solución óptima encontrada en {len(res['steps']) - 1} iteraciones.", icon="✅")


def avisos_especiales(res: dict[str, Any]) -> None:
    if res["status"] != "optimal":
        return
    if res["multiple"]:
        alt = res["alt"]
        otro = (f"({', '.join(map(str, alt))})" if isinstance(alt, list) else "una dirección no acotada")
        st.info(f"**Soluciones óptimas múltiples:** Z vale lo mismo en todo el segmento entre "
                f"({', '.join(map(str, res['x']))}) y {otro}. Se detecta porque una variable no básica "
                f"tiene costo reducido 0: puede entrar sin cambiar Z.", icon="🔀")
    if res["degenerate"]:
        st.info("**Solución degenerada:** hay una variable básica con valor 0 (o hubo empate en la razón "
                "mínima). El método puede hacer iteraciones sin mejorar Z; por eso desempata con la regla "
                "de Bland.", icon="⚠️")


def solucion(p: Problema, res: dict[str, Any]) -> None:
    """Valor óptimo, valor de cada variable y holgura o exceso de cada restricción."""
    if res["status"] != "optimal":
        return
    html(f'<div class="z-optimo"><small>{"Máximo" if p.maximize else "Mínimo"} de Z</small><br>'
         f'Z* = {html_fraccion(res["Z"])}{_aprox(res["Z"])}</div>')
    valores = "".join(f'<div class="valor"><b>{nombre_unicode(f"x{j + 1}")}</b> = {html_fraccion(v)}{_aprox(v)}</div>'
                      for j, v in enumerate(res["x"]))
    html(f'<div class="valores">{valores}</div>')

    filas = []
    for i, (tipo, valor) in enumerate(res["holguras"]):
        if valor == 0:
            lectura = '<span class="estado-activa">activa</span> (se cumple justo en el límite)'
        else:
            unidades = "unidad" if valor == 1 else "unidades"
            detalle = "sobra" if tipo == "holgura" else "supera el mínimo en"
            if tipo == "holgura" and valor != 1:
                detalle = "sobran"
            lectura = (f'<span class="estado-libre">no activa</span> '
                       f'({detalle} {html_fraccion(valor)} {unidades})')
        filas.append([f"R{i + 1}", f"{SIMB[p.sense[i]]} {html_fraccion(p.b[i])}", tipo, html_fraccion(valor), lectura])
    html(tabla_simple(["Restricción", "Límite", "Tipo", "Valor", "Lectura"], filas))


def _aprox(valor: Fraction) -> str:
    valor = Fraction(valor)
    return "" if valor.denominator == 1 else f'<span class="aprox">≈ {float(valor):.4g}</span>'


# ---------------------------------------------------------------- gráfico

def metodo_grafico(p: Problema, res: dict[str, Any]) -> None:
    fig, info = grafico(p, res, recorrido=True)
    if fig is None:
        st.info(info["mensaje"] + " Use las pestañas de paso a paso y sensibilidad.")
        return
    if info["mensaje"]:
        st.warning(info["mensaje"])
    html('<p class="leyenda">Mueva el control "Paso" bajo la gráfica para ver cómo cada restricción recorta '
         'la región factible, luego los vértices con su Z, la recta de isoutilidad en el óptimo y, al final, '
         'el <b>recorrido del simplex</b>: las flechas rosadas numeradas muestran por qué vértices pasa el método.</p>')
    estilo_grafico(fig)
    st.plotly_chart(fig, width="stretch", theme=None)

    izquierda, derecha = st.columns([3, 2])
    with izquierda:
        _tabla_recorrido(res, info["recorrido"])
    with derecha:
        if info["vertices"]:
            mejor = set()
            if res["status"] == "optimal":
                mejor = {i for i, (_, _, z) in enumerate(info["vertices"]) if z == res["Z"]}
            filas = [[f"({html_fraccion(x1)}, {html_fraccion(x2)})", html_fraccion(z),
                      "★ óptimo" if i in mejor else ""] for i, (x1, x2, z) in enumerate(info["vertices"])]
            html("<b>Vértices de la región factible</b>" + tabla_simple(["(x₁, x₂)", "Z", ""], filas))


def _tabla_recorrido(res: dict[str, Any], puntos: list[dict[str, Any]]) -> None:
    """Tabla del recorrido: punto de cada iteración, su Z y qué cambió en la base."""
    filas = []
    for punto, paso in zip(puntos, res["steps"]):
        if paso["enter"] is None:
            cambio = "se detiene"
        elif paso["leave"] is None:
            cambio = f"entra {nombre_unicode(res['names'][paso['enter']])}: no acotado"
        else:
            cambio = (f"entra {nombre_unicode(res['names'][paso['enter']])}, "
                      f"sale {nombre_unicode(res['names'][paso['basis'][paso['leave']]])}")
        lugar = "sí" if punto["factible"] else "no (artificial > 0)"
        filas.append([str(punto["k"]), f"({html_fraccion(punto['x1'])}, {html_fraccion(punto['x2'])})",
                      html_fraccion(punto["z"]), lugar, cambio])
    repetidos = any(a["x1"] == b["x1"] and a["x2"] == b["x2"] for a, b in zip(puntos, puntos[1:]))
    html("<b>Recorrido del simplex</b>"
         + tabla_simple(["Iter.", "Punto", "Z", "¿En la región?", "Qué pasa"], filas)
         + '<p class="leyenda">La Gran M y el simplex revisado recorren exactamente estos mismos puntos: usan las '
           'mismas reglas y solo cambia cómo hacen las cuentas. Cada iteración salta a un vértice vecino que '
           'mejora Z (o lo mantiene igual).'
         + (" Los puntos fuera de la región aparecen mientras quedan artificiales positivas: el método todavía "
            "está buscando un punto factible." if not all(q["factible"] for q in puntos) else "")
         + (" Cuando dos iteraciones seguidas dan el mismo punto, el paso fue <b>degenerado</b>: cambió la base "
            "pero no el vértice." if repetidos else "")
         + "</p>")


# ---------------------------------------------------------------- sensibilidad

def _rango(rango, nombre: str) -> str:
    menor, mayor = rango
    izquierda = "−∞" if menor is None else html_fraccion(menor)
    derecha = "+∞" if mayor is None else html_fraccion(mayor)
    return f"{izquierda} ≤ {nombre} ≤ {derecha}"


def _dentro(valor: Fraction, rango) -> bool:
    return (rango[0] is None or valor >= rango[0]) and (rango[1] is None or valor <= rango[1])


def sensibilidad(p: Problema, res: dict[str, Any], sens: Optional[dict[str, Any]]) -> None:
    """Tablas de precios sombra y costos reducidos, con rangos e interpretación, y un simulador."""
    if sens is None:
        st.info("El análisis de sensibilidad solo está disponible cuando hay solución óptima.")
        return

    with pod("sens_b"):
        titulo_pod("Precios sombra y rango de los lados derechos",
                   "¿Cuánto cambia Z si cambia el recurso?")
        filas = []
        for i, y in enumerate(sens["sombra"]):
            if y == 0:
                lectura = "Recurso no escaso: aumentarlo no cambia Z."
            else:
                lectura = (f"Por cada unidad más de b{subindice(i + 1)} (dentro del rango), Z "
                           f"{'aumenta' if y > 0 else 'disminuye'} {html_fraccion(abs(y))}.")
            filas.append([f"R{i + 1}", f"<b>{html_fraccion(y)}</b>", html_fraccion(p.b[i]),
                          _rango(sens["rango_b"][i], f"b{subindice(i + 1)}"), lectura])
        html(tabla_simple(["Restricción", "Precio sombra", "b actual", "Rango de b", "Interpretación"], filas))

    with pod("sens_c"):
        titulo_pod("Costos reducidos y rango de los coeficientes de Z",
                   "¿Cuánto puede cambiar c sin que cambie la solución?")
        filas = []
        for j, reducido in enumerate(sens["costos"]):
            if sens["basica"][j]:
                lectura = "Básica: está en la solución, su costo reducido es 0."
            elif reducido == 0:
                lectura = "No básica con costo reducido 0: hay óptimos alternativos."
            else:
                lectura = f"Producir una unidad de x{subindice(j + 1)} empeoraría Z en {html_fraccion(abs(reducido))}."
            filas.append([nombre_unicode(f"x{j + 1}"), html_fraccion(p.c[j]), f"<b>{html_fraccion(reducido)}</b>",
                          _rango(sens["rango_c"][j], f"c{subindice(j + 1)}"), lectura])
        html(tabla_simple(["Variable", "c actual", "Costo reducido", "Rango de c", "Interpretación"], filas))

    with pod("sens_sim"):
        titulo_pod("Pruebe un cambio", "Simulador de lado derecho")
        _simulador(p, res, sens)


def _simulador(p: Problema, res: dict[str, Any], sens: dict[str, Any]) -> None:
    """Cambia un b_i: dentro del rango usa el precio sombra; fuera, vuelve a resolver."""
    # Las keys dependen del problema: si no, Streamlit conservaría los valores de un problema anterior.
    firma = hashlib.md5(json.dumps(p.to_dict()).encode()).hexdigest()[:10]
    izquierda, derecha = st.columns([1, 2])
    with izquierda:
        i = st.selectbox("Restricción", range(p.m), format_func=lambda k: f"R{k + 1}", key=f"sim_fila_{firma}")
        nuevo = st.number_input(f"Nuevo lado derecho de R{i + 1}", value=float(p.b[i]), key=f"sim_b_{i}_{firma}")
    nuevo_b = Fraction(str(nuevo)).limit_denominator(10_000)
    delta = nuevo_b - p.b[i]
    with derecha:
        if _dentro(nuevo_b, sens["rango_b"][i]):
            z_nuevo = res["Z"] + sens["sombra"][i] * delta
            tarjeta("optimo", "Dentro del rango: la base óptima no cambia",
                    f"<p>Z nuevo = Z + (precio sombra)·Δb = {html_fraccion(res['Z'])} + "
                    f"({html_fraccion(sens['sombra'][i])})·({html_fraccion(delta)}) = "
                    f"<b>{html_fraccion(z_nuevo)}</b></p>")
        else:
            b2 = p.b[:]
            b2[i] = nuevo_b
            otro, _ = construir(p.maximize, p.c, p.A, p.sense, b2)
            nuevo_res = resolver(otro)
            detalle = (f"Al resolver de nuevo, Z = <b>{html_fraccion(nuevo_res['Z'])}</b>."
                       if nuevo_res["status"] == "optimal" else "Al resolver de nuevo, el problema deja de tener óptimo.")
            tarjeta("alerta", "Fuera del rango: cambia la base óptima",
                    f"<p>El precio sombra ya no sirve para predecir Z. {detalle}</p>")


# ---------------------------------------------------------------- comparación

def comparacion(p: Problema, gran_m: dict[str, Any], revisado: dict[str, Any]) -> None:
    """Muestra que los dos métodos son el mismo simplex y en qué se diferencia su trabajo."""
    datos = comparar(p, gran_m, revisado)
    (st.success if datos["mismo_camino"] else st.warning)(datos["conclusion"])
    _trabajo_por_iteracion(*datos["trabajo"])
    _crecimiento()
    _misma_iteracion(p, gran_m, revisado)

    st.markdown("##### Recorrido de los dos métodos")
    filas = [[str(f["k"]), _nombre(f["gm_entra"]), _nombre(f["gm_sale"]), html_valor(f["gm_z"]),
              _nombre(f["rv_entra"]), _nombre(f["rv_sale"]), html_valor(f["rv_z"]),
              "✔ misma base" if f["misma_base"] else "✘"] for f in datos["filas"]]
    html(tabla_simple(["Iter.", "Gran M: entra", "sale", "Z", "Revisado: entra", "sale", "Z", ""], filas)
         + '<p class="leyenda">Las dos columnas coinciden en todas las iteraciones porque los dos métodos usan las '
           'mismas reglas para decidir qué entra y qué sale.</p>')


def _trabajo_por_iteracion(tablero: Trabajo, revisado: Trabajo) -> None:
    """Barras con los números que calcula cada método en una iteración de este problema."""
    porcentaje = round(100 * revisado.numeros / tablero.numeros)
    html('<h5 class="subtitulo">Trabajo en cada iteración de este problema</h5><div class="trabajo">'
         f'<div class="trabajo-item"><b>Gran M (tablero)</b><span class="detalle">Recalcula las '
         f'{tablero.columnas} columnas completas, el lado derecho y la fila Z.</span>'
         f'<div class="trabajo-barra"><span class="tablero" style="width:100%"></span></div>'
         f'<span class="cifra">{tablero.numeros}</span> números por iteración</div>'
         f'<div class="trabajo-item"><b>Simplex revisado</b><span class="detalle">Calcula π, los costos '
         f'reducidos y <b>una sola columna</b>, la de la variable que entra, y actualiza B⁻¹.</span>'
         f'<div class="trabajo-barra"><span class="revisado" style="width:{porcentaje}%"></span></div>'
         f'<span class="cifra">{revisado.numeros}</span> números por iteración</div></div>')


def _crecimiento() -> None:
    """Cómo cambia la diferencia de trabajo cuando el problema crece."""
    filas = [[str(f["m"]), str(f["columnas"]), f"{f['tablero']:,}".replace(",", "."),
              f"{f['revisado']:,}".replace(",", "."), f"<b>{f['veces']:.0f} veces menos</b>"]
             for f in proyeccion()]
    html('<h5 class="subtitulo">¿Y si el problema fuera más grande?</h5>'
         + tabla_simple(["Restricciones", "Columnas", "Tablero", "Revisado", "El revisado calcula"], filas,
                        numerica=True)
         + '<p class="leyenda">Números calculados en cada iteración. Con pocas variables la diferencia es pequeña, '
           'pero cuando hay muchas más variables que restricciones, como en los problemas reales, el revisado hace '
           'decenas de veces menos cuentas. Por eso es el que usan los programas de optimización.</p>')


def _misma_iteracion(p: Problema, gran_m: dict[str, Any], revisado: dict[str, Any]) -> None:
    """Una iteración elegida, guardada por cada método: el tablero completo frente a B⁻¹, x_B y π."""
    st.markdown("##### La misma iteración en las dos formas")
    total = min(len(gran_m["steps"]), len(revisado["steps"]))
    firma = hashlib.md5(json.dumps(p.to_dict()).encode()).hexdigest()[:10]
    k = st.slider("Iteración a comparar", 0, total - 1, key=f"cmp_k_{firma}") if total > 1 else 0
    paso_gm, paso_rv = gran_m["steps"][k], revisado["steps"][k]
    columnas_binv = gran_m["init_basis"]
    nombres_binv = ", ".join(nombre_unicode(gran_m["names"][j]) for j in columnas_binv)

    tablero, matrices = st.columns([3, 2])
    with tablero:
        html("<p><b>Gran M:</b> guarda el tablero completo.</p>"
             + tablero_html(gran_m, paso_gm, columnas_binv=columnas_binv))
    with matrices:
        html("<p><b>Simplex revisado:</b> solo guarda B⁻¹ y x<sub>B</sub>; π lo calcula con ellos.</p>")
        st.latex(f"B^{{-1}} = {latex_matriz(paso_rv['B_inv'])}")
        st.latex(f"x_B = {latex_vector_columna(paso_rv['xB'])}")
        st.latex(f"\\pi = {latex_vector_fila(paso_rv['pi'])}")
    html(f'<p class="leyenda">Las columnas de la base inicial ({nombres_binv}), con borde punteado en el tablero, '
         'son exactamente B⁻¹. El revisado guarda solo esa parte y, a partir de ella, calcula lo que necesita en '
         'cada paso: la misma información, sin recalcular el resto del tablero.</p>')


def _nombre(nombre: str) -> str:
    return nombre if nombre == "—" else nombre_unicode(nombre)



# ---------------------------------------------------------------- exportar

def exportar(p: Problema, res: dict[str, Any], sens: Optional[dict[str, Any]]) -> None:
    izquierda, derecha = st.columns(2)
    with izquierda:
        st.download_button(f"Descargar paso a paso en PDF ({res['metodo']})", pdf_bytes(texto(p, res, sens)),
                           "paso_a_paso.pdf", "application/pdf", width="stretch")
    with derecha:
        st.download_button("Guardar el problema (JSON)", json.dumps(p.to_dict(), indent=1), "problema.json",
                           "application/json", width="stretch")


# ---------------------------------------------------------------- ejemplos con historia

def caso_cabecera(titulo: str, subtitulo: str) -> None:
    """Encabezado del reto de historia con aspecto de caso de estudio."""
    html(f'<div class="caso-cabecera"><span class="caso-etiqueta">Caso de estudio</span>'
         f'<span class="caso-titulo">{escape(titulo)}</span><span class="sub">{escape(subtitulo)}</span></div>')


def reto_progreso(elegidas: int, total: int, modelo_escrito: bool, revision: Optional[Revision]) -> None:
    """Pasos del reto y barra de avance antes de desbloquear la solución.

    El avance promedia tres partes: variables definidas, modelo escrito y
    puntos correctos de la última comprobación.
    """
    if revision is None:
        correctos, revisados = 0, 0
    else:
        niveles = [nivel for nivel, _ in revision.observaciones if nivel in (OK, ERROR)]
        correctos, revisados = niveles.count(OK), len(niveles)
    partes = [elegidas / total if total else 0, 1.0 if modelo_escrito else 0.0,
              correctos / revisados if revisados else 0.0]
    porcentaje = round(100 * sum(partes) / len(partes))

    def paso(titulo: str, detalle: str, avance: float) -> str:
        estado = "hecho" if avance >= 1 else ("parcial" if avance > 0 else "")
        marca = "✓ " if avance >= 1 else ""
        return f'<div class="reto-paso {estado}"><b>{marca}{titulo}</b>{detalle}</div>'

    comprobacion = "Pendiente" if revision is None else f"{correctos} de {revisados} puntos bien"
    html('<div class="reto-pasos">'
         + paso("1 · Variables", f"{elegidas} de {total} definidas", partes[0])
         + paso("2 · Modelo", "Objetivo y restricciones escritos" if modelo_escrito else "Falta escribirlo", partes[1])
         + paso("3 · Comprobación", comprobacion, partes[2])
         + f'</div><div class="reto-barra"><span style="width:{porcentaje}%"></span></div>'
         + f'<p class="reto-pie">Avance del reto: <b>{porcentaje}%</b>. La solución se desbloquea cuando el '
           'planteamiento sea correcto.</p>')


def historia_narracion(historia: Historia) -> None:
    html(f'<div class="historia">{escape(historia.situacion)}</div>')


def reto_instrucciones(historia: Historia, n: int, version: int) -> None:
    """Paso 1 del reto (qué representa cada variable) e indicación del paso 2."""
    html("<p><b>Reto:</b> plantee usted el modelo a partir del enunciado. La solución se mostrará cuando el "
         "planteamiento sea correcto, o si decide ver la respuesta.</p>"
         "<p><b>Paso 1 · ¿Qué se decide?</b> Diga qué representa cada variable. Si necesita más o menos "
         "variables, cambie <i>Variables (n)</i> en la tabla de abajo.</p>")
    opciones = opciones_de_variables(historia)
    columnas = st.columns(min(n, 3))
    for j in range(n):
        columnas[j % len(columnas)].selectbox(f"x{subindice(j + 1)} representa…", opciones, index=None,
                                              placeholder="Elija qué representa", key=f"sig_{version}_{j}")
    html("<p><b>Paso 2 · ¿Qué se busca y qué lo limita?</b> En el recuadro <i>Problema</i> de abajo, escriba "
         "si se maximiza o se minimiza, la función objetivo y una restricción por cada condición del enunciado. "
         "Cuando termine, pulse <i>Comprobar y resolver</i>, debajo del recuadro.</p>")


def reto_revision(revision: Optional[Revision]) -> None:
    """Resultado de comprobar el planteamiento: qué está bien y qué hay que revisar, con pistas."""
    if revision is None:
        return
    malas = sum(nivel == ERROR for nivel, _ in revision.observaciones)
    st.warning(f"Su planteamiento tiene {malas} {'punto' if malas == 1 else 'puntos'} por revisar. "
               "Lea las pistas, corrija y vuelva a comprobar.")
    items = []
    for nivel, mensaje in revision.observaciones:
        clase, simbolo = _ESTILO_REVISION.get(nivel, ("rev-nota", "ℹ"))
        items.append(f'<li class="{clase}">{simbolo} {escape(mensaje)}</li>')
    html(f'<ul class="revision">{"".join(items)}</ul>')


_ESTILO_REVISION = {OK: ("rev-ok", "✔"), ERROR: ("rev-mal", "✘")}


def reto_cierre(historia: Historia, resuelto: bool, intento: Optional[str]) -> None:
    """Después del reto: felicitación o comparación con el intento, y el planteamiento explicado."""
    if resuelto:
        st.success("¡Planteamiento correcto! El modelo quedó cargado y abajo está la solución.", icon="✅")
    else:
        st.info("Este es el planteamiento de la historia. Compárelo con su intento para ver qué cambió.")
        if intento:
            suyo, correcto = st.columns(2)
            suyo.markdown("**Su intento**")
            suyo.code(intento, language=None)
            correcto.markdown("**Planteamiento correcto**")
            correcto.code(a_texto(historia.problema), language=None)
    with st.expander("Cómo se pasa del enunciado al modelo", expanded=not resuelto):
        _explicacion_planteamiento(historia)


def _explicacion_planteamiento(historia: Historia) -> None:
    p, _ = desde_dict(historia.problema)
    nombres = [f"x{j + 1}" for j in range(p.n)]
    decisiones = "".join(f"<li><b>{nombre_unicode(n)}</b> = {escape(v.significado)}</li>"
                         for n, v in zip(nombres, historia.variables))
    html(f"<p><b>1. ¿Qué se decide?</b> Las variables de decisión:</p><ul>{decisiones}</ul>"
         f"<p><b>2. ¿Qué se busca?</b> {escape(historia.objetivo).capitalize()}:</p>")
    operador = r"\max" if p.maximize else r"\min"
    st.latex(f"{operador}\\; Z = {latex_expresion(p.c, nombres)}")
    filas = [[escape(r.enunciado), f"{expresion_lineal(fila, [nombre_unicode(n) for n in nombres])} "
                                   f"{SIMB[s]} {html_fraccion(b)}"]
             for r, fila, s, b in zip(historia.restricciones, p.A, p.sense, p.b)]
    html("<p><b>3. ¿Qué lo limita?</b> Cada condición del enunciado se vuelve una restricción:</p>"
         + tabla_simple(["En palabras", "En el modelo"], filas)
         + '<p class="leyenda">Además, ninguna cantidad puede ser negativa: todas las variables son ≥ 0.</p>')


def historia_lectura(historia: Historia, res: dict[str, Any], sens: Optional[dict[str, Any]]) -> None:
    """La solución óptima traducida otra vez a la situación de la historia."""
    frases = interpretar_historia(historia, res, sens)
    if frases:
        html("<ul>" + "".join(f"<li>{escape(f)}</li>" for f in frases) + "</ul>")
    else:
        st.info("Este problema no tiene una solución óptima que interpretar.")
