"""Comparación entre Gran M (tablero) y simplex revisado: mismo camino, distinto trabajo."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from optimizacion.modelo import Problema

# Tamaños de ejemplo (restricciones, columnas) para mostrar cómo crece la diferencia: los problemas reales
# suelen tener muchas más variables que restricciones.
ESCENARIOS = ((5, 20), (20, 500), (50, 5000))


@dataclass(frozen=True)
class Trabajo:
    """Lo que calcula un método en una iteración.

    Attributes:
        columnas: Columnas completas que recalcula.
        numeros: Cantidad de números que calcula.
    """

    columnas: int
    numeros: int


def trabajo_por_iteracion(m: int, columnas: int) -> tuple[Trabajo, Trabajo]:
    """Trabajo de cada método en una iteración, con m restricciones y N columnas en la forma estándar.

    * Tablero: recalcula todas las columnas y el lado derecho en las m filas
      y en la fila Z, es decir (m + 1)(N + 1) números.
    * Revisado: calcula π (m números), los costos reducidos de las N − m no
      básicas, la columna de la variable que entra (m), la nueva B⁻¹ (m²) y
      el nuevo x_B (m), es decir m² + 2m + N números, y una sola columna.

    Returns:
        (trabajo del tablero, trabajo del revisado).
    """
    return Trabajo(columnas, (m + 1) * (columnas + 1)), Trabajo(1, m * m + 2 * m + columnas)


def proyeccion() -> list[dict[str, Any]]:
    """Trabajo por iteración de cada método en problemas cada vez más grandes."""
    filas = []
    for m, columnas in ESCENARIOS:
        tablero, revisado = trabajo_por_iteracion(m, columnas)
        filas.append({"m": m, "columnas": columnas, "tablero": tablero.numeros, "revisado": revisado.numeros,
                      "veces": tablero.numeros / revisado.numeros})
    return filas


def _z_original(p: Problema, z_max) -> Any:
    """Z del problema del usuario: en Min se resolvió Z' = -Z."""
    return z_max if p.maximize else -z_max


def _entrante(res: dict[str, Any], paso) -> str:
    if paso is None or paso["enter"] is None:
        return "—"
    return res["names"][paso["enter"]]


def comparar(p: Problema, gran_m: dict[str, Any], revisado: dict[str, Any]) -> dict[str, Any]:
    """Pone lado a lado los pasos de los dos métodos.

    Returns:
        Diccionario con:
            filas: una por iteración (entrante, saliente y Z de cada método).
            mismo_camino: True si ambos visitan las mismas bases.
            iteraciones: (Gran M, revisado).
            datos_por_iteracion: cuántos números guarda cada método por
                iteración: el tablero completo vs. B⁻¹ y x_B.
            trabajo: (Trabajo del tablero, Trabajo del revisado) por iteración.
            conclusion: resumen en palabras.
    """
    m, columnas = p.m, len(gran_m["names"])
    filas = []
    for k in range(max(len(gran_m["steps"]), len(revisado["steps"]))):
        paso_gm = gran_m["steps"][k] if k < len(gran_m["steps"]) else None
        paso_rv = revisado["steps"][k] if k < len(revisado["steps"]) else None
        filas.append({
            "k": k,
            "gm_entra": _entrante(gran_m, paso_gm),
            "gm_sale": _salida(gran_m, paso_gm),
            "gm_z": None if paso_gm is None else _z_original(p, paso_gm["z"]),
            "rv_entra": _entrante(revisado, paso_rv),
            "rv_sale": _salida(revisado, paso_rv),
            "rv_z": None if paso_rv is None else _z_original(p, paso_rv["z"]),
            "misma_base": paso_gm is not None and paso_rv is not None
                          and paso_gm["basis"] == paso_rv["basis"],
        })

    mismo_camino = all(f["misma_base"] for f in filas) and gran_m["status"] == revisado["status"]
    datos_tablero = (m + 1) * (columnas + 1)
    datos_revisado = m * m + m
    iteraciones = (len(gran_m["steps"]) - 1, len(revisado["steps"]) - 1)
    trabajo = trabajo_por_iteracion(m, columnas)

    if mismo_camino:
        conclusion = (f"Los dos métodos toman las mismas decisiones y pasan por las mismas soluciones "
                      f"({iteraciones[0]} iteraciones): son el mismo simplex. La diferencia está en el trabajo: "
                      f"en cada iteración el tablero recalcula sus {columnas} columnas, mientras que el revisado "
                      f"calcula una sola, la de la variable que entra.")
    else:
        conclusion = "Los métodos tomaron caminos distintos; revise los pasos de cada uno."
    return {"filas": filas, "mismo_camino": mismo_camino, "iteraciones": iteraciones,
            "datos_por_iteracion": (datos_tablero, datos_revisado), "trabajo": trabajo,
            "conclusion": conclusion}


def _salida(res: dict[str, Any], paso) -> str:
    if paso is None or paso["leave"] is None:
        return "—"
    return res["names"][paso["basis"][paso["leave"]]]
