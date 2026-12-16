# OGR FEM2D v0.0.168

**Spec 035, parte C (T11 y T12): los contornos especiales en la ventana.**

## Lo nuevo

- **Térmico > Rejillas de temperatura…** (D7, D25): la rejilla (un nombre nuevo añade una), su método
  (sin defecto: «Elija un método») y sus puntos x, y, T; **un paso** de `temperature_grid_set`; «Borrar
  rejilla» se niega mientras un material la usa, y lo dice.
- **Térmico > Climas…** (D19, D25): cada dato del clima con su función del tiempo; la radiación solar
  medida o calculada por el FAO-56 (solo las casillas de la elegida: regla 7); la estabilidad; **un paso**
  de `climate_set`; los valores por defecto (suelo desnudo, a_s, b_s, sin evaporación) en la nota.
- **Térmico > Ajustes térmicos**: el bloque «Sin transferencia de calor» con la temperatura estática (D10)
  y su nota.
- **Térmico > Propiedades térmicas**: «Su temperatura de una rejilla» (D7, D8).
- **Térmico > Añadir condición térmica**: el termosifón (h, su función, la temperatura máxima del aire y
  la diferencia del terreno, sin defecto), el balance superficial (su clima), los factores n de una
  temperatura y la función de h de una convección; **solo las casillas de la clase elegida**.
- **Juntas > Propiedades de las juntas**: el bloque «El calor», con el aislamiento y su conductancia.
- Las dos entradas nuevas del menú Térmico, desactivadas sin modelo, con su consejo de la barra de
  estado y su página de ayuda; todo con `tr()` y su español.

## Comprobado

- La lista de la guía de interfaz para un diálogo: bloques con título, los valores del modelo al abrir,
  solo las casillas que actúan (regla 7), las notas de lo que va con el resultado, los mensajes de
  negativa en el propio diálogo, probado sin pantalla.
- `tests/test_gui_boundaries_v0168.py` (6) y el menú de `test_gui_thermal_v0132.py`: la rejilla y el
  clima en un paso y leídos de nuevo, la negativa de borrar una rejilla usada, la estática, las casillas
  de cada clase de condición, el aislamiento de una junta, el español. **Cuatro mutaciones** (la casilla
  de la estática no leída, los factores n dados con una convección, la conductancia enviada con el
  aislamiento perfecto, la rejilla del material no puesta desde el modelo), cada una hace fallar alguno.

## Suite

La suite entera de las partes C y D juntas (`--jobs 8`, sobre la instantánea en un worktree):
**2942/2943**; el que falló es el intermitente conocido del SSR (`test_during_the_ssr`), en verde solo
(3/3). Las dos partes van en un solo commit, el del árbol que se probó.
