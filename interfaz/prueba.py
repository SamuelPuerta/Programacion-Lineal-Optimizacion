"""Modo "Pon a prueba": el estudiante decide qué entra y qué sale antes de ver la respuesta.

Este módulo solo evalúa respuestas y guarda el progreso; la forma de mostrar
el tablero o la base parcial está en `interfaz/paso_a_paso.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import streamlit as st

from optimizacion.formato import agrupado
from interfaz.notacion import nombre_unicode

NINGUNA_ENTRA = "Ninguna: ya no se puede mejorar Z"
NINGUNA_SALE = "Ninguna: no hay razón mínima (no acotado)"

EXPLICACION = """
En este modo la aplicación **no muestra la respuesta de inmediato**. En cada iteración:

1. Se ve el tablero (o, en el simplex revisado, B⁻¹, π y los costos reducidos) **sin resaltar nada**.
2. Usted elige **qué variable entra** a la base y pulsa *Comprobar*. La aplicación le dice si acertó y por qué.
3. Luego se muestra la columna de la variable que entra y usted elige **qué variable sale**, haciendo la prueba de
   la razón mínima por su cuenta.
4. Después se revela la iteración completa, con los resaltados y las tarjetas que justifican cada decisión.

Cada respuesta suma a un contador de aciertos. Si se queda atascado, puede pulsar *Ver la respuesta*. Es la mejor
forma de practicar antes de un examen: primero piensa usted, después compara con el método.
"""

# Etapas de una iteración en el modo prueba.
ELIGE_ENTRA, ELIGE_SALE, REVELADO = "entra", "sale", "revelado"


@dataclass
class Evaluacion:
    """Resultado de comprobar una respuesta: correcta, aceptable (empate) o incorrecta."""

    nivel: str  # "correcta", "empate" o "incorrecta"
    mensaje: str
    elegida: Optional[int] = None  # columna (entra) o fila (sale) que eligió; None si eligió "Ninguna"

    @property
    def cuenta_como_acierto(self) -> bool:
        return self.nivel != "incorrecta"


def _nombre(res: dict[str, Any], columna: int) -> str:
    return nombre_unicode(res["names"][columna])


def opciones_entrada(res: dict[str, Any], paso: dict[str, Any]) -> list[str]:
    no_basicas = [j for j in range(len(res["names"])) if j not in paso["basis"]]
    return [_nombre(res, j) for j in no_basicas] + [NINGUNA_ENTRA]


def opciones_salida(res: dict[str, Any], paso: dict[str, Any]) -> list[str]:
    return [_nombre(res, j) for j in paso["basis"]] + [NINGUNA_SALE]


def evaluar_entrada(res: dict[str, Any], paso: dict[str, Any], opcion: str) -> Evaluacion:
    """Compara la variable elegida para entrar con la que elige el método y explica la diferencia."""
    nombres = [nombre_unicode(n) for n in res["names"]]
    elegida: Optional[int] = None if opcion == NINGUNA_ENTRA else nombres.index(opcion)
    correcta, d = paso["enter"], paso["d"]

    if elegida == correcta:
        if correcta is None:
            return Evaluacion("correcta", "¡Correcto! Ningún costo reducido zj − cj es negativo, así que ninguna "
                                          "variable puede mejorar Z y el método se detiene.")
        return Evaluacion("correcta", f"¡Correcto! {nombres[correcta]} tiene el costo reducido más negativo "
                                      f"({d[correcta]}): es la que más mejora Z por cada unidad.")
    if correcta is None:
        return Evaluacion("incorrecta", f"No. {nombres[elegida]} tiene zj − cj = {d[elegida]}, que no es negativo: "
                                        "hacerla entrar no mejora Z. Como ningún costo reducido es negativo, el "
                                        "método ya terminó.")
    if elegida is None:
        negativos = ", ".join(f"{nombres[j]} ({d[j]})" for j, v in enumerate(d) if v < 0)
        return Evaluacion("incorrecta", f"Todavía no. Hay costos reducidos negativos: {negativos}. Mientras exista "
                                        f"alguno, Z puede mejorar. La que entra es {nombres[correcta]}.")
    if d[elegida] == d[correcta]:
        return Evaluacion("empate", f"Válida: {nombres[elegida]} empata con {nombres[correcta]} en el costo reducido "
                                    f"más negativo ({d[correcta]}). Por convención el método toma la de menor índice, "
                                    f"{nombres[correcta]}, y así seguiremos.")
    if d[elegida] < 0:
        return Evaluacion("incorrecta", f"Casi. {nombres[elegida]} también mejora Z (zj − cj = {d[elegida]}), pero "
                                        f"{nombres[correcta]} lo mejora más ({d[correcta]}). La regla elige el costo "
                                        "reducido más negativo.")
    return Evaluacion("incorrecta", f"No. {nombres[elegida]} tiene zj − cj = {d[elegida]} ≥ 0: hacerla entrar no "
                                    f"mejora Z. La que entra es {nombres[correcta]}, con {d[correcta]}.")


def evaluar_salida(res: dict[str, Any], paso: dict[str, Any], opcion: str) -> Evaluacion:
    """Compara la variable elegida para salir con la prueba de la razón mínima."""
    nombres_base = [_nombre(res, j) for j in paso["basis"]]
    elegida: Optional[int] = None if opcion == NINGUNA_SALE else nombres_base.index(opcion)
    correcta, razones = paso["leave"], paso["ratios"]

    if elegida == correcta:
        if correcta is None:
            return Evaluacion("correcta", "¡Correcto! Ningún coeficiente de la columna que entra es positivo: no hay "
                                          "razón mínima y la variable puede crecer sin límite. El problema es no acotado.")
        return Evaluacion("correcta", f"¡Correcto! {nombres_base[correcta]} tiene la menor razón "
                                      f"({razones[correcta]}): es la primera básica que llega a 0.")
    if correcta is None:
        return Evaluacion("incorrecta", "No. Ningún coeficiente de la columna que entra es positivo, así que no hay "
                                        "razón mínima: nada frena a la variable que entra y el problema es no acotado.")
    if elegida is None:
        return Evaluacion("incorrecta", f"No. Sí hay coeficientes positivos en la columna, así que hay razón mínima. "
                                        f"La menor es {razones[correcta]}, en la fila de {nombres_base[correcta]}.")
    if razones[elegida] is None:
        return Evaluacion("incorrecta", f"No. En la fila de {nombres_base[elegida]} el coeficiente de la columna que "
                                        "entra es ≤ 0: esa fila no participa en la razón mínima. La que sale es "
                                        f"{nombres_base[correcta]}, con razón {razones[correcta]}.")
    if razones[elegida] == razones[correcta]:
        return Evaluacion("empate", f"Válida: {nombres_base[elegida]} empata en la razón mínima "
                                    f"({agrupado(razones[correcta])}). El método desempata con la básica de menor "
                                    f"índice, {nombres_base[correcta]}, y la solución siguiente será degenerada.")
    return Evaluacion("incorrecta", f"No. La razón de {nombres_base[elegida]} es {razones[elegida]}, pero la menor es "
                                    f"{razones[correcta]}, la de {nombres_base[correcta]}. Si saliera "
                                    f"{nombres_base[elegida]}, {nombres_base[correcta]} se volvería negativa.")


# ---------------------------------------------------------------- estado en la sesión

def _clave_paso(clave: str, k: int) -> str:
    return f"pq_{clave}_{k}"


def estado(clave: str, k: int) -> dict[str, Any]:
    """Etapa de la iteración k y las evaluaciones ya hechas."""
    return st.session_state.setdefault(_clave_paso(clave, k), {"etapa": ELIGE_ENTRA, "entra": None, "sale": None})


ACIERTOS, INTENTOS, RACHA, MEJOR_RACHA = range(4)


def puntaje(clave: str) -> list[int]:
    """[aciertos, intentos, racha actual, mejor racha] del problema actual."""
    return st.session_state.setdefault(f"pq_puntaje_{clave}", [0, 0, 0, 0])


def _indice_elegido(res: dict[str, Any], paso: dict[str, Any], opcion: str, que: str) -> Optional[int]:
    """Columna (al elegir qué entra) o fila (al elegir qué sale) que corresponde a la opción."""
    if opcion in (NINGUNA_ENTRA, NINGUNA_SALE):
        return None
    if que == ELIGE_ENTRA:
        return [_nombre(res, j) for j in range(len(res["names"]))].index(opcion)
    return [_nombre(res, j) for j in paso["basis"]].index(opcion)


def marcas(clave: str, k: int) -> tuple[Optional[tuple[int, bool]], Optional[tuple[int, bool]]]:
    """(columna elegida, fila elegida) con su acierto, para marcarlas en el tablero."""
    datos = estado(clave, k)
    def marca(evaluacion: Optional[Evaluacion]):
        if evaluacion is None or evaluacion.elegida is None:
            return None
        return evaluacion.elegida, evaluacion.cuenta_como_acierto
    return marca(datos["entra"]), marca(datos["sale"])


def comprobar(clave: str, k: int, res: dict[str, Any], widget: str, que: str) -> None:
    """Callback del botón Comprobar: evalúa la opción del widget y avanza de etapa."""
    paso = res["steps"][k]
    opcion = st.session_state.get(widget)
    if opcion is None:
        return
    evaluacion = (evaluar_entrada if que == ELIGE_ENTRA else evaluar_salida)(res, paso, opcion)
    evaluacion.elegida = _indice_elegido(res, paso, opcion, que)
    datos = estado(clave, k)
    datos[que] = evaluacion
    marcador = puntaje(clave)
    marcador[INTENTOS] += 1
    if evaluacion.cuenta_como_acierto:
        marcador[ACIERTOS] += 1
        marcador[RACHA] += 1
        marcador[MEJOR_RACHA] = max(marcador[MEJOR_RACHA], marcador[RACHA])
    else:
        marcador[RACHA] = 0
    termina = que == ELIGE_SALE or paso["enter"] is None or paso["leave"] is None
    datos["etapa"] = REVELADO if termina else ELIGE_SALE


def revelar(clave: str, k: int) -> None:
    estado(clave, k)["etapa"] = REVELADO


def reiniciar(clave: str, total: int) -> None:
    for k in range(total):
        st.session_state.pop(_clave_paso(clave, k), None)
    st.session_state[f"pq_puntaje_{clave}"] = [0, 0, 0, 0]


def mostrar_evaluacion(evaluacion: Optional[Evaluacion]) -> None:
    if evaluacion is None:
        return
    if evaluacion.nivel == "correcta":
        st.success(evaluacion.mensaje, icon="✅")
    elif evaluacion.nivel == "empate":
        st.info(evaluacion.mensaje)
    else:
        st.error(evaluacion.mensaje, icon="❌")
