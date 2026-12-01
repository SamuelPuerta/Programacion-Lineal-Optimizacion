"""Funciones para mostrar expresiones lineales y valores como texto."""
from __future__ import annotations

from fractions import Fraction
from typing import Iterable, Sequence


def _termino(coef: Fraction, nombre: str, es_primero: bool) -> str:
    if coef == 0:
        return ""
    magnitud = abs(coef)
    if magnitud == 1:
        cuerpo = nombre
    elif magnitud.denominator == 1:
        cuerpo = f"{magnitud}{nombre}"
    else:
        cuerpo = f"({magnitud}){nombre}"
    if es_primero:
        return ("-" if coef < 0 else "") + cuerpo
    return (" - " if coef < 0 else " + ") + cuerpo


def expresion_lineal(coeficientes: Iterable[Fraction], nombres: Sequence[str]) -> str:
    """Escribe una combinación lineal legible, p. ej. ``2x1 - x2 + (1/2)s1``.

    Omite los términos con coeficiente 0 y devuelve "0" si no queda ninguno.
    """
    texto = ""
    for coef, nombre in zip(coeficientes, nombres):
        texto += _termino(Fraction(coef), nombre, texto == "")
    return texto or "0"


def decimal_corto(valor: Fraction) -> str:
    """Entero tal cual; fracción como decimal de 3 cifras (para etiquetas de gráficas)."""
    return str(valor) if valor.denominator == 1 else f"{float(valor):.3g}"


def agrupado(valor) -> str:
    """Texto del valor, entre paréntesis si es fracción o lleva M (evita leer mal "1 / 5/3")."""
    texto = str(valor)
    return f"({texto})" if ("/" in texto or " " in texto) else texto
