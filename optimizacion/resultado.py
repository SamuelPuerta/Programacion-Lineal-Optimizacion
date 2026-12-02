"""Interpretación del tablero final: estado, solución, holguras y casos especiales.

Es común a los dos métodos; ambos entregan su tablero final y este módulo
arma el diccionario de resultado que usan la interfaz, la sensibilidad y el PDF.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from optimizacion.forma_estandar import ARTIFICIAL, FormaEstandar
from optimizacion.modelo import Problema
from optimizacion.reglas import NO_ACOTADO, calcular_razones, elegir_fila_saliente
from optimizacion.tablero import Tablero, copiar, pivotear, valores_basicos

OPTIMAL, INFEASIBLE, UNBOUNDED, ERROR = "optimal", "infeasible", "unbounded", "error"


def armar_resultado(p: Problema, forma: FormaEstandar, final: Tablero, pasos: list[dict],
                    estado_simplex: str, metodo: str, hubo_empate: bool) -> dict[str, Any]:
    """Convierte el final del simplex en el resultado que ve el usuario.

    Args:
        p: Problema original.
        forma: Forma estándar con la que se resolvió.
        final: Tablero en la última iteración.
        pasos: Iteraciones registradas por el método.
        estado_simplex: "optimo", "no_acotado" o "error" según terminó el ciclo.
        metodo: Nombre del método, para mostrarlo.
        hubo_empate: Si en algún paso hubo empate o razón mínima 0.

    Returns:
        Diccionario con status ("optimal", "infeasible", "unbounded" o "error"),
        la solución (x, Z, holguras) y las marcas de óptimos múltiples y
        degeneración.
    """
    valores = valores_basicos(final, forma.num_columnas)
    artificial_positiva = any(valores[j] > 0 for j in forma.artificiales)

    if estado_simplex == NO_ACOTADO:
        status = UNBOUNDED
        if artificial_positiva and not es_factible(p):
            status = INFEASIBLE
            pasos[-1]["texto"] += (" Sin embargo, todavía hay una variable artificial positiva y el "
                                   "problema no tiene puntos factibles: en realidad es infactible.")
    elif estado_simplex == "error":
        status = ERROR
    else:
        status = INFEASIBLE if artificial_positiva else OPTIMAL
        if status == INFEASIBLE:
            _explicar_infactibilidad(pasos[-1], forma, valores)

    resultado = {
        "metodo": metodo, "status": status, "names": forma.nombres, "kinds": forma.tipos,
        "steps": pasos, "estandar": forma.descripcion, "init_basis": forma.base_inicial,
        "flipped": forma.invertidas, "final": copiar(final), "art": forma.artificiales,
        "multiple": False, "alt": None, "degenerate": False, "x": None, "Z": None, "holguras": None,
    }
    if status != OPTIMAL:
        return resultado

    x = valores[:p.n]
    resultado.update(
        x=x,
        Z=sum(c * v for c, v in zip(p.c, x)),
        holguras=holguras(p, x),
        degenerate=hubo_empate or any(v == 0 for v in final["rhs"]),
    )
    resultado.update(_optimo_alternativo(p, forma, final))
    return resultado


def _explicar_infactibilidad(paso: dict, forma: FormaEstandar, valores: list[Fraction]) -> None:
    """Reemplaza el "se alcanzó el óptimo" del último paso por la explicación de la infactibilidad.

    El ciclo del simplex se detiene igual que en un óptimo (ningún costo
    reducido negativo), pero con una artificial positiva ese punto no es una
    solución del problema real, y el paso a paso no debe decir lo contrario.
    """
    positivas = [f"{forma.nombres[j]} = {valores[j]}" for j in forma.artificiales if valores[j] > 0]
    if len(positivas) == 1:
        sujeto = f"la variable artificial {positivas[0]} sigue en la base con valor positivo"
    else:
        sujeto = f"las variables artificiales {', '.join(positivas)} siguen en la base con valor positivo"
    paso["motivo_entrada"] = ("Ningún costo reducido zj - cj es negativo, así que el método ya no puede "
                              "mejorar Z' y se detiene.")
    paso["motivo_salida"] = (f"Pero {sujeto}. Las artificiales no existen en el problema real: si el método no "
                             "logró sacarlas a pesar de la penalización -M, ningún punto cumple todas las "
                             "restricciones a la vez. El problema es infactible.")
    paso["texto"] = f"{paso['motivo_entrada']} {paso['motivo_salida']}"
    paso["infactible"] = True


def holguras(p: Problema, x: list[Fraction]) -> list[tuple[str, Fraction]]:
    """Holgura (≤), exceso (≥) o 0 (=) de cada restricción original en el punto x."""
    filas = []
    for coeficientes, sentido, b in zip(p.A, p.sense, p.b):
        lado_izquierdo = sum(a * v for a, v in zip(coeficientes, x))
        if sentido == "<=":
            filas.append(("holgura", b - lado_izquierdo))
        elif sentido == ">=":
            filas.append(("exceso", lado_izquierdo - b))
        else:
            filas.append(("igualdad", Fraction(0)))
    return filas


def es_factible(p: Problema) -> bool:
    """Resuelve el problema con Z = 0: solo así se sabe si existe algún punto factible.

    Hace falta cuando el simplex se detiene por no acotamiento con una
    artificial todavía en la base: ese "no acotado" podría ser falso.
    """
    from optimizacion.simplex import resolver  # import diferido: simplex importa este módulo
    sin_objetivo = Problema(True, [Fraction(0)] * p.n, p.A, p.sense, p.b)
    return resolver(sin_objetivo)["status"] != INFEASIBLE


def _optimo_alternativo(p: Problema, forma: FormaEstandar, final: Tablero) -> dict[str, Any]:
    """Busca óptimos múltiples: una no básica (no artificial) con costo reducido 0.

    Si existe, se pivotea sobre ella para hallar el otro vértice óptimo; si su
    columna no tiene razón mínima, los óptimos siguen por un rayo infinito.
    """
    for j in range(forma.num_columnas):
        if j in final["basis"] or forma.tipos[j] == ARTIFICIAL or final["d"][j] != 0:
            continue
        columna = [fila[j] for fila in final["T"]]
        razones = calcular_razones(columna, final["rhs"])
        fila, _ = elegir_fila_saliente(razones, final["basis"])
        if fila is None:
            return {"multiple": True, "alt": "rayo"}
        # Una razón mínima 0 deja el mismo punto: el pivote solo cambia de base
        # en un vértice degenerado y no demuestra que haya otro óptimo. Se sigue
        # revisando el resto de columnas con costo reducido 0.
        if razones[fila] == 0:
            continue
        otro = copiar(final)
        pivotear(otro, fila, j)
        return {"multiple": True, "alt": valores_basicos(otro, forma.num_columnas)[:p.n]}
    return {}
