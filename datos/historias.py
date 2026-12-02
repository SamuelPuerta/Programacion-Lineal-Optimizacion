"""Ejemplos con historia: situaciones reales contadas en palabras y su modelo matemático.

Cada historia explica qué se decide, qué se busca y qué limita la decisión,
de modo que el estudiante vea cómo se pasa del enunciado al modelo, y al
final traduce la solución óptima otra vez a palabras.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any


@dataclass(frozen=True)
class Variable:
    """Una variable de decisión: qué cuenta (con su unidad) y un nombre corto."""

    significado: str
    nombre: str


@dataclass(frozen=True)
class Restriccion:
    """Una restricción en palabras: el recurso o la condición y su unidad."""

    enunciado: str
    recurso: str
    unidad: str


@dataclass(frozen=True)
class Historia:
    """Un problema de programación lineal contado como una situación cotidiana.

    Attributes:
        titulo: Nombre corto para la lista de ejemplos.
        situacion: El enunciado, como lo leería un estudiante.
        variables: Qué representa cada x_j, en orden.
        objetivo: Qué se maximiza o minimiza, en palabras.
        unidad_objetivo: Unidad de Z (por ejemplo, "miles de pesos").
        restricciones: Cada restricción en palabras, en el mismo orden del modelo.
        distractores: Opciones que parecen variables pero no lo son, con la
            razón; se mezclan con las verdaderas en el reto de planteamiento.
        problema: El modelo, en el formato de `Problema.to_dict`.
    """

    titulo: str
    situacion: str
    variables: tuple[Variable, ...]
    objetivo: str
    unidad_objetivo: str
    restricciones: tuple[Restriccion, ...]
    distractores: tuple[tuple[str, str], ...]
    problema: dict[str, Any]


def _modelo(maximizar: bool, c, A, sentidos, b) -> dict[str, Any]:
    return {"max": maximizar, "c": [str(v) for v in c], "A": [[str(v) for v in fila] for fila in A],
            "sense": list(sentidos), "b": [str(v) for v in b]}


HISTORIAS = {
    "La panadería del barrio": Historia(
        titulo="La panadería del barrio",
        situacion=(
            "Una panadería hornea pan francés y pan integral por tandas. Cada tanda de pan francés deja una "
            "ganancia de 50 mil pesos y cada tanda de integral, 80 mil. Para la semana tiene 100 kg de harina: "
            "una tanda de francés gasta 2 kg y una de integral, 1 kg. El horno se puede usar 90 horas: el francés "
            "ocupa 1 hora por tanda y el integral, 3 horas. Además, el dueño sabe que no vende más de 40 tandas de "
            "integral a la semana. ¿Cuántas tandas de cada pan debe hornear para ganar lo máximo posible?"),
        variables=(Variable("tandas de pan francés", "pan francés"), Variable("tandas de pan integral", "pan integral")),
        objetivo="maximizar la ganancia de la semana",
        unidad_objetivo="miles de pesos",
        restricciones=(
            Restriccion("La harina usada no puede pasar de 100 kg.", "la harina", "kg"),
            Restriccion("Las horas de horno no pueden pasar de 90.", "el horno", "horas"),
            Restriccion("No se venden más de 40 tandas de pan integral.", "la demanda de pan integral", "tandas"),
        ),
        distractores=(
            ("kilos de harina usados", "La harina es un recurso que limita la decisión: va en una restricción, no es algo que se decida."),
            ("horas de horno usadas", "El horno es un recurso que limita la decisión: va en una restricción, no es algo que se decida."),
            ("ganancia de la semana", "La ganancia es lo que se quiere optimizar (la función objetivo Z), no una variable de decisión."),
        ),
        problema=_modelo(True, [50, 80], [[2, 1], [1, 3], [0, 1]], ["<=", "<=", "<="], [100, 90, 40]),
    ),
    "El alimento para mascotas": Historia(
        titulo="El alimento para mascotas",
        situacion=(
            "Una tienda prepara su propio concentrado para perros mezclando maíz y soya. El maíz cuesta 2 mil pesos "
            "por kilo y la soya, 3 mil. Cada bulto debe aportar al menos 9 unidades de proteína y 16 de energía: "
            "un kilo de maíz da 1 unidad de proteína y 4 de energía, y un kilo de soya da 3 de proteína y 2 de "
            "energía. Por espacio, en cada bulto caben máximo 5 kg de maíz. ¿Cuánto de cada grano debe llevar el "
            "bulto para que sea lo más barato posible sin descuidar la nutrición?"),
        variables=(Variable("kilos de maíz por bulto", "maíz"), Variable("kilos de soya por bulto", "soya")),
        objetivo="minimizar el costo de cada bulto",
        unidad_objetivo="miles de pesos",
        restricciones=(
            Restriccion("La proteína debe ser de al menos 9 unidades.", "la proteína", "unidades"),
            Restriccion("La energía debe ser de al menos 16 unidades.", "la energía", "unidades"),
            Restriccion("En el bulto caben máximo 5 kg de maíz.", "el espacio para maíz", "kg"),
        ),
        distractores=(
            ("unidades de proteína del bulto", "La proteína es un requisito que se debe cumplir: va en una restricción, no es algo que se decida."),
            ("unidades de energía del bulto", "La energía es un requisito que se debe cumplir: va en una restricción, no es algo que se decida."),
            ("costo de cada bulto", "El costo es lo que se quiere optimizar (la función objetivo Z), no una variable de decisión."),
        ),
        problema=_modelo(False, [2, 3], [[1, 3], [4, 2], [1, 0]], [">=", ">=", "<="], [9, 16, 5]),
    ),
    "El abono del vivero": Historia(
        titulo="El abono del vivero",
        situacion=(
            "Un vivero prepara abono mezclando dos compuestos, A y B. El compuesto A cuesta 4 mil pesos por litro y "
            "el B, mil. Las plantas necesitan exactamente 3 unidades de nitrógeno: cada litro de A aporta 3 y cada "
            "litro de B, 1. También necesitan al menos 6 unidades de fósforo: A aporta 4 por litro y B, 3. El tanque "
            "de mezcla tiene una capacidad que se llena con 1 unidad por litro de A y 2 por litro de B, y no puede "
            "pasar de 4. ¿Cuántos litros de cada compuesto se deben mezclar para gastar lo menos posible?"),
        variables=(Variable("litros del compuesto A", "compuesto A"), Variable("litros del compuesto B", "compuesto B")),
        objetivo="minimizar el costo de la mezcla",
        unidad_objetivo="miles de pesos",
        restricciones=(
            Restriccion("El nitrógeno debe ser exactamente 3 unidades.", "el nitrógeno", "unidades"),
            Restriccion("El fósforo debe ser de al menos 6 unidades.", "el fósforo", "unidades"),
            Restriccion("La ocupación del tanque no puede pasar de 4.", "el tanque", "unidades"),
        ),
        distractores=(
            ("unidades de nitrógeno de la mezcla", "El nitrógeno es un requisito que se debe cumplir: va en una restricción, no es algo que se decida."),
            ("unidades de fósforo de la mezcla", "El fósforo es un requisito que se debe cumplir: va en una restricción, no es algo que se decida."),
            ("costo de la mezcla", "El costo es lo que se quiere optimizar (la función objetivo Z), no una variable de decisión."),
        ),
        problema=_modelo(False, [4, 1], [[3, 1], [4, 3], [1, 2]], ["=", ">=", "<="], [3, 6, 4]),
    ),
    "El taller de muebles": Historia(
        titulo="El taller de muebles",
        situacion=(
            "Un taller fabrica mesas, sillas y estanterías. Cada mesa deja 3 cientos de miles de pesos de ganancia, "
            "cada silla 2 y cada estantería 5. Todos los muebles pasan por tres estaciones. En corte hay 430 minutos "
            "al día: una mesa usa 1 minuto, una silla 2 y una estantería 1. En ensamble hay 460 minutos: la mesa usa "
            "3, la silla ninguno y la estantería 2. En pintura hay 420 minutos: la mesa usa 1, la silla 4 y la "
            "estantería ninguno. ¿Cuántos muebles de cada tipo conviene fabricar al día?"),
        variables=(Variable("mesas al día", "mesas"), Variable("sillas al día", "sillas"),
                   Variable("estanterías al día", "estanterías")),
        objetivo="maximizar la ganancia diaria",
        unidad_objetivo="cientos de miles de pesos",
        restricciones=(
            Restriccion("Los minutos de corte no pueden pasar de 430.", "el corte", "minutos"),
            Restriccion("Los minutos de ensamble no pueden pasar de 460.", "el ensamble", "minutos"),
            Restriccion("Los minutos de pintura no pueden pasar de 420.", "la pintura", "minutos"),
        ),
        distractores=(
            ("minutos de corte usados", "El corte es un recurso que limita la decisión: va en una restricción, no es algo que se decida."),
            ("minutos de ensamble usados", "El ensamble es un recurso que limita la decisión: va en una restricción, no es algo que se decida."),
            ("ganancia diaria", "La ganancia es lo que se quiere optimizar (la función objetivo Z), no una variable de decisión."),
        ),
        problema=_modelo(True, [3, 2, 5], [[1, 2, 1], [3, 0, 2], [1, 4, 0]], ["<=", "<=", "<="], [430, 460, 420]),
    ),
}


def _cantidad(valor: Fraction) -> str:
    valor = Fraction(valor)
    return str(valor) if valor.denominator == 1 else f"{valor} (≈ {float(valor):.3g})"


def _unidad(valor: Fraction, unidad: str) -> str:
    """Unidad en singular cuando la cantidad es 1 ("1 unidad", "1 tanda")."""
    if valor != 1:
        return unidad
    if unidad.endswith("des"):
        return unidad[:-2]
    return unidad[:-1] if unidad.endswith("s") else unidad


def _de(recurso: str) -> str:
    """"de" + recurso con la contracción del español: "de el horno" → "del horno"."""
    return "del " + recurso[3:] if recurso.startswith("el ") else "de " + recurso


def interpretar(historia: Historia, res: dict[str, Any], sens: dict[str, Any] | None) -> list[str]:
    """Traduce la solución óptima a frases sobre la situación de la historia.

    Returns:
        Lista de frases: la decisión, el valor de Z, una por restricción y,
        si hay análisis de sensibilidad, las variables que no conviene usar y
        la restricción que más pesa.
    """
    if res["status"] != "optimal":
        return []
    maximiza = historia.problema["max"]
    frases = ["La mejor decisión es: " + "; ".join(
        f"{_cantidad(x)} {v.significado}" for x, v in zip(res["x"], historia.variables)) + "."]
    frases.append("Con eso se logra "
                  + ("la mayor ganancia" if maximiza else "el menor costo")
                  + f": {_cantidad(res['Z'])} {historia.unidad_objetivo}.")
    for (tipo, sobra), r in zip(res["holguras"], historia.restricciones):
        if sobra == 0:
            frases.append(f"Con {r.recurso} se llega justo al límite: esa restricción es la que frena la decisión.")
        elif tipo == "holgura":
            frases.append(f"{_de(r.recurso).capitalize()} sobran {_cantidad(sobra)} {_unidad(sobra, r.unidad)}: "
                          "no es lo que limita.")
        else:
            frases.append(f"En {r.recurso} se supera el mínimo por {_cantidad(sobra)} {_unidad(sobra, r.unidad)}.")
    if not sens:
        return frases

    aporte = "ganancia" if maximiza else "costo"
    for valor, costo, basica, v, c in zip(res["x"], sens["costos"], sens["basica"], historia.variables,
                                          historia.problema["c"]):
        if valor == 0 and not basica and costo != 0:
            objetivo = Fraction(c) + abs(costo) if maximiza else Fraction(c) - abs(costo)
            frases.append(f"No conviene incluir {v.nombre}: su {aporte} por unidad ({c}) tendría que "
                          + ("subir" if maximiza else "bajar")
                          + f" al menos {_cantidad(abs(costo))}, hasta "
                          f"{_cantidad(objetivo)}, para que valiera la pena (es su costo reducido).")
    mayor = max(range(len(sens["sombra"])), key=lambda i: abs(sens["sombra"][i]))
    precio = sens["sombra"][mayor]
    if precio != 0:
        cambio = "aumentaría" if precio > 0 else "bajaría"
        frases.append(f"La restricción que más pesa es la {_de(historia.restricciones[mayor].recurso)}: si su límite "
                      f"subiera una unidad, "
                      + ("la ganancia" if maximiza else "el costo")
                      + f" {cambio} {_cantidad(abs(precio))} {historia.unidad_objetivo} (es su precio sombra).")
    return frases
