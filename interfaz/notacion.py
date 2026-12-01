"""Notación matemática para la interfaz: fracciones en HTML y expresiones en LaTeX."""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Iterable, Sequence

from interfaz.estilos import COLOR_TIPO
from valor_m import ValorM

_SUBINDICES = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def subindice(numero: int) -> str:
    return str(numero).translate(_SUBINDICES)


def nombre_unicode(nombre: str) -> str:
    """'x12' → 'x₁₂' (para textos fuera de LaTeX)."""
    letra, numero = re.match(r"([a-zA-Z]+)(\d*)", nombre).groups()
    return letra + numero.translate(_SUBINDICES)


def nombre_latex(nombre: str) -> str:
    letra, numero = re.match(r"([a-zA-Z]+)(\d*)", nombre).groups()
    return f"{letra}_{{{numero}}}" if numero else letra


# ---------------------------------------------------------------- HTML

def html_fraccion(valor: Fraction) -> str:
    """Entero tal cual; fracción apilada (numerador sobre denominador)."""
    valor = Fraction(valor)
    if valor.denominator == 1:
        return f"{valor.numerator}".replace("-", "−")
    signo = "−" if valor < 0 else ""
    return (f'{signo}<span class="fr"><span class="num">{abs(valor.numerator)}</span>'
            f'<span class="den">{valor.denominator}</span></span>')


def html_valor(valor: ValorM | Fraction | int | None) -> str:
    """Celda de tabla para un número exacto o un valor a + bM."""
    if valor is None:
        return "—"
    if not isinstance(valor, ValorM):
        return html_fraccion(valor)
    if not valor.tiene_m:
        return html_fraccion(valor.constante)
    coef = abs(valor.coef_m)
    termino_m = "M" if coef == 1 else f"{html_fraccion(coef)}M"
    if valor.constante == 0:
        return ("−" if valor.coef_m < 0 else "") + termino_m
    signo = "−" if valor.coef_m < 0 else "+"
    return f"{html_fraccion(valor.constante)} {signo} {termino_m}"


def chip_variable(nombre: str, tipo: str, marcado: bool = False) -> str:
    color, fondo = COLOR_TIPO[tipo]
    clase = "chip marcado" if marcado else "chip"
    return f'<span class="{clase}" style="color:{color};background:{fondo}">{nombre_unicode(nombre)}</span>'


# ---------------------------------------------------------------- LaTeX

def latex_fraccion(valor: Fraction) -> str:
    valor = Fraction(valor)
    if valor.denominator == 1:
        return str(valor.numerator)
    signo = "-" if valor < 0 else ""
    return f"{signo}\\tfrac{{{abs(valor.numerator)}}}{{{valor.denominator}}}"


def latex_valor(valor: ValorM | Fraction | int) -> str:
    if not isinstance(valor, ValorM):
        return latex_fraccion(valor)
    if not valor.tiene_m:
        return latex_fraccion(valor.constante)
    coef = abs(valor.coef_m)
    termino_m = "M" if coef == 1 else f"{latex_fraccion(coef)}M"
    if valor.constante == 0:
        return ("-" if valor.coef_m < 0 else "") + termino_m
    return f"{latex_fraccion(valor.constante)} {'-' if valor.coef_m < 0 else '+'} {termino_m}"


def latex_expresion(coeficientes: Iterable, nombres: Sequence[str],
                    tipos: Sequence[str] | None = None) -> str:
    """Combinación lineal en LaTeX; con `tipos`, cada variable va en el color de su tipo."""
    partes = []
    for k, (coef, nombre) in enumerate(zip(coeficientes, nombres)):
        coef = ValorM.de(coef)
        if coef == 0:
            continue
        variable = nombre_latex(nombre)
        if tipos is not None and tipos[k] != "x":
            variable = f"\\textcolor{{{COLOR_TIPO[tipos[k]][0]}}}{{{variable}}}"
        negativo = coef < 0
        magnitud = -coef if negativo else coef
        if magnitud == 1:
            texto_coef = ""
        elif magnitud.tiene_m and magnitud.constante != 0:
            texto_coef = f"({latex_valor(magnitud)})"
        else:
            texto_coef = latex_valor(magnitud)
        signo = ("-" if negativo else "") if not partes else (" - " if negativo else " + ")
        partes.append(f"{signo}{texto_coef}{variable}")
    return "".join(partes) or "0"


def latex_matriz(filas: Sequence[Sequence]) -> str:
    # Espacio extra entre filas para que las fracciones no se toquen.
    cuerpo = r" \\[5pt] ".join(" & ".join(latex_valor(v) for v in fila) for fila in filas)
    return f"\\begin{{bmatrix}} {cuerpo} \\end{{bmatrix}}"


def latex_vector_columna(valores: Sequence) -> str:
    return latex_matriz([[v] for v in valores])


def latex_vector_fila(valores: Sequence) -> str:
    return latex_matriz([list(valores)])


SIMBOLO_LATEX = {"<=": r"\le", ">=": r"\ge", "=": "="}
