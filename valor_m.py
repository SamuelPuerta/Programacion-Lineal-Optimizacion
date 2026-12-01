"""Aritmética de valores de la forma a + bM para el método de la Gran M."""
from __future__ import annotations

from fractions import Fraction
from functools import total_ordering
from typing import Union

Escalar = Union[Fraction, int]


@total_ordering
class ValorM:
    """Número a + bM, donde M es una constante simbólica "muy grande".

    No se usa un valor numérico para M: dos valores se comparan primero por el
    coeficiente de M y solo si empatan por la parte constante. Así el método
    nunca falla por haber elegido un M demasiado pequeño.

    Attributes:
        constante: Parte sin M (a).
        coef_m: Coeficiente que acompaña a M (b).
    """

    __slots__ = ("constante", "coef_m")

    def __init__(self, constante: Escalar = 0, coef_m: Escalar = 0) -> None:
        self.constante = Fraction(constante)
        self.coef_m = Fraction(coef_m)

    @staticmethod
    def de(valor: ValorM | Escalar) -> ValorM:
        """Convierte un escalar en ValorM (o devuelve el mismo ValorM)."""
        return valor if isinstance(valor, ValorM) else ValorM(valor)

    def __add__(self, otro: ValorM | Escalar) -> ValorM:
        otro = ValorM.de(otro)
        return ValorM(self.constante + otro.constante, self.coef_m + otro.coef_m)

    __radd__ = __add__

    def __sub__(self, otro: ValorM | Escalar) -> ValorM:
        otro = ValorM.de(otro)
        return ValorM(self.constante - otro.constante, self.coef_m - otro.coef_m)

    def __rsub__(self, otro: ValorM | Escalar) -> ValorM:
        return ValorM.de(otro) - self

    def __neg__(self) -> ValorM:
        return ValorM(-self.constante, -self.coef_m)

    def __mul__(self, escalar: Escalar) -> ValorM:
        # Solo se multiplica por escalares: en el simplex nunca aparece M·M.
        escalar = Fraction(escalar)
        return ValorM(self.constante * escalar, self.coef_m * escalar)

    __rmul__ = __mul__

    def __truediv__(self, escalar: Escalar) -> ValorM:
        return self * (1 / Fraction(escalar))

    def clave(self) -> tuple[Fraction, Fraction]:
        """Clave de orden: primero el coeficiente de M, luego la constante."""
        return (self.coef_m, self.constante)

    def __eq__(self, otro: object) -> bool:
        if not isinstance(otro, (ValorM, Fraction, int)):
            return NotImplemented
        return self.clave() == ValorM.de(otro).clave()

    def __lt__(self, otro: ValorM | Escalar) -> bool:
        return self.clave() < ValorM.de(otro).clave()

    def __hash__(self) -> int:
        return hash(self.clave())

    @property
    def tiene_m(self) -> bool:
        return self.coef_m != 0

    def __str__(self) -> str:
        if self.coef_m == 0:
            return str(self.constante)
        magnitud = abs(self.coef_m)
        termino_m = "M" if magnitud == 1 else f"{magnitud}M"
        if self.constante == 0:
            return ("-" if self.coef_m < 0 else "") + termino_m
        signo = "-" if self.coef_m < 0 else "+"
        return f"{self.constante} {signo} {termino_m}"

    def __repr__(self) -> str:
        return f"ValorM({self.constante!r}, {self.coef_m!r})"
