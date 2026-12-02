"""Reglas de entrada y salida compartidas por los dos métodos simplex.

Gran M tabular y simplex revisado usan estas mismas funciones; por eso, ante
un mismo problema, eligen las mismas variables en cada iteración y sus pasos
se pueden comparar uno a uno.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional, Sequence

from optimizacion.formato import agrupado
from optimizacion.valor_m import ValorM

# A partir de esta iteración se usa la regla de Bland, que garantiza que el
# método no cicle en problemas degenerados (a costa de avanzar más despacio).
ITERACION_BLAND = 30

OPTIMO, CONTINUAR, NO_ACOTADO = "optimo", "continuar", "no_acotado"

Razones = list[Optional[Fraction]]


@dataclass
class Decision:
    """Lo que se decide en una iteración y su justificación en palabras.

    Attributes:
        estado: OPTIMO, CONTINUAR o NO_ACOTADO.
        entrante: Columna que entra a la base (None si ya es óptimo).
        razones: Razón b_i / a_ie de cada fila (None si a_ie ≤ 0).
        fila_saliente: Fila del pivote (None si no hay razón mínima).
        empate: True si varias filas comparten la razón mínima.
        motivo_entrada: Por qué entra esa variable.
        motivo_salida: Prueba de la razón mínima y variable que sale.
    """

    estado: str
    entrante: Optional[int] = None
    razones: Optional[Razones] = None
    fila_saliente: Optional[int] = None
    empate: bool = False
    motivo_entrada: str = ""
    motivo_salida: str = ""
    pivote: Optional[Fraction] = None
    detalle: list[str] = field(default_factory=list)

    @property
    def texto(self) -> str:
        return " ".join(parte for parte in (self.motivo_entrada, self.motivo_salida) if parte)


def elegir_entrante(costos_reducidos: Sequence[ValorM], iteracion: int) -> tuple[Optional[int], str]:
    """Elige la variable que entra según los costos reducidos zj - cj.

    Returns:
        (columna, regla usada), o (None, "") si ningún costo reducido es negativo.
    """
    negativos = [j for j, d in enumerate(costos_reducidos) if d < 0]
    if not negativos:
        return None, ""
    if iteracion >= ITERACION_BLAND:
        return negativos[0], "regla de Bland: el primer costo reducido negativo (evita ciclos)"
    mejor = min(negativos, key=lambda j: (costos_reducidos[j].clave(), j))
    empatados = sum(costos_reducidos[j] == costos_reducidos[mejor] for j in negativos)
    regla = "tiene el costo reducido más negativo"
    if empatados > 1:
        regla += " (hay empate: se toma la de menor índice)"
    return mejor, regla


def calcular_razones(columna: Sequence[Fraction], lados_derechos: Sequence[Fraction]) -> Razones:
    """Razón b_i / a_i para cada fila con a_i > 0; None en las demás."""
    return [b / a if a > 0 else None for a, b in zip(columna, lados_derechos)]


def elegir_fila_saliente(razones: Razones, base: Sequence[int]) -> tuple[Optional[int], bool]:
    """Fila con la razón mínima; si hay empate, la de la básica de menor índice (Bland).

    Returns:
        (fila, hubo_empate), o (None, False) si ninguna razón es válida.
    """
    validas = [r for r in razones if r is not None]
    if not validas:
        return None, False
    minima = min(validas)
    candidatas = [i for i, r in enumerate(razones) if r == minima]
    return min(candidatas, key=lambda i: base[i]), len(candidatas) > 1


def decidir(costos_reducidos: Sequence[ValorM], columna_de, lados_derechos: Sequence[Fraction],
            base: Sequence[int], nombres: Sequence[str], iteracion: int) -> Decision:
    """Aplica la prueba de optimalidad, la regla de entrada y la de salida.

    Args:
        costos_reducidos: zj - cj de todas las columnas (formulación Max).
        columna_de: Función que da la columna actualizada (B⁻¹·a_j) de j.
            Se pide como función porque el simplex revisado la calcula solo
            para la variable que entra.
        lados_derechos: Valores actuales de las variables básicas.
        base: Columna básica de cada fila.
        nombres: Nombres de todas las columnas.
        iteracion: Número de iteración (para activar Bland).
    """
    entrante, regla = elegir_entrante(costos_reducidos, iteracion)
    if entrante is None:
        return Decision(OPTIMO, motivo_entrada=(
            "Todos los costos reducidos zj - cj son ≥ 0: ninguna variable puede mejorar Z. "
            "Se alcanzó el óptimo."))

    nombre_e = nombres[entrante]
    motivo_entrada = (f"Entra {nombre_e} porque {regla} ({costos_reducidos[entrante]}): "
                      f"cada unidad de {nombre_e} mejora Z' en {-costos_reducidos[entrante]}.")
    columna = columna_de(entrante)
    razones = calcular_razones(columna, lados_derechos)
    fila, empate = elegir_fila_saliente(razones, base)

    if fila is None:
        return Decision(NO_ACOTADO, entrante, razones, motivo_entrada=motivo_entrada, motivo_salida=(
            f"Pero ningún coeficiente de la columna de {nombre_e} es positivo: no hay razón mínima, "
            f"{nombre_e} puede crecer sin límite y Z también (problema no acotado)."))

    detalle = [f"{nombres[base[i]]}: {agrupado(lados_derechos[i])} / {agrupado(columna[i])} = {r}"
               for i, r in enumerate(razones) if r is not None]
    sin_razon = [nombres[base[i]] for i, r in enumerate(razones) if r is None]
    motivo_salida = (f"Prueba de la razón mínima: {'; '.join(detalle)}."
                     + (f" No participan {', '.join(sin_razon)} (coeficiente ≤ 0)." if sin_razon else "")
                     + f" La menor es {razones[fila]}, así que sale {nombres[base[fila]]}"
                     f" (es la primera básica que llega a 0 cuando {nombre_e} aumenta)."
                     f" Pivote = {columna[fila]}.")
    if empate:
        motivo_salida += (" Hay empate en la razón mínima: la siguiente solución será degenerada"
                          " y se desempata con la básica de menor índice (regla de Bland).")
    return Decision(CONTINUAR, entrante, razones, fila, empate, motivo_entrada, motivo_salida,
                    pivote=columna[fila], detalle=detalle)
