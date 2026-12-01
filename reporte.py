"""Reporte del paso a paso en texto plano y en PDF (sirve para los dos métodos)."""
from __future__ import annotations

from typing import Any, Optional

from fpdf import FPDF


def _tabla_texto(encabezado: list[str], filas: list[list[str]]) -> list[str]:
    anchos = [max(len(str(celda)) for celda in columna) for columna in zip(encabezado, *filas)]
    alinear = lambda fila: " | ".join(str(celda).rjust(ancho) for celda, ancho in zip(fila, anchos))
    return [alinear(encabezado), "-+-".join("-" * ancho for ancho in anchos)] + [alinear(f) for f in filas]


def tablero_filas(res: dict[str, Any], paso: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    """Encabezado y filas del tablero de un paso de la Gran M.

    El pivote se marca entre corchetes y la última columna trae la razón de
    cada fila ("-" si no participa en la prueba de la razón mínima).
    """
    nombres = res["names"]
    encabezado = ["Base"] + nombres + ["LD", "Razon"]
    filas = []
    for i, fila in enumerate(paso["T"]):
        celdas = [str(v) for v in fila]
        if paso["enter"] is not None and i == paso["leave"]:
            celdas[paso["enter"]] = f"[{celdas[paso['enter']]}]"
        razon = "-" if not paso["ratios"] or paso["ratios"][i] is None else str(paso["ratios"][i])
        filas.append([nombres[paso["basis"][i]]] + celdas + [str(paso["rhs"][i]), razon])
    filas.append(["Z'(zj-cj)"] + [str(v) for v in paso["d"]] + [str(paso["z"]), ""])
    return encabezado, filas


def revisado_lineas(res: dict[str, Any], paso: dict[str, Any]) -> list[str]:
    """Resumen en texto de una iteración del simplex revisado."""
    nombres = res["names"]
    base = [nombres[j] for j in paso["basis"]]
    lineas = ["Base: " + ", ".join(base),
              "B^-1:"] + ["   [" + ", ".join(str(v) for v in fila) + "]" for fila in paso["B_inv"]]
    lineas += ["x_B = B^-1 b = (" + ", ".join(f"{n}={v}" for n, v in zip(base, paso["xB"])) + ")",
               "c_B = (" + ", ".join(str(v) for v in paso["cB"]) + ")",
               "pi = c_B B^-1 = (" + ", ".join(str(v) for v in paso["pi"]) + ")",
               "zj - cj (no basicas): " + ", ".join(
                   f"{nombres[j]}={d}" for j, d in enumerate(paso["d"]) if j not in paso["basis"]),
               f"Z' = {paso['z']}"]
    if paso["columna"] is not None:
        lineas.append(f"Columna B^-1 a_{nombres[paso['enter']]} = (" + ", ".join(map(str, paso["columna"])) + ")")
    return lineas


def texto(p, res: dict[str, Any], sens: Optional[dict[str, Any]]) -> str:
    """Reporte completo: forma estándar, iteraciones, solución y sensibilidad."""
    metodo = res.get("metodo", "Gran M (tablero)")
    lineas = [f"PROGRAMACION LINEAL - {metodo.upper()}", ""]
    lineas += ["FORMA ESTANDAR"] + res["estandar"] + [""]
    es_revisado = bool(res["steps"]) and "B_inv" in res["steps"][0]
    for paso in res["steps"]:
        lineas.append(f"--- Iteracion {paso['k']} ---")
        lineas += revisado_lineas(res, paso) if es_revisado else _tabla_texto(*tablero_filas(res, paso))
        lineas += [paso["texto"]] + [f"   {op}" for op in paso.get("operaciones", [])] + [""]

    lineas.append(f"ESTADO: {res['status']}")
    if res["status"] == "optimal":
        lineas += [f"{nombre} = {v}" for nombre, v in zip(res["names"], res["x"])] + [f"Z = {res['Z']}"]
        lineas += [f"R{i + 1}: {tipo} = {v}" for i, (tipo, v) in enumerate(res["holguras"])]
    if sens:
        lineas += ["", "SENSIBILIDAD"]
        lineas += [f"R{i + 1}: precio sombra={s}, rango LD={_rango(r)}"
                   for i, (s, r) in enumerate(zip(sens["sombra"], sens["rango_b"]))]
        lineas += [f"x{j + 1}: costo reducido={c}, rango c={_rango(r)}"
                   for j, (c, r) in enumerate(zip(sens["costos"], sens["rango_c"]))]
    return "\n".join(lineas).replace("≤", "<=").replace("≥", ">=")


def _rango(rango) -> str:
    menor, mayor = rango
    return f"[{'-inf' if menor is None else menor}, {'+inf' if mayor is None else mayor}]"


def pdf_bytes(contenido: str) -> bytes:
    """PDF horizontal en fuente monoespaciada para que las tablas queden alineadas."""
    pdf = FPDF(orientation="L")
    pdf.set_auto_page_break(True, 10)
    pdf.add_page()
    pdf.set_font("Courier", size=7)
    for linea in contenido.split("\n"):
        # Las fuentes base de FPDF solo cubren latin-1 (←, ⁻¹ y similares se reemplazan).
        segura = linea.replace("←", "<-").replace("⁻¹", "^-1").replace("·", "*")
        pdf.cell(0, 3.4, segura.encode("latin-1", "replace").decode("latin-1"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
