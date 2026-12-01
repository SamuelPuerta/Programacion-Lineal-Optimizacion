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

## Cómo se usa

1. **Escriba el problema** en el cuadro de texto y pulse *Interpretar y resolver*,
   o edítelo en la tabla (ahí se agregan o quitan variables y restricciones).
   Una restricción por línea, o separadas por `;`:

   ```
   max Z = 50x1 + 80x2
   2x1 + x2 <= 100
   x1 + 3x2 <= 90
   x2 <= 40
   ```

   Se aceptan `<=`, `>=`, `=`, `≤`, `≥`, fracciones (`2/5`), decimales con punto
   o coma y las palabras "s.a." o "sujeto a". La no negatividad se asume.
2. **Revise la interpretación** (el modelo se muestra como en un libro) y elija
   el **método** (Gran M o simplex revisado) y el **modo** (solución directa o
   paso a paso).
3. **Recorra las pestañas:**
   - *Paso a paso:* forma estándar explicada y un navegador de iteraciones
     (anterior / siguiente). En cada una se resaltan la columna que entra, la
     fila que sale y el pivote, con tarjetas que justifican cada decisión y las
     operaciones de fila. En el revisado se ven B⁻¹, x_B, π, la columna B⁻¹a_e
     y la matriz E.
   - *Método gráfico*, *Sensibilidad* (con un simulador de cambios en el lado
     derecho), *Comparar métodos* y *Exportar* (PDF y JSON).

**Tema claro u oscuro:** se cambia con el botón ☀️ Claro / 🌙 Oscuro de la
esquina superior y queda guardado en la URL (`?tema=oscuro`). El modo claro
usa un fondo marfil en lugar de blanco puro para no encandilar; el oscuro
sigue la recomendación de Material Design (gris #121212 y texto blanco roto,
no negro ni blanco puros). En ambos los colores cumplen contraste WCAG AA y
los resaltados llevan además una etiqueta (↓ entra, ← sale) para no depender
solo del color.

## Pruebas

```
python -m pytest -q tests
```

## Estructura

| Archivo               | Función                                                        |
| --------------------- | -------------------------------------------------------------- |
| `app.py`              | Página principal: organiza la entrada, el resultado y las pestañas |
| `interfaz/`           | Estilos, notación (fracciones, LaTeX), componentes y secciones |
| `entrada_texto.py`    | Lee un problema escrito como texto (y lo vuelve a escribir)    |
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
