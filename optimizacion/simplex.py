"""Método de la Gran M en forma de tablero, con fracciones exactas.

`resolver` no imprime nada: devuelve el resultado con la lista de pasos y es
la interfaz la que decide cómo mostrarlos.
"""
from __future__ import annotations

from typing import Any

from optimizacion.forma_estandar import FormaEstandar, construir_forma_estandar
from optimizacion.modelo import Problema
from optimizacion.reglas import CONTINUAR, decidir
from optimizacion.resultado import armar_resultado
from optimizacion.tablero import Tablero, copiar, pivotear

NOMBRE_METODO = "Gran M (tablero)"


def tablero_inicial(forma: FormaEstandar) -> Tablero:
    """Tablero de partida con la fila Z ya expresada en términos de la base.

    Las artificiales empiezan en la base con costo -M, así que su fila se
    suma a la fila Z; por eso los costos reducidos iniciales llevan M.
    """
    m = len(forma.filas)
    costos_basicos = [forma.costos[j] for j in forma.base_inicial]
    costos_reducidos = [sum(costos_basicos[i] * forma.filas[i][j] for i in range(m)) - forma.costos[j]
                        for j in range(forma.num_columnas)]
    z = sum(costos_basicos[i] * forma.lados_derechos[i] for i in range(m))
    return {"T": [fila[:] for fila in forma.filas], "rhs": forma.lados_derechos[:],
            "d": costos_reducidos, "z": z, "basis": forma.base_inicial[:]}


def resolver(p: Problema, max_iter: int = 500) -> dict[str, Any]:
    """Resuelve el problema con la Gran M y registra cada iteración.

    Cada paso guarda una copia del tablero (T, rhs, d, z, basis) y la decisión
    tomada: variable que entra (enter), razones (ratios), fila que sale
    (leave), pivote, operaciones de fila y el texto que lo justifica.

    Returns:
        Resultado de `resultado.armar_resultado`.
    """
    forma = construir_forma_estandar(p)
    tablero = tablero_inicial(forma)
    pasos: list[dict[str, Any]] = []
    hubo_empate = False
    estado = "error"

    for iteracion in range(max_iter + 1):
        decision = decidir(tablero["d"], lambda j: [fila[j] for fila in tablero["T"]],
                           tablero["rhs"], tablero["basis"], forma.nombres, iteracion)
        paso = copiar(tablero)
        paso.update(k=iteracion, enter=decision.entrante, leave=decision.fila_saliente,
                    ratios=decision.razones, pivot=decision.pivote, texto=decision.texto,
                    motivo_entrada=decision.motivo_entrada, motivo_salida=decision.motivo_salida,
                    operaciones=[])
        pasos.append(paso)
        if decision.estado != CONTINUAR:
            estado = decision.estado
            break
        hubo_empate |= decision.empate or decision.razones[decision.fila_saliente] == 0
        paso["operaciones"] = pivotear(tablero, decision.fila_saliente, decision.entrante)

    return armar_resultado(p, forma, tablero, pasos, estado, NOMBRE_METODO, hubo_empate)
