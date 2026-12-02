"""Conversión del problema a forma estándar con holguras, excesos y artificiales.

La usan los dos métodos (Gran M tabular y simplex revisado), de modo que ambos
parten exactamente del mismo sistema de ecuaciones.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from optimizacion.formato import expresion_lineal
from optimizacion.modelo import Problema
from optimizacion.valor_m import ValorM

HOLGURA, EXCESO, ARTIFICIAL, ORIGINAL = "s", "e", "a", "x"
NOMBRE_TIPO = {ORIGINAL: "original", HOLGURA: "holgura", EXCESO: "exceso", ARTIFICIAL: "artificial"}
_SENTIDO_OPUESTO = {"<=": ">=", ">=": "<=", "=": "="}


@dataclass
class FormaEstandar:
    """Sistema Ax = b (b ≥ 0) listo para el simplex, siempre como maximización.

    Attributes:
        nombres: Nombre de cada columna (x1.., s1.., e1.., a1..).
        tipos: Tipo de cada columna: "x", "s", "e" o "a".
        filas: Matriz A con todas las columnas, una lista por restricción.
        lados_derechos: Vector b, ya sin valores negativos.
        costos: Costo de cada columna en la maximización equivalente
            (las artificiales llevan -M).
        base_inicial: Columna básica de cada fila (holgura o artificial).
        invertidas: True en las filas que se multiplicaron por -1.
        descripcion: Líneas de texto que explican la forma estándar.
    """

    nombres: list[str]
    tipos: list[str]
    filas: list[list[Fraction]]
    lados_derechos: list[Fraction]
    costos: list[ValorM]
    base_inicial: list[int]
    invertidas: list[bool]
    descripcion: list[str]

    @property
    def num_columnas(self) -> int:
        return len(self.nombres)

    @property
    def artificiales(self) -> list[int]:
        return [j for j, tipo in enumerate(self.tipos) if tipo == ARTIFICIAL]

    def columna(self, j: int) -> list[Fraction]:
        return [fila[j] for fila in self.filas]


def construir_forma_estandar(p: Problema) -> FormaEstandar:
    """Agrega holguras, excesos y artificiales y convierte Min en Max.

    Si un lado derecho es negativo, la fila se multiplica por -1 antes de
    agregar variables (y el sentido de la desigualdad se invierte), porque
    el simplex necesita b ≥ 0 para que la base inicial sea factible.
    """
    nombres = [f"x{j + 1}" for j in range(p.n)]
    tipos = [ORIGINAL] * p.n
    costos = [ValorM(c if p.maximize else -c) for c in p.c]

    filas, lados_derechos, invertidas, sentidos = [], [], [], []
    for coeficientes, b, sentido in zip(p.A, p.b, p.sense):
        invertir = b < 0
        if invertir:
            coeficientes, b, sentido = [-a for a in coeficientes], -b, _SENTIDO_OPUESTO[sentido]
        filas.append(list(coeficientes))
        lados_derechos.append(b)
        invertidas.append(invertir)
        sentidos.append(sentido)

    def agregar_columna(tipo: str, fila_i: int, coef: int) -> int:
        nombres.append(f"{tipo}{fila_i + 1}")
        tipos.append(tipo)
        costos.append(ValorM(0, -1) if tipo == ARTIFICIAL else ValorM(0))
        for r, fila in enumerate(filas):
            fila.append(Fraction(coef if r == fila_i else 0))
        return len(nombres) - 1

    base_inicial = []
    for i, sentido in enumerate(sentidos):
        if sentido == "<=":
            base_inicial.append(agregar_columna(HOLGURA, i, 1))
        else:
            if sentido == ">=":
                agregar_columna(EXCESO, i, -1)
            base_inicial.append(agregar_columna(ARTIFICIAL, i, 1))

    forma = FormaEstandar(nombres, tipos, filas, lados_derechos, costos,
                          base_inicial, invertidas, descripcion=[])
    forma.descripcion = _describir(p, forma)
    return forma


def _describir(p: Problema, forma: FormaEstandar) -> list[str]:
    nombres_x = forma.nombres[:p.n]
    lineas = [f"{'Max' if p.maximize else 'Min'} Z = {expresion_lineal(p.c, nombres_x)}"]
    if not p.maximize:
        lineas.append("Se resuelve como maximización: Max Z' = -Z = "
                      + expresion_lineal([-c for c in p.c], nombres_x))

    sin_artificiales = [j for j in range(forma.num_columnas) if forma.tipos[j] != ARTIFICIAL]
    objetivo = expresion_lineal([forma.costos[j].constante for j in sin_artificiales],
                                [forma.nombres[j] for j in sin_artificiales])
    if forma.artificiales:
        penalizacion = "".join(f" - M·{forma.nombres[j]}" for j in forma.artificiales)
        lineas.append(f"Con Gran M (cada artificial se penaliza con -M): Max Z' = {objetivo}{penalizacion}")
    else:
        lineas.append(f"Max Z' = {objetivo} (no hacen falta artificiales: la base inicial son las holguras)")

    for i, (fila, b) in enumerate(zip(forma.filas, forma.lados_derechos)):
        nota = " (fila multiplicada por -1 porque el lado derecho era negativo)" if forma.invertidas[i] else ""
        lineas.append(f"R{i + 1}: {expresion_lineal(fila, forma.nombres)} = {b}{nota}")

    lineas.append("Variables: " + ", ".join(
        f"{nombre} ({NOMBRE_TIPO[tipo]})" for nombre, tipo in zip(forma.nombres, forma.tipos)))
    return lineas
