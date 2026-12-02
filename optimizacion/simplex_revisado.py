"""Simplex revisado (forma matricial con B⁻¹), con penalización Gran M.

En lugar de actualizar todo el tablero, en cada iteración solo se guardan:

* B⁻¹, la inversa de la matriz de columnas básicas,
* x_B = B⁻¹b, el valor de las básicas,
* π = c_B·B⁻¹, los multiplicadores (precios duales).

Con π se calculan los costos reducidos zj - cj = π·a_j - c_j, y solo para la
variable que entra se calcula su columna B⁻¹a_e. B⁻¹ se actualiza con una
matriz elemental E (forma producto de la inversa): B⁻¹nueva = E·B⁻¹.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from optimizacion.forma_estandar import FormaEstandar, construir_forma_estandar
from optimizacion.modelo import Problema
from optimizacion.reglas import CONTINUAR, decidir
from optimizacion.resultado import armar_resultado
from optimizacion.tablero import Tablero
from optimizacion.valor_m import ValorM

NOMBRE_METODO = "Simplex revisado"

Matriz = list[list[Fraction]]


def identidad(m: int) -> Matriz:
    return [[Fraction(int(i == j)) for j in range(m)] for i in range(m)]


def multiplicar_matriz_vector(matriz: Matriz, vector: list[Fraction]) -> list[Fraction]:
    return [sum((a * v for a, v in zip(fila, vector)), Fraction(0)) for fila in matriz]


def matriz_eta(columna_entrante: list[Fraction], fila_pivote: int) -> Matriz:
    """Matriz elemental E que convierte la columna entrante en el vector unitario.

    Es la identidad salvo la columna del pivote, que vale -y_i / y_r en las
    filas i ≠ r y 1 / y_r en la fila r (y = B⁻¹a_e, r = fila del pivote).
    """
    m = len(columna_entrante)
    pivote = columna_entrante[fila_pivote]
    eta = identidad(m)
    for i in range(m):
        eta[i][fila_pivote] = 1 / pivote if i == fila_pivote else -columna_entrante[i] / pivote
    return eta


def multiplicar_matrices(a: Matriz, b: Matriz) -> Matriz:
    columnas_b = list(zip(*b))
    return [[sum((x * y for x, y in zip(fila, col)), Fraction(0)) for col in columnas_b] for fila in a]


def multiplicadores(costos_basicos: list[ValorM], b_inversa: Matriz) -> list[ValorM]:
    """π = c_B·B⁻¹ (vector fila); sus componentes pueden llevar M."""
    m = len(b_inversa)
    return [sum(costos_basicos[i] * b_inversa[i][k] for i in range(m)) for k in range(m)]


def costos_reducidos(forma: FormaEstandar, pi: list[ValorM]) -> list[ValorM]:
    """zj - cj = π·a_j - c_j para cada columna (0 en las básicas)."""
    return [sum(pi[k] * fila[j] for k, fila in enumerate(forma.filas)) - forma.costos[j]
            for j in range(forma.num_columnas)]


def resolver_revisado(p: Problema, max_iter: int = 500) -> dict[str, Any]:
    """Resuelve el problema con el simplex revisado y registra cada iteración.

    Cada paso guarda: base, B⁻¹ (B_inv), x_B, c_B, π (pi), costos reducidos (d),
    Z', la variable que entra, su columna B⁻¹a_e (columna), las razones, la
    fila que sale, el pivote y la matriz E con que se actualiza B⁻¹.

    Returns:
        Resultado de `resultado.armar_resultado`, igual al de la Gran M.
    """
    forma = construir_forma_estandar(p)
    m = len(forma.filas)
    base = forma.base_inicial[:]
    # La base inicial está formada por holguras y artificiales: columnas
    # unitarias, así que B = I y B⁻¹ = I.
    b_inversa = identidad(m)
    x_b = forma.lados_derechos[:]
    pasos: list[dict[str, Any]] = []
    hubo_empate = False
    estado = "error"

    for iteracion in range(max_iter + 1):
        costos_basicos = [forma.costos[j] for j in base]
        pi = multiplicadores(costos_basicos, b_inversa)
        d = costos_reducidos(forma, pi)
        z = sum(c * v for c, v in zip(costos_basicos, x_b))
        decision = decidir(d, lambda j: multiplicar_matriz_vector(b_inversa, forma.columna(j)),
                           x_b, base, forma.nombres, iteracion)

        paso = {"k": iteracion, "basis": base[:], "B_inv": [fila[:] for fila in b_inversa],
                "xB": x_b[:], "cB": costos_basicos, "pi": pi, "d": d, "z": z,
                "enter": decision.entrante, "leave": decision.fila_saliente, "ratios": decision.razones,
                "pivot": decision.pivote, "texto": decision.texto, "columna": None, "eta": None,
                "motivo_entrada": decision.motivo_entrada, "motivo_salida": decision.motivo_salida}
        pasos.append(paso)
        if decision.entrante is not None:
            paso["columna"] = multiplicar_matriz_vector(b_inversa, forma.columna(decision.entrante))
        if decision.estado != CONTINUAR:
            estado = decision.estado
            break

        fila = decision.fila_saliente
        hubo_empate |= decision.empate or decision.razones[fila] == 0
        eta = matriz_eta(paso["columna"], fila)
        paso["eta"] = eta
        b_inversa = multiplicar_matrices(eta, b_inversa)
        x_b = multiplicar_matriz_vector(eta, x_b)
        base[fila] = decision.entrante

    return armar_resultado(p, forma, _tablero_final(forma, base, b_inversa, x_b), pasos,
                           estado, NOMBRE_METODO, hubo_empate)


def _tablero_final(forma: FormaEstandar, base: list[int], b_inversa: Matriz, x_b: list[Fraction]) -> Tablero:
    """Reconstruye B⁻¹A al terminar, solo para el análisis de sensibilidad y los óptimos alternativos."""
    columnas = [multiplicar_matriz_vector(b_inversa, forma.columna(j)) for j in range(forma.num_columnas)]
    T = [list(fila) for fila in zip(*columnas)]
    pi = multiplicadores([forma.costos[j] for j in base], b_inversa)
    return {"T": T, "rhs": x_b[:], "d": costos_reducidos(forma, pi),
            "z": sum(forma.costos[j] * v for j, v in zip(base, x_b)), "basis": base[:]}
