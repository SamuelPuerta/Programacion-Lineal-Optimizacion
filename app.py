"""Interfaz Streamlit. Solo organiza la página: los cálculos están en los demás módulos."""
import hashlib
import json

import pandas as pd
import streamlit as st

from ejemplos import EJEMPLOS
from entrada_texto import ErrorDeLectura, a_texto, interpretar
from forma_estandar import construir_forma_estandar
from historias import HISTORIAS, Historia
from interfaz import paso_a_paso, secciones
from interfaz.componentes import html, pod, titulo_pod
from interfaz.estilos import CLARO, OSCURO, aplicar_estilos
from modelo import SIMB, construir, desde_dict
from sensibilidad import sensibilidad
from simplex import resolver
from simplex_revisado import resolver_revisado

st.set_page_config(page_title="Programación Lineal paso a paso", page_icon="∑", layout="wide")
ss = st.session_state

GRAN_M, REVISADO = "Gran M (tablero)", "Simplex revisado"
DIRECTA, PASO_A_PASO = "Solución directa", "Paso a paso"


def nombres_x(n: int) -> list[str]:
    return [f"x{j + 1}" for j in range(n)]


def cargar(datos: dict) -> None:
    """Pone un problema en los editores; cambiar `ver` obliga a redibujarlos."""
    n, m = len(datos["c"]), len(datos["b"])
    ss.n, ss.m, ss.opt = n, m, "Max" if datos["max"] else "Min"
    ss.obj = pd.DataFrame([[str(v) for v in datos["c"]]], columns=nombres_x(n))
    ss.cons = pd.DataFrame([[*map(str, datos["A"][i]), SIMB[datos["sense"][i]], str(datos["b"][i])] for i in range(m)],
                           columns=nombres_x(n) + ["Sentido", "LD"])
    ss.ver = ss.get("ver", 0) + 1
    ss.historia = None


def al_elegir_ejemplo() -> None:
    cargar(EJEMPLOS[ss.sel_ej])


def al_elegir_historia() -> None:
    cargar(HISTORIAS[ss.sel_hist].problema)
    ss.historia = ss.sel_hist


def historia_vigente(problema) -> Historia | None:
    """La historia cargada, solo si el problema no se ha modificado desde que se cargó."""
    historia = HISTORIAS.get(ss.get("historia"))
    if historia is None or desde_dict(historia.problema)[0].to_dict() != problema.to_dict():
        return None
    return historia


def al_cargar_archivo() -> None:
    archivo = ss.get("upl")
    if archivo is None:
        return
    try:
        problema, errores = desde_dict(json.load(archivo))
    except (json.JSONDecodeError, UnicodeDecodeError):
        problema, errores = None, ["El archivo no es un JSON válido."]
    ss.err_carga = errores or None
    if not errores:
        cargar(problema.to_dict())


def al_interpretar_texto(clave: str) -> None:
    try:
        datos = interpretar(ss.get(clave, ""))
        problema, errores = desde_dict(datos)
    except ErrorDeLectura as error:
        problema, errores = None, [str(error)]
    ss.err_texto = errores or None
    if not errores:
        cargar(problema.to_dict())


def al_cambiar_tema() -> None:
    # El tema queda en la URL (?tema=oscuro) para que se conserve al recargar la página.
    st.query_params["tema"] = ss.tema


if "n" not in ss:
    cargar(EJEMPLOS[next(iter(EJEMPLOS))])
if "tema" not in ss:
    ss.tema = OSCURO if st.query_params.get("tema") == OSCURO else CLARO

# ---------------------------------------------------------------- encabezado y barra lateral

titulo, selector_tema = st.columns([5, 1.4], vertical_alignment="center")
with titulo:
    html('<div class="encabezado"><div class="logo">∑</div><div><h1>Programación lineal paso a paso</h1>'
         '<p>Escriba un problema y vea cómo lo resuelven la Gran M y el simplex revisado, con fracciones exactas.</p>'
         '</div></div>')
