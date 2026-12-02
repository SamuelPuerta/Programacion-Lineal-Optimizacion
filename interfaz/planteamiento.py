"""Revisión del reto de planteamiento: compara el modelo del estudiante con el de la historia.

La revisión acepta modelos equivalentes, porque un mismo problema se puede
escribir de varias formas correctas:

* las variables pueden estar en otro orden (el estudiante dice qué es cada una);
* una restricción puede estar multiplicada por un número positivo;
* "a ≥ b" se puede escribir como "-a ≤ -b";
* la no negatividad (x ≥ 0) puede escribirse o no;
* la función objetivo puede estar en otra escala (pesos en lugar de miles de pesos).

Cuando algo no corresponde, el mensaje da una pista sin revelar la respuesta.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional, Sequence

from datos.historias import Historia
from optimizacion.modelo import Problema, desde_dict

OK, ERROR, NOTA = "ok", "error", "nota"

Fila = tuple[tuple[Fraction, ...], str, Fraction]


@dataclass
class Revision:
    """Resultado de revisar un planteamiento.

    Attributes:
        observaciones: Lista de (nivel, mensaje), con nivel "ok", "error" o
            "nota" (aclaración que no cuenta como error), en el orden en que
            conviene leerlas.
    """

    observaciones: list[tuple[str, str]] = field(default_factory=list)

    @property
    def correcto(self) -> bool:
        niveles = [nivel for nivel, _ in self.observaciones]
        return OK in niveles and ERROR not in niveles

    def bien(self, mensaje: str) -> None:
        self.observaciones.append((OK, mensaje))

    def mal(self, mensaje: str) -> None:
        self.observaciones.append((ERROR, mensaje))

    def nota(self, mensaje: str) -> None:
        self.observaciones.append((NOTA, mensaje))


def opciones_de_variables(historia: Historia) -> list[str]:
    """Significados verdaderos y distractores, en orden alfabético para no dar pistas."""
    return sorted([v.significado for v in historia.variables] + [d for d, _ in historia.distractores])


# ---------------------------------------------------------------- normalización

def _normalizar(coeficientes: Sequence[Fraction], sentido: str, b: Fraction) -> Optional[Fila]:
    """Forma única de una restricción, para comparar restricciones equivalentes.

    Pasa todo a "≤" o "=", y divide por el primer coeficiente distinto de cero
    (en las igualdades, además, lo deja positivo). Devuelve None si todos los
    coeficientes son cero.
    """
    coeficientes = list(coeficientes)
    if sentido == ">=":
        coeficientes, b, sentido = [-a for a in coeficientes], -b, "<="
    primero = next((a for a in coeficientes if a != 0), None)
    if primero is None:
        return None
    escala = 1 / abs(primero) if sentido == "<=" else 1 / primero
    return tuple(a * escala for a in coeficientes), sentido, b * escala


def _direccion(coeficientes: Sequence[Fraction]) -> Optional[tuple[Fraction, ...]]:
    """Coeficientes escalados para que el primero no nulo sea 1, sin importar el signo ni el sentido."""
    primero = next((a for a in coeficientes if a != 0), None)
    return None if primero is None else tuple(a / primero for a in coeficientes)


def _es_no_negatividad(coeficientes: Sequence[Fraction], sentido: str, b: Fraction) -> bool:
    """x_j ≥ 0 (o -x_j ≤ 0): ya se asume siempre, así que no cuenta como restricción."""
    no_nulos = [a for a in coeficientes if a != 0]
    if len(no_nulos) != 1 or b != 0:
        return False
    return (sentido == ">=" and no_nulos[0] > 0) or (sentido == "<=" and no_nulos[0] < 0)


def _proporcionales(a: Sequence[Fraction], b: Sequence[Fraction]) -> bool:
    """True si a = k·b para algún k > 0."""
    pares = [(x, y) for x, y in zip(a, b) if x != 0 or y != 0]
    if not pares or any(x == 0 or y == 0 for x, y in pares):
        return False
    k = pares[0][0] / pares[0][1]
    return k > 0 and all(x == k * y for x, y in pares)


# ---------------------------------------------------------------- revisión

def revisar(historia: Historia, problema: Optional[Problema], significados: Sequence[Optional[str]],
            errores_de_escritura: Sequence[str] = ()) -> Revision:
    """Compara el planteamiento del estudiante con el modelo de la historia.

    Args:
        historia: La historia del reto.
        problema: El modelo que escribió el estudiante (None si tiene errores).
        significados: Lo que el estudiante dice que representa cada x_j.
        errores_de_escritura: Errores de validación del modelo, si los hay.

    Returns:
        Una Revision con una observación por cada parte del planteamiento.
    """
    revision = Revision()
    correcto, _ = desde_dict(historia.problema)

    orden = _revisar_variables(historia, significados, revision)
    if errores_de_escritura or problema is None:
        revision.mal("El modelo todavía tiene errores de escritura: " + " ".join(errores_de_escritura))
        return revision
    if orden is None:
        revision.nota("Cuando las variables estén bien definidas, se revisarán el objetivo y las restricciones.")
        return revision
    if problema.n != correcto.n:
        revision.mal(f"Su modelo tiene {problema.n} variables y el enunciado decide {correcto.n} cosas.")
        return revision

    # Columnas del estudiante reordenadas como en la historia: columna i = variable i de la historia.
    columna_de = {i_historia: j for j, i_historia in enumerate(orden)}
    reordenar = lambda fila: [fila[columna_de[i]] for i in range(correcto.n)]

    _revisar_objetivo(historia, correcto, problema, reordenar, revision)
    _revisar_restricciones(historia, correcto, problema, reordenar, revision)
    return revision


def _revisar_variables(historia: Historia, significados: Sequence[Optional[str]],
                       revision: Revision) -> Optional[list[int]]:
    """Revisa qué representa cada variable. Devuelve el índice en la historia de cada x_j, o None."""
    verdaderas = [v.significado for v in historia.variables]
    razones = dict(historia.distractores)
    orden, valido = [], True
    for j, significado in enumerate(significados):
        nombre = f"x{j + 1}"
        if significado is None:
            revision.mal(f"Falta decir qué representa {nombre}.")
            valido = False
        elif significado in razones:
            revision.mal(f"{nombre} = «{significado}»: no es una variable de decisión. {razones[significado]}")
            valido = False
        else:
            orden.append(verdaderas.index(significado))
    if not valido:
        return None
    if len(set(orden)) != len(orden):
        revision.mal("Dos variables representan lo mismo: cada variable debe ser una decisión distinta.")
        return None
    if len(orden) < len(verdaderas):
        revision.mal(f"Faltan variables: en el enunciado se deciden {len(verdaderas)} cosas distintas. "
                     "Relea la pregunta final: ¿qué cantidades hay que encontrar?")
        return None
    revision.bien("Las variables de decisión están bien definidas.")
    return orden


def _revisar_objetivo(historia: Historia, correcto: Problema, problema: Problema, reordenar,
                      revision: Revision) -> None:
    if problema.maximize != correcto.maximize:
        revision.mal("El sentido del objetivo no corresponde. Relea la pregunta: ¿se busca ganar lo más "
                     "posible o gastar lo menos posible?")
    else:
        revision.bien(f"El objetivo es {'maximizar' if correcto.maximize else 'minimizar'}: correcto.")

    coeficientes = reordenar(problema.c)
    if _proporcionales(coeficientes, correcto.c):
        revision.bien("La función objetivo tiene los coeficientes correctos.")
        return
    mal = [historia.variables[i].significado for i in range(correcto.n) if coeficientes[i] != correcto.c[i]]
    detalle = f" Revise el coeficiente de: {', '.join(mal)}." if mal else ""
    revision.mal(f"Los coeficientes de la función objetivo no corresponden: cada uno debe ser lo que aporta "
                 f"a Z una unidad de esa variable ({historia.unidad_objetivo}).{detalle}")


def _revisar_restricciones(historia: Historia, correcto: Problema, problema: Problema, reordenar,
                           revision: Revision) -> None:
    # Se guarda el número de fila original (R1, R2...) para nombrar las que sobran.
    numeradas = [(i + 1, (reordenar(fila), s, b)) for i, (fila, s, b) in
                 enumerate(zip(problema.A, problema.sense, problema.b)) if not _es_no_negatividad(fila, s, b)]
    numero_de = [numero for numero, _ in numeradas]
    propias = [fila for _, fila in numeradas]
    usadas = set()
    for texto, fila, s, b in zip(historia.restricciones, correcto.A, correcto.sense, correcto.b):
        buscada = _normalizar(fila, s, b)
        exacta = next((k for k, (f, s2, b2) in enumerate(propias)
                       if k not in usadas and _normalizar(f, s2, b2) == buscada), None)
        if exacta is not None:
            usadas.add(exacta)
            revision.bien(f"«{texto.enunciado}» está bien planteada.")
            continue
        parecida = next((k for k, (f, _, _) in enumerate(propias)
                         if k not in usadas and _direccion(f) == _direccion(fila)), None)
        if parecida is not None:
            usadas.add(parecida)
            revision.mal(f"«{texto.enunciado}»: los coeficientes están bien, pero revise el sentido de la "
                         "desigualdad (≤, ≥ o =) o el número del lado derecho.")
        else:
            revision.mal(f"«{texto.enunciado}»: no encuentro esta condición en su modelo. Busque en el "
                         f"enunciado qué se dice sobre {texto.recurso} y cuánto le corresponde a cada variable.")
    for k in range(len(propias)):
        if k not in usadas:
            revision.mal(f"Sobra la restricción R{numero_de[k]} de su modelo: no corresponde a ninguna "
                         "condición del enunciado.")
