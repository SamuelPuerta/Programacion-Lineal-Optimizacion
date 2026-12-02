"""Tablero simplex y la operación de pivoteo (Gauss-Jordan sobre una columna)."""
from __future__ import annotations

from fractions import Fraction
from typing import TypedDict

from optimizacion.formato import agrupado
from optimizacion.valor_m import ValorM


class Tablero(TypedDict):
    """Estado de un tablero simplex.

    Keys:
        T: Coeficientes de las restricciones (B⁻¹A).
        rhs: Valores de las variables básicas (B⁻¹b).
        d: Costos reducidos zj - cj de cada columna.
        z: Valor de Z' (función objetivo de la maximización).
        basis: Columna básica de cada fila.
    """

    T: list[list[Fraction]]
    rhs: list[Fraction]
    d: list[ValorM]
    z: ValorM
    basis: list[int]


def copiar(tablero: Tablero) -> Tablero:
    return {"T": [fila[:] for fila in tablero["T"]], "rhs": tablero["rhs"][:],
            "d": tablero["d"][:], "z": tablero["z"], "basis": tablero["basis"][:]}


def pivotear(tablero: Tablero, fila: int, columna: int) -> list[str]:
    """Hace entrar `columna` a la base en `fila` (modifica el tablero).

    Returns:
        Las operaciones de fila realizadas, en notación R_i ← ..., para
        mostrarlas en el paso a paso.
    """
    T, rhs = tablero["T"], tablero["rhs"]
    nombres_fila = [f"R{i + 1}" for i in range(len(T))]
    pivote = T[fila][columna]
    operaciones = []

    if pivote != 1:
        operaciones.append(f"{nombres_fila[fila]} ← {nombres_fila[fila]} / {agrupado(pivote)}")
    T[fila] = [v / pivote for v in T[fila]]
    rhs[fila] /= pivote

    for i in range(len(T)):
        factor = T[i][columna]
        if i == fila or factor == 0:
            continue
        T[i] = [v - factor * w for v, w in zip(T[i], T[fila])]
        rhs[i] -= factor * rhs[fila]
        operaciones.append(_operacion(nombres_fila[i], factor, nombres_fila[fila]))

    factor_z = tablero["d"][columna]
    tablero["d"] = [dj - factor_z * T[fila][j] for j, dj in enumerate(tablero["d"])]
    tablero["z"] = tablero["z"] - factor_z * rhs[fila]
    if factor_z != 0:
        operaciones.append(_operacion("Fila Z", factor_z, nombres_fila[fila]))
    tablero["basis"][fila] = columna
    return operaciones


def _operacion(destino: str, factor: ValorM | Fraction, origen: str) -> str:
    """Texto de la operación destino ← destino - factor·origen, con el signo simplificado."""
    factor = ValorM.de(factor)
    signo, magnitud = ("+", -factor) if factor < 0 else ("-", factor)
    texto = agrupado(magnitud)
    multiplicador = "" if texto == "1" else f"{texto}·"
    return f"{destino} ← {destino} {signo} {multiplicador}{origen}"


def valores_basicos(tablero: Tablero, num_columnas: int) -> list[Fraction]:
    """Valor de cada columna: el de su fila si es básica, 0 si no."""
    valores = [Fraction(0)] * num_columnas
    for fila, columna in enumerate(tablero["basis"]):
        valores[columna] = tablero["rhs"][fila]
    return valores