with selector_tema:
    st.segmented_control("Tema", [CLARO, OSCURO], required=True, key="tema", on_change=al_cambiar_tema,
                         format_func=lambda tema: "☀️ Claro" if tema == CLARO else "🌙 Oscuro",
                         label_visibility="collapsed", width="stretch")
aplicar_estilos()

with st.sidebar:
    st.header("Cargar problema")
    st.selectbox("Ejemplos del enunciado", list(EJEMPLOS), key="sel_ej")
    st.button("Cargar ejemplo", on_click=al_elegir_ejemplo, key="btn_ej", width="stretch")
    st.selectbox("Ejemplos con historia", list(HISTORIAS), key="sel_hist",
                 help="Situaciones reales contadas en palabras, para practicar cómo se plantea el modelo.")
    st.button("Cargar historia", on_click=al_elegir_historia, key="btn_hist", width="stretch")
    st.file_uploader("Archivo JSON", type="json", key="upl")
    st.button("Cargar archivo", on_click=al_cargar_archivo, key="btn_arch", width="stretch")
    for error in ss.get("err_carga") or []:
        st.error(error)
    st.divider()
    with st.expander("Guía rápida y glosario"):
        st.markdown(
            "1. Escriba el problema o edítelo en la tabla.\n"
            "2. Elija el método y el modo (directa o paso a paso).\n"
            "3. Recorra las pestañas: paso a paso, gráfico, sensibilidad y comparación.\n\n"
            "**Holgura (s):** lo que sobra en una restricción ≤.  \n"
            "**Exceso (e):** lo que se pasa del mínimo en una ≥.  \n"
            "**Artificial (a):** variable ficticia para arrancar; se penaliza con −M.  \n"
            "**Costo reducido (zⱼ − cⱼ):** cuánto empeora Z por unidad de una variable no básica.  \n"
            "**Precio sombra:** cuánto cambia Z si el lado derecho aumenta en 1.")

# ---------------------------------------------------------------- entrada del problema

with pod("entrada"):
    titulo_pod("Problema", "Escríbalo como texto o edítelo en la tabla")
    zona_texto = st.container()

    with st.expander("Editar en tabla · agregar o quitar variables y restricciones", expanded=True):
        c1, c2, c3 = st.columns(3)
        c1.number_input("Variables (n)", 1, 15, key="n")
        c2.number_input("Restricciones (m)", 1, 15, key="m")
        c3.radio("Objetivo", ["Max", "Min"], key="opt", horizontal=True)

        columnas = nombres_x(ss.n)
        ss.obj = ss.obj.reset_index(drop=True).reindex(index=[0], columns=columnas, fill_value="0")
        restricciones = ss.cons.reset_index(drop=True).reindex(index=range(ss.m), columns=columnas + ["Sentido", "LD"],
                                                              fill_value="0")
        restricciones["Sentido"] = restricciones["Sentido"].where(restricciones["Sentido"].isin(["≤", "≥", "="]), "≤")
        restricciones.index = [f"R{i + 1}" for i in range(ss.m)]
        version = f"{ss.get('ver', 0)}_{ss.n}_{ss.m}"
        st.caption("Función objetivo (admite fracciones como 2/5 y decimales con punto o coma)")
        objetivo = st.data_editor(ss.obj, key=f"obj_{version}", hide_index=True)
        st.caption("Restricciones (todas las variables son ≥ 0)")
        restricciones = st.data_editor(
            restricciones, key=f"cons_{version}",
            column_config={"Sentido": st.column_config.SelectboxColumn("Sentido", options=["≤", "≥", "="], required=True)})
        ss.obj, ss.cons = objetivo, restricciones

    pr, errores = construir(ss.opt == "Max", [objetivo.iloc[0][c] for c in columnas],
                            [[restricciones.iloc[i][c] for c in columnas] for i in range(ss.m)],
                            [restricciones.iloc[i]["Sentido"] for i in range(ss.m)],
                            [restricciones.iloc[i]["LD"] for i in range(ss.m)])

    with zona_texto:
        texto_actual = a_texto(pr.to_dict()) if pr else ss.get("ultimo_texto", "")
        ss.ultimo_texto = texto_actual
        clave_texto = "txt_" + hashlib.md5(f"{texto_actual}{ss.get('ver', 0)}".encode()).hexdigest()[:10]
        st.text_area("Problema en texto", value=texto_actual, key=clave_texto, height=130,
                     help="Una restricción por línea (o separadas por ;). Ejemplo: max Z = 3x1 + 5x2, "
                          "x1 <= 4, 2x2 <= 12, 3x1 + 2x2 <= 18")
        st.button("Interpretar y resolver", type="primary", icon="⚡", key="btn_texto",
                  on_click=al_interpretar_texto, args=(clave_texto,))
        for error in ss.get("err_texto") or []:
            st.error(error)

