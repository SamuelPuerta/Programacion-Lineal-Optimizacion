# Programación Lineal - Gran M y Simplex Revisado

## Proyecto Final de Optimización

### Samuel Puerta, Juan Pablo Valencia, Guillermo Mejía.

App web con interfaz gráfica. Los dos métodos (Gran M tabular y simplex revisado, ambos con fracciones exactas) son propios; scipy solo se usa en `tests/` para verificar.

## Requisitos e instalación

(Python 3.10+ + Streamlit)

```
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución

```
streamlit run app.py
```

## Pruebas

```
python -m pytest -q tests
```

## Estructura

| Archivo               | Función                                                        |
| --------------------- | -------------------------------------------------------------- |
| `app.py`              | Interfaz (solo renderiza)                                      |
| `modelo.py`           | Problema, validación de entrada, JSON                          |
| `forma_estandar.py`   | Holguras, excesos, artificiales y conversión Min → Max         |
| `reglas.py`           | Reglas de entrada/salida y su justificación (ambos métodos)    |
| `simplex.py`          | Gran M con tablero; devuelve la lista de pasos (sin imprimir)  |
| `simplex_revisado.py` | Simplex revisado con B⁻¹, π = c_B·B⁻¹ y matriz eta             |
| `tablero.py`          | Pivoteo y operaciones de fila                                  |
| `resultado.py`        | Estado final, holguras, óptimos múltiples y degeneración       |
| `comparacion.py`      | Comparación iteración por iteración de los dos métodos         |
| `valor_m.py`          | Números de la forma a + bM (M simbólica)                       |
| `sensibilidad.py`     | Precios sombra, costos reducidos, rangos de c y de LD          |
| `grafico.py`          | Método gráfico interactivo (Plotly) con línea de tiempo (n = 2) |
| `reporte.py`          | Texto y PDF del paso a paso                                    |
| `ejemplos.py`         | Los 7 problemas del enunciado                                  |

## Los dos métodos

Ambos parten de la misma forma estándar y usan las mismas reglas de `reglas.py`
(entra el costo reducido más negativo; sale la fila con la razón mínima y, si
hay empate, la básica de menor índice). Por eso recorren las mismas bases y se
pueden comparar paso a paso:

- **Gran M (tablero):** actualiza el tablero completo en cada iteración.
- **Simplex revisado:** solo guarda B⁻¹ y x_B. Con π = c_B·B⁻¹ calcula los
  costos reducidos, obtiene la columna B⁻¹a_e de la variable que entra y
  actualiza B⁻¹ con una matriz elemental E.

## Método gráfico

Con 2 variables, la pestaña **Método gráfico** usa Plotly (interactivo: zoom,
paneo, tooltips). Un control deslizante de *línea de tiempo* reconstruye el
resultado paso a paso: se añaden las restricciones una por una, la región
factible se va recortando, luego se marcan los vértices con su `Z` y, si hay
óptimo, se traza la recta de isoutilidad y el punto óptimo.

## Dónde modificar

- Regla de entrada/salida de variables: `reglas.py` (afecta a los dos métodos).
- Textos de justificación: `reglas.decidir`.
- Pivoteo del tablero: `tablero.pivotear`; actualización de B⁻¹: `simplex_revisado.matriz_eta`.

Bonificaciones incluidas: los dos métodos con comparación, fracciones exactas, exportar PDF, cargar/guardar JSON.
