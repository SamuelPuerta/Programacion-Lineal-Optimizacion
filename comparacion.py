"""Comparación iteración por iteración entre Gran M (tablero) y simplex revisado."""
from __future__ import annotations

from typing import Any

from modelo import Problema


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

    if mismo_camino:
        conclusion = (f"Los dos métodos recorren exactamente las mismas soluciones básicas "
                      f"({iteraciones[0]} iteraciones) y llegan al mismo resultado: aplican las mismas "
                      f"reglas de entrada y salida, solo cambia cómo se hacen las cuentas. "
                      f"El tablero actualiza {datos_tablero} números por iteración; el revisado solo "
                      f"guarda B⁻¹ y x_B ({datos_revisado} números) y calcula la columna que necesita.")
    else:
        conclusion = "Los métodos tomaron caminos distintos; revise los pasos de cada uno."
    return {"filas": filas, "mismo_camino": mismo_camino, "iteraciones": iteraciones,
            "datos_por_iteracion": (datos_tablero, datos_revisado), "conclusion": conclusion}


def _salida(res: dict[str, Any], paso) -> str:
    if paso is None or paso["leave"] is None:
        return "—"
    return res["names"][paso["basis"][paso["leave"]]]