if errores:
    for error in errores:
        st.error(error)
    st.stop()

# ---------------------------------------------------------------- resolución

historia = historia_vigente(pr)
if historia:
    with pod("historia"):
        titulo_pod(f"📖 {historia.titulo}", "Del enunciado al modelo")
        secciones.historia_planteamiento(historia, pr)

with pod("interpretacion"):
    titulo_pod("Interpretación de la entrada", f"{pr.n} variables · {pr.m} restricciones")
    st.latex(paso_a_paso.interpretacion_latex(pr))

control_metodo, control_modo = st.columns(2)
metodo = control_metodo.radio("Método", [GRAN_M, REVISADO], horizontal=True, key="metodo")
modo = control_modo.radio("Modo de solución", [DIRECTA, PASO_A_PASO], horizontal=True, key="modo_sol")

resultado_gran_m, resultado_revisado = resolver(pr), resolver_revisado(pr)
res = resultado_revisado if metodo == REVISADO else resultado_gran_m
sens = sensibilidad(pr, res)

with pod("resultado"):
    titulo_pod("Resultado", res["metodo"])
    secciones.estado(res)
    secciones.solucion(pr, res)
    secciones.avisos_especiales(res)

if historia:
    with pod("lectura"):
        titulo_pod("¿Qué significa la respuesta?", historia.titulo)
        secciones.historia_lectura(historia, res, sens)

pestanas = st.tabs(["🧮 Paso a paso", "📈 Método gráfico", "🎯 Sensibilidad", "⚖️ Comparar métodos", "⬇️ Exportar"])

with pestanas[0]:
    if modo == DIRECTA:
        st.info("Está en **solución directa**: arriba ve solo el resultado. Elija **Paso a paso** para ver la "
                "forma estándar y cada iteración con su justificación.", icon="👆")
    else:
        forma = construir_forma_estandar(pr)
        with pod("forma"):
            titulo_pod("1 · Forma estándar", "Holguras, excesos y artificiales")
            paso_a_paso.forma_estandar(pr, forma)
        with pod("iteraciones"):
            titulo_pod("2 · Iteraciones", res["metodo"])
            firma = hashlib.md5(json.dumps(pr.to_dict()).encode()).hexdigest()[:10]
            paso_a_paso.iteraciones(forma, res, clave=f"{metodo}_{firma}")

with pestanas[1]:
    with pod("grafico"):
        titulo_pod("Método gráfico", "Solo para 2 variables")
        secciones.metodo_grafico(pr, res)

with pestanas[2]:
    secciones.sensibilidad(pr, res, sens)

with pestanas[3]:
    with pod("comparacion"):
        titulo_pod("Gran M vs. simplex revisado", "Mismo problema, mismas reglas")
        secciones.comparacion(pr, resultado_gran_m, resultado_revisado)

with pestanas[4]:
    with pod("exportar"):
        titulo_pod("Exportar")
        secciones.exportar(pr, res, sens)
