"""Modelo del problema, validación de la entrada y (de)serialización JSON."""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Optional, Sequence

SENT = {"≤": "<=", "≥": ">=", "=": "=", "<=": "<=", ">=": ">="}
SIMB = {"<=": "≤", ">=": "≥", "=": "="}
MAX_DIM = 15


class Problema:
    """Problema de programación lineal ya validado (todas las variables ≥ 0).

    Attributes:
        maximize: True para Max, False para Min.
        c: Coeficientes de la función objetivo.
        A: Matriz de coeficientes, una lista por restricción.
        sense: Sentido de cada restricción: "<=", ">=" o "=".
        b: Lados derechos (pueden ser negativos).
    """

    def __init__(self, maximize: bool, c: list[Fraction], A: list[list[Fraction]],
                 sense: list[str], b: list[Fraction]) -> None:
        self.maximize, self.c, self.A, self.sense, self.b = maximize, c, A, sense, b

    @property
    def n(self) -> int:
        return len(self.c)

    @property
    def m(self) -> int:
        return len(self.b)

    def to_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON (los números van como texto para no perder fracciones)."""
        return {"max": self.maximize, "c": [str(v) for v in self.c],
                "A": [[str(v) for v in fila] for fila in self.A],
                "sense": list(self.sense), "b": [str(v) for v in self.b]}


def _numero(valor: Any, donde: str, errores: list[str]) -> Fraction:
    """Convierte a fracción exacta; si no se puede, anota el error y devuelve 0."""
    texto = "" if valor is None else str(valor).strip()
    if texto == "" or texto.lower() == "nan":
        errores.append(f"Campo vacío: {donde}.")
        return Fraction(0)
    try:
        return Fraction(texto.replace(",", "."))
    except (ValueError, ZeroDivisionError):
        errores.append(f"Valor no numérico en {donde}: '{valor}'.")
        return Fraction(0)


def construir(maximize: bool, c: Sequence[Any], A: Sequence[Sequence[Any]],
              sent: Sequence[Any], b: Sequence[Any]) -> tuple[Optional[Problema], list[str]]:
    """Valida la entrada del usuario y arma el Problema.

    Acepta enteros, decimales con punto o coma y fracciones ("2/5").

    Returns:
        (Problema, []) si todo es válido, o (None, errores) con mensajes
        pensados para mostrarse directamente al usuario.
    """
    n, m = len(c), len(b)
    if n < 1 or m < 1:
        return None, ["Debe haber al menos 1 variable y 1 restricción."]
    if n > MAX_DIM or m > MAX_DIM:
        return None, [f"Máximo {MAX_DIM} variables y {MAX_DIM} restricciones."]
    if len(A) != m or len(sent) != m or any(len(fila) != n for fila in A):
        return None, ["Dimensiones inconsistentes: cada restricción debe tener "
                      f"{n} coeficientes y exactamente un signo y un lado derecho."]

    errores: list[str] = []
    coef_objetivo = [_numero(v, f"coeficiente de x{j + 1} en la función objetivo", errores)
                     for j, v in enumerate(c)]
    matriz = [[_numero(v, f"restricción R{i + 1}, coeficiente de x{j + 1}", errores) for j, v in enumerate(fila)]
              for i, fila in enumerate(A)]
    lados_derechos = [_numero(v, f"lado derecho de R{i + 1}", errores) for i, v in enumerate(b)]
    sentidos = []
    for i, signo in enumerate(sent):
        signo = str(signo).strip()
        if signo not in SENT:
            errores.append(f"Signo inválido o vacío en R{i + 1} (use ≤, ≥ o =).")
            sentidos.append("<=")
        else:
            sentidos.append(SENT[signo])
    if errores:
        return None, errores
    return Problema(bool(maximize), coef_objetivo, matriz, sentidos, lados_derechos), []


def desde_dict(datos: dict[str, Any]) -> tuple[Optional[Problema], list[str]]:
    """Arma el problema desde un diccionario como el que produce `Problema.to_dict`."""
    try:
        return construir(bool(datos["max"]), datos["c"], datos["A"], datos["sense"], datos["b"])
    except (KeyError, TypeError):
        return None, ["El archivo no tiene el formato esperado (max, c, A, sense, b)."]
