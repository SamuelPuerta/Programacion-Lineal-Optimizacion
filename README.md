# Programación lineal paso a paso: Gran M y simplex revisado

Proyecto final del curso de Optimización, Departamento de Ingeniería de Sistemas, Universidad de Antioquia.

**Integrantes:** Samuel Puerta, Juan Pablo Valencia y Guillermo Mejía.

**Aplicación desplegada:** [programacion-lineal-optimizacion.streamlit.app](https://programacion-lineal-optimizacion.streamlit.app/)

**Video Demo:** [Ver el video de demostración en Google Drive](https://drive.google.com/file/d/1OJ7qF6qyzqNoe1jCl3MMPTsf7V7-yneK/view?usp=sharing)

## De qué se trata

La aplicación resuelve problemas de programación lineal y, sobre todo, muestra cómo se llega a la respuesta. El usuario escribe el problema, elige el método y recorre cada iteración: qué variable entra a la base, por qué entra, cuál sale, cuál es el pivote y cómo queda el tablero siguiente.

Los dos métodos, la **Gran M** (con tablero) y el **simplex revisado** (con la matriz B⁻¹), fueron programados por el equipo. Las librerías de optimización como SciPy solo se usan en las pruebas automáticas para comprobar que los resultados son correctos, nunca para producirlos.

Todas las cuentas se hacen con fracciones exactas, así que la aplicación muestra 2/5 y no 0.4000001.

## Qué ofrece

| Lo que pide el enunciado | Cómo lo cumple la aplicación |
| --- | --- |
| Recibir y validar el problema | Max o Min, hasta 15 variables y 15 restricciones, con ≤, ≥ o = y lados derechos de cualquier signo. El problema se escribe como texto o se edita en una tabla. Los campos vacíos, los valores no numéricos y las dimensiones inconsistentes se avisan con mensajes claros. |
| Método propio | Gran M con tablero y simplex revisado, con fracciones exactas y la M tratada como símbolo, no como un número grande. |
| Solución directa o paso a paso | El usuario elige el modo. El paso a paso muestra la forma estándar y cada iteración con la variable que entra, la prueba de la razón mínima, la variable que sale, el pivote, el tablero (o B⁻¹, π y la matriz E en el revisado) y las operaciones de fila, cada decisión explicada en palabras. Incluye una guía de lectura, leyendas de colores y el modo **Pon a prueba**, en el que el estudiante decide qué variable entra y cuál sale antes de ver la respuesta. |
| Solución óptima | Valor de cada variable, valor de Z y holgura o exceso de cada restricción, indicando si la restricción está activa. |
| Método gráfico | Con dos variables: región factible sombreada, restricciones con nombre, vértices con su Z y recta de isoutilidad en el óptimo, con una línea de tiempo que la construye paso a paso y termina mostrando el **recorrido del simplex**: los vértices que visita el método, numerados por iteración. Con más de dos variables avisa que no aplica. |
| Análisis de sensibilidad | Precios sombra, costos reducidos, rangos de los coeficientes de Z y de los lados derechos, con su interpretación y un simulador de cambios. |
| Casos sin solución única | Mensajes claros para problemas infactibles, no acotados, con óptimos múltiples o degenerados. |
| Interfaz gráfica | Aplicación web con tarjetas, pestañas y modo claro u oscuro. En el paso a paso, las tarjetas de justificación van en cuadrícula con un color por acción, cada iteración entra con una transición suave, la fila y la columna bajo el cursor se iluminan y la columna de variables básicas queda fija al desplazarse. Trae **ejemplos con historia**: situaciones reales contadas en palabras que el estudiante debe plantear por su cuenta (variables, objetivo y restricciones). La app revisa el planteamiento, acepta formas equivalentes y explica cada error; también se puede ver el planteamiento correcto para compararlo con el propio intento. |

**Bonificaciones incluidas:** los dos métodos con una pestaña que compara sus iteraciones y el trabajo que hace cada uno, fracciones exactas en todo el paso a paso, exportación del paso a paso a PDF y carga y guardado de problemas en JSON.

## Requisitos

- Python 3.10 o superior.
- Las librerías de `requirements.txt` (Streamlit, Plotly, pandas, fpdf2 y, solo para las pruebas, SciPy y pytest).
  La versión de Streamlit está fija en la 1.67, que es con la que se probó la interfaz: una versión distinta podría cambiar algunos colores o estilos.
- Conexión a internet solo para la fuente monoespaciada del tablero (Fira Code). Sin conexión, la app funciona igual y usa la fuente monoespaciada del sistema.

## Instalación

Desde la carpeta del proyecto se crea un entorno virtual, que es una copia aislada de Python para que las librerías no se mezclen con las de otros proyectos, y luego se instalan las dependencias.

En Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

En Linux o macOS:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```
streamlit run app.py
```

El navegador abre la aplicación en `http://localhost:8501`. La versión publicada está disponible sin instalar nada en [programacion-lineal-optimizacion.streamlit.app](https://programacion-lineal-optimizacion.streamlit.app/).

## Uso rápido

1. Escribir el problema en el cuadro de texto y pulsar **Interpretar y resolver**, o cargar uno de los siete ejemplos del enunciado desde la barra lateral. Por ejemplo:

   ```
   max Z = 50x1 + 80x2
   2x1 + x2 <= 100
   x1 + 3x2 <= 90
   x2 <= 40
   ```

   Se aceptan `<=`, `>=`, `=`, `≤`, `≥`, fracciones como `2/5`, decimales con punto o coma y las palabras "s.a." o "sujeto a". La no negatividad se asume siempre.
2. Revisar la **interpretación** del modelo y elegir el **método** y el **modo**.
3. Recorrer las pestañas: **Paso a paso**, **Método gráfico**, **Sensibilidad**, **Comparar métodos** y **Exportar**.
4. Para practicar, activar el modo **Pon a prueba** en el paso a paso, o cargar un **ejemplo con historia** desde la barra lateral.
5. Cambiar entre modo claro y oscuro con el botón **Claro / Oscuro** de la esquina superior derecha. La elección se guarda en la dirección de la página (`?tema=oscuro`).

El paso a paso completo, con capturas de dos problemas resueltos, está en el [manual de usuario](manual/manual_usuario.pdf).

## Diseño de la interfaz

- **Colores por tema:** todos los colores se definen como variables en `interfaz/estilos.py` (`PALETAS`). El modo
  claro usa un fondo papel cálido y tarjetas marfil, sin blanco puro, para no encandilar. El oscuro usa un fondo
  pizarra y texto blanco roto, sin negro ni blanco puros.
- **Contraste:** el texto de las celdas resaltadas del tablero (columna que entra, fila que sale y pivote) tiene un
  contraste de al menos 7:1 en los dos temas, el nivel más alto de las pautas de accesibilidad WCAG. Los
  resaltados llevan además una etiqueta (↓ entra, ← sale) para no depender solo del color.
- **Números:** las cifras y los términos con M del tablero usan una fuente monoespaciada con cifras del mismo ancho,
  para que las columnas queden alineadas.
- **Movimiento:** las transiciones duran 250 ms y se desactivan si el sistema tiene activada la opción de reducir
  el movimiento.
- **Rendimiento:** los resultados de cada problema se guardan en memoria, así que navegar por las iteraciones no
  vuelve a resolverlo. Una interacción típica responde en menos de 100 ms.

## Pruebas

El proyecto incluye 75 pruebas automáticas en la carpeta `tests/`. Se ejecutan con:

```
python -m pytest -q tests
```

Las pruebas revisan los siete problemas del enunciado, comparan cientos de problemas aleatorios con SciPy, comprueban que los dos métodos recorran las mismas bases, verifican los precios sombra y los rangos resolviendo de nuevo con datos un poco cambiados, y simulan a un usuario recorriendo la interfaz.

## Estructura del proyecto

La carpeta del proyecto se organiza en tres bloques de código: el motor de optimización, la interfaz y los datos de ejemplo.

| Archivo o carpeta | Para qué sirve |
| --- | --- |
| `app.py` | Página principal: organiza la entrada, el resultado y las pestañas. |
| `optimizacion/` | Motor propio: modelo, métodos simplex, sensibilidad y salidas. |
| `optimizacion/modelo.py` | Representación del problema, validación de la entrada y lectura o escritura en JSON. |
| `optimizacion/entrada_texto.py` | Lectura del problema escrito como texto. |
| `optimizacion/forma_estandar.py` | Conversión a forma estándar: holguras, excesos, artificiales y paso de Min a Max. |
| `optimizacion/reglas.py` | Reglas para elegir la variable que entra y la que sale, con su justificación. Las comparten los dos métodos. |
| `optimizacion/simplex.py` | Método de la Gran M con tablero. |
| `optimizacion/simplex_revisado.py` | Simplex revisado con B⁻¹, π = c_B·B⁻¹ y la matriz E. |
| `optimizacion/tablero.py` | Pivoteo y operaciones de fila. |
| `optimizacion/resultado.py` | Lectura del resultado final: infactible, no acotado, óptimos múltiples y degeneración. |
| `optimizacion/valor_m.py` | Números de la forma a + bM, con M como símbolo. |
| `optimizacion/sensibilidad.py` | Precios sombra, costos reducidos y rangos. |
| `optimizacion/comparacion.py` | Comparación de los dos métodos: mismo recorrido y trabajo por iteración de cada uno. |
| `optimizacion/grafico.py` | Método gráfico interactivo con Plotly (solo para dos variables). |
| `optimizacion/reporte.py` | Reporte del paso a paso en texto y PDF. |
| `datos/ejemplos.py` | Los siete problemas del enunciado. |
| `datos/historias.py` | Ejemplos con historia: el enunciado en palabras, su modelo y la lectura de la solución. |
| `interfaz/` | Estilos y temas, notación (fracciones y LaTeX), componentes, secciones de la página y el modo Pon a prueba. |
| `interfaz/planteamiento.py` | Revisión del reto de planteamiento: compara el modelo del estudiante con el de la historia. |
| `tests/` | Pruebas automáticas. |
| `manual/` | Manual de usuario en PDF. |

## Documentación

El [manual de usuario](manual/manual_usuario.pdf) explica, con capturas de pantalla, cómo usar la aplicación de
principio a fin. Al leerlo, el usuario encuentra:

1. **Introducción:** para qué sirve la aplicación y qué problemas puede resolver.
2. **Cómo abrir la aplicación:** instalación y puesta en marcha en pocos comandos.
3. **Recorrido por la interfaz:** la barra lateral, cómo escribir o editar el problema, la interpretación del
   modelo, la elección del método y del modo, el resultado y las pestañas.
4. **Ejemplo 1, maximización con dos variables:** cómo ingresarlo, leer el resultado, recorrer el paso a paso con
   sus resaltados y tarjetas, y ver el método gráfico con el recorrido del simplex.
5. **Ejemplo 2, minimización con simplex revisado:** un problema con igualdad, restricción de mayor o igual y lado
   derecho negativo; la forma estándar, las iteraciones con B⁻¹, la sensibilidad y la comparación de métodos.
6. **Practicar:** el modo Pon a prueba y el reto de planteamiento con ejemplos con historia.
7. **Casos especiales y mensajes de error:** qué muestra la aplicación cuando el problema es infactible, no
   acotado, tiene óptimos múltiples o es degenerado, y cuando está mal escrito.
8. **Guardar y exportar:** el paso a paso en PDF y el problema en JSON.
9. **Problemas frecuentes:** qué hacer si algo falla al abrir o al usar la aplicación.
10. **Recomendaciones finales:** cómo sacarle el mayor provecho para aprender el método.

## Video de demostración

[Ver el video de demostración en Google Drive](https://drive.google.com/file/d/1OJ7qF6qyzqNoe1jCl3MMPTsf7V7-yneK/view?usp=sharing)
