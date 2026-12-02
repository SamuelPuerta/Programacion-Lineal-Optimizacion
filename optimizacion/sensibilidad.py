"""Análisis de sensibilidad a partir del tablero óptimo.

En el tablero final, las columnas que formaban la base inicial (holguras y
artificiales) contienen B⁻¹; de ahí salen los precios sombra y los rangos.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Optional

from optimizacion.forma_estandar import ARTIFICIAL
from optimizacion.modelo import Problema

Rango = tuple[Optional[Fraction], Optional[Fraction]]  # None = sin límite


def sensibilidad(p: Problema, res: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Precios sombra, costos reducidos y rangos de c y de b.

    Returns:
        None si el problema no tiene óptimo. Si lo tiene, un diccionario con
        `sombra` y `rango_b` (uno por restricción) y `costos`, `rango_c` y
        `basica` (uno por variable original). Todo está expresado en
        términos del problema original (Max o Min, filas sin invertir).
    """
    if res["status"] != "optimal":
        return None
    sombra, rango_b = _lados_derechos(p, res)
    costos, rango_c = _coeficientes_objetivo(p, res)
    basica = [j in res["final"]["basis"] for j in range(p.n)]
    return {"sombra": sombra, "rango_b": rango_b, "costos": costos, "rango_c": rango_c, "basica": basica}


def _intervalo_de_desplazamiento(numeradores: list[Fraction], denominadores: list[Fraction]) -> Rango:
    """Rango [menor, mayor] de t tal que numerador_i + t·denominador_i ≥ 0 para todo i."""
    menor = mayor = None
    for num, den in zip(numeradores, denominadores):
        if den > 0:
            limite = -num / den
            menor = limite if menor is None else max(menor, limite)
        elif den < 0:
            limite = -num / den
            mayor = limite if mayor is None else min(mayor, limite)
    return menor, mayor


def _desplazar(valor: Fraction, delta: Rango) -> Rango:
    return (None if delta[0] is None else valor + delta[0],
            None if delta[1] is None else valor + delta[1])


def _negar(rango: Rango) -> Rango:
    """Rango de -v cuando v está en [a, b]: queda [-b, -a]."""
    return (None if rango[1] is None else -rango[1], None if rango[0] is None else -rango[0])


def _lados_derechos(p: Problema, res: dict[str, Any]) -> tuple[list[Fraction], list[Rango]]:
    final = res["final"]
    signo_objetivo = 1 if p.maximize else -1
    sombra, rangos = [], []
    for i in range(p.m):
        columna_inicial = res["init_basis"][i]
        invertida = res["flipped"][i]
        # El dual de la fila i es la parte sin M del costo reducido de su
        # columna inicial (holgura o artificial).
        dual = final["d"][columna_inicial].constante
        sombra.append((-dual if invertida else dual) * signo_objetivo)

        columna_b_inv = [fila[columna_inicial] for fila in final["T"]]
        delta = _intervalo_de_desplazamiento(final["rhs"], columna_b_inv)
        b_usado = -p.b[i] if invertida else p.b[i]
        rango = _desplazar(b_usado, delta)
        rangos.append(_negar(rango) if invertida else rango)
    return sombra, rangos


def _coeficientes_objetivo(p: Problema, res: dict[str, Any]) -> tuple[list[Fraction], list[Rango]]:
    final, tipos = res["final"], res["kinds"]
    base = final["basis"]
    costos, rangos = [], []
    for j in range(p.n):
        c_max = p.c[j] if p.maximize else -p.c[j]
        if j in base:
            fila = final["T"][base.index(j)]
            # Solo cuentan las no básicas reales (sin artificiales ni términos en M).
            candidatas = [k for k in range(len(final["d"]))
                          if k not in base and tipos[k] != ARTIFICIAL and not final["d"][k].tiene_m]
            delta = _intervalo_de_desplazamiento([final["d"][k].constante for k in candidatas],
                                                 [fila[k] for k in candidatas])
            costos.append(Fraction(0))
        else:
            reducido = final["d"][j].constante
            delta = (None, reducido)
            costos.append(-reducido if p.maximize else reducido)
        rango = _desplazar(c_max, delta)
        rangos.append(rango if p.maximize else _negar(rango))
    return costos, rangos
