"""Lectura de un problema escrito en texto libre, por ejemplo:

    max Z = 50x1 + 80x2
    2x1 + x2 <= 100; x1 + 3x2 <= 90; x2 <= 40

Las restricciones se separan con salto de línea, punto y coma o coma seguida
de espacio. "s.a.", "sujeto a" y la no negatividad (x1, x2 >= 0) se ignoran.
"""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Any

from optimizacion.modelo import SIMB

_SUBINDICES = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_OPERADORES = {"<=": "<=", "=<": "<=", "≤": "<=", "<": "<=", ">=": ">=", "=>": ">=", "≥": ">=", ">": ">=", "=": "="}
_RE_OPERADOR = re.compile(r"<=|=<|>=|=>|≤|≥|<|>|=")
_RE_NUMERO = r"\d+(?:[.,]\d+)?(?:/\d+)?"
_RE_TERMINO = re.compile(rf"([+-])?\s*({_RE_NUMERO})?\s*\*?\s*x_?(\d+)")
_RE_OBJETIVO = re.compile(r"^\s*(max|maximizar|maximize|min|minimizar|minimize)\b\s*(?:z\s*=)?", re.IGNORECASE)
_RE_SUJETO_A = re.compile(r"\b(s\.?\s*a\.?|sujeto\s+a|subject\s+to|s\.?\s*t\.?)(?=\s|:|$)", re.IGNORECASE)


class ErrorDeLectura(ValueError):
    """El texto no se pudo interpretar; el mensaje está pensado para el usuario."""


def _numero(texto: str) -> Fraction:
    return Fraction(texto.replace(",", "."))


def _expresion(texto: str, donde: str) -> dict[int, Fraction]:
    """Coeficientes {índice de variable: valor} de una expresión como '2x1 - x2'."""
    coeficientes: dict[int, Fraction] = {}
    texto = texto.strip()
    posicion = 0
    for termino in _RE_TERMINO.finditer(texto):
        sobrante = texto[posicion:termino.start()].strip()
        if sobrante:
            raise ErrorDeLectura(f"No entiendo «{sobrante}» en {donde}.")
        signo, numero, indice = termino.groups()
        if signo is None and termino.start() > 0:
            raise ErrorDeLectura(f"Falta un + o − antes de «{termino.group().strip()}» en {donde}.")
        valor = _numero(numero) if numero else Fraction(1)
        j = int(indice)
        if j < 1:
            raise ErrorDeLectura(f"Las variables empiezan en x1 ({donde}).")
        coeficientes[j] = coeficientes.get(j, Fraction(0)) + (-valor if signo == "-" else valor)
        posicion = termino.end()
    if texto[posicion:].strip():
        raise ErrorDeLectura(f"No entiendo «{texto[posicion:].strip()}» en {donde}.")
    if not coeficientes:
        raise ErrorDeLectura(f"No encontré variables (x1, x2, ...) en {donde}.")
    return coeficientes


def _es_no_negatividad(pedazo: str) -> bool:
    return bool(re.fullmatch(r"\s*x_?\d+(\s*,\s*x_?\d+)*\s*(>=|≥|=>)\s*0\s*", pedazo)) or \
        bool(re.fullmatch(r"\s*x_?\d+\s*", pedazo))


def interpretar(texto: str) -> dict[str, Any]:
    """Convierte el texto en el diccionario que entiende `modelo.desde_dict`.

    Raises:
        ErrorDeLectura: con un mensaje que indica qué parte no se entendió.
    """
    texto = texto.translate(_SUBINDICES).replace("−", "-").replace("·", "*")
    objetivo = _RE_OBJETIVO.match(texto)
    if not objetivo:
        raise ErrorDeLectura("Empiece con «max» o «min», por ejemplo: max Z = 3x1 + 2x2")
    maximizar = objetivo.group(1).lower().startswith("max")
    resto = _RE_SUJETO_A.sub(";", texto[objetivo.end():])

    pedazos = [p.strip() for p in re.split(r"[;\n]|,\s+", resto) if p.strip()]
    if not pedazos:
        raise ErrorDeLectura("Falta la función objetivo.")
    funcion = _expresion(pedazos[0], "la función objetivo")

    restricciones = []
    for k, pedazo in enumerate(pedazos[1:], start=1):
        if _es_no_negatividad(pedazo):
            continue
        operadores = _RE_OPERADOR.findall(pedazo)
        if len(operadores) != 1:
            raise ErrorDeLectura(f"La restricción «{pedazo}» debe tener exactamente un ≤, ≥ o =.")
        izquierda, derecha = _RE_OPERADOR.split(pedazo)
        donde = f"la restricción «{pedazo}»"
        try:
            lado_derecho = _numero(derecha.strip().replace(" ", ""))
        except (ValueError, ZeroDivisionError):
            raise ErrorDeLectura(f"El lado derecho de {donde} debe ser un número.") from None
        restricciones.append((_expresion(izquierda, donde), _OPERADORES[operadores[0]], lado_derecho))
    if not restricciones:
        raise ErrorDeLectura("Escriba al menos una restricción, por ejemplo: x1 + x2 <= 4")

    n = max(max(funcion), *(max(coefs) for coefs, _, _ in restricciones))
    fila = lambda coefs: [str(coefs.get(j, 0)) for j in range(1, n + 1)]
    return {"max": maximizar, "c": fila(funcion), "A": [fila(c) for c, _, _ in restricciones],
            "sense": [s for _, s, _ in restricciones], "b": [str(b) for _, _, b in restricciones]}


def a_texto(datos: dict[str, Any]) -> str:
    """Escribe un problema (formato de `Problema.to_dict`) en el mismo formato que lee `interpretar`."""
    def expresion(coefs) -> str:
        partes = []
        for j, coef in enumerate(coefs, start=1):
            valor = Fraction(str(coef))
            if valor == 0:
                continue
            magnitud = "" if abs(valor) == 1 else str(abs(valor))
            signo = ("-" if valor < 0 else "") if not partes else (" - " if valor < 0 else " + ")
            partes.append(f"{signo}{magnitud}x{j}")
        return "".join(partes) or "0x1"

    lineas = [f"{'max' if datos['max'] else 'min'} Z = {expresion(datos['c'])}"]
    lineas += [f"{expresion(fila)} {SIMB[s]} {b}" for fila, s, b in zip(datos["A"], datos["sense"], datos["b"])]
    return "\n".join(lineas)
