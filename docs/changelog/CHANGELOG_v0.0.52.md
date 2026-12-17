# OGR FEM2D v0.0.52

**Spec 014, parte D: los casos 027 a 029 y el cierre.** En `main`; no toca `rust/`.

## Lo nuevo

- **Caso 027, VER-STR-12** (validación): el bulón de fricción arrancado con 53, 84 y 87 kN del bloque
  de la ficha (roca elástica, borde superior fijo), frente a la barra con interfaz sobre roca rígida
  en forma cerrada (`spec/completed/014-bulones/comprobaciones/barra_interfaz.py`). Malla 8 × 24 T6 por
  su estudio: N a 0.006 % de F (tolerancia 1 %), la cabeza a +0.034 a +0.046 % (tolerancia 2 %; la
  cesión de la roca, que el refinamiento no quita, estimada en 0.1 %); la zona deslizante, la de la
  solución.
- **Caso 028, VER-STR-20** (validación): el bulón adherido con interfaz elástica (k = 13 882 MN/m/m)
  arrancado con 0.1 MN; malla 16 × 48 más fina hacia la superficie por su estudio: q a 0.15 % de q(0)
  y la cabeza a 0.15 % (tolerancias del 2 %; la roca, estimada por debajo del 1 %). La ley de Farmer
  de la ficha es la misma ecuación con sus números redondeados: 5.5 % por debajo en la cabeza,
  comparación.
- **Caso 029, VER-STR-21** (comparación, elegida por la propietaria): los 72 bulones (18 en el cuarto)
  anclados y adheridos, con dos mallas, frente al refuerzo repartido deducido aquí
  (`comprobaciones/carranza_torres.py`).
- `docs/motor/bulones.md`, las fichas VER-STR-12, -20 y -21 con su «Seguimiento», S06 (duda 1), el
  plan de desarrollo y la hoja de ruta.

## Tests

- `tests/test_cases_027_029_v0052.py` (3): los tres casos con sus mallas; Rust = referencia en el 027.
  Mutaciones, 3 de 3: la interfaz un 4 % más rígida, EA un 5 % mayor, la placa del repartido en el
  anclaje.
- `tests/test_validation_cases_v001.py`: los tres casos, fuera de PENDING.

## Lo que se encontró (regla 6)

- **Caso 029, anclados: la diferencia con el repartido es menor que la banda escrita antes de medir.**
  T −1.4 % y −5.3 %, ur(a) +0.4 % y +2.4 % con 24 × 36 y 48 × 72, frente a la banda de −10 % a −30 %
  y de +3 % a +15 %. El signo y la causa son los estimados (la fuerza puntual de cada extremo en 2D:
  la diferencia crece al refinar, sin converger), pero la estimación de la flexibilidad local (con R
  la mitad de la separación y h una décima) la exageró; el programa de referencia dio −22 % (P04) con
  su malla. **No se ha cambiado la banda**: se llevó a la propietaria, que el 2026-12-08 aceptó el
  hallazgo tal como está (la banda queda como registro de lo estimado; el caso, comparación).
- **Caso 029, adheridos**: dentro del bulón la solución discreta tiende a la repartida al refinar (a
  tres cuartos de su longitud, +9 %, +1.9 % y +0.4 % con tres mallas); en sus extremos, donde la
  repartida pone un salto (la placa y el anclaje), cae con la malla (la cabeza, −22 %, −25 % y −41 %):
  fuerzas puntuales en 2D, la razón de la comparación.
- **La reproducción de STR-12 en el programa de referencia** (la figura 12.7 de la ficha, 9, 14.6 y
  15.2 mm) queda por debajo de la solución cerrada (9.95, 15.78 y 16.56 mm), que el caso 027 sigue a
  0.05 %; es una lectura de su gráfico, no un valor esperado.
