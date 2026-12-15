# OGR FEM2D v0.0.128

**Spec 028, parte E (T15 y T16): los casos 070 a 074 y el cierre.**

## Lo nuevo

- **Los casos**, cada uno construido por el programa como lo haría un ingeniero (contornos, material,
  condiciones, ajustes dinámicos, funciones, cargas, contornos dinámicos y puntos de control),
  mallado con la malla mapeada y las divisiones de su caso (regla 9), calculado con el motor
  compilado en su archivo de resultados y sus historias leídas como las lee la ventana
  (`tests/_case_070_074.py`). Los modelos, guardados en la carpeta de cada caso para abrirlos en el
  programa (`modelo.ogrfem2d`, o `modelo_a`, `_b` y `_c` en las variantes).
- **Todos cumplen**, dentro de las tolerancias escritas antes de medir (T0b) con el prototipo de una
  dimensión:

  | Caso | Ficha | Medido | Tolerancia |
  |---|---|---|---|
  | 070, la columna que cae por su peso | DYN-01 | periodo 0.022 %, mínimo 0.015 %, historia 0.12 % del mínimo | 0.2 %, 0.5 %, 0.5 % |
  | 071, la barra con velocidad inicial | DYN-02 | meseta 0.001 %, periodo 0.12 %, media cuadrática 3.1 % | 0.5 %, 0.5 %, 5 % |
  | 072, el elemento sobre muelles | DYN-08 | 3.9·10⁻⁵, 3.5·10⁻⁵ y 3.5·10⁻⁵ (A, B, C) | 0.5 % |
  | 073, la onda de corte | DYN-10 | llegada 0.14 %; niveles a 0.08 % de U (A) y 0.03 % (B) | 1 %, 1 % de U |
  | 074, la voladura en la cavidad esférica | DYN-14 | media cuadrática 0.24, 0.29, 0.83 %; máximo 1.2, 1.5, 3.8 % | 1.5 %, 5 % |

  Los errores son los que estimó el prototipo (070, 0.15 %; 071, 2.8 %; 073, 0.12 %; 074, 0.11 a 0.82
  % y 1.4 a 3.5 %): la malla y el paso, no el programa.
- **El cierre**: «Los RF, uno a uno» en la spec; el «Seguimiento» de los cinco casos y de las 18
  fichas `VER-DYN` (las cinco medidas; DYN-03 y DYN-09, en la suite; las demás, fuera por D28); el
  plan de desarrollo.

## Lo encontrado

- **071, el máximo del error en los frentes, 22 %** (el prototipo daba 18 %): la velocidad salta en
  el frente y una malla no representa un salto; la historia oscila detrás de él. El caso compara la
  meseta, el periodo y la media cuadrática, y el máximo se anota (como decía su ficha antes de medir).
- **074 tarda minuto y medio** (4320 T6, 800 pasos): la matriz se factoriza una vez y cada paso es una
  sustitución; es el caso más largo de la spec.
- **RF-5, en parte**: ningún test dinámico lleva bulones ni juntas. Pasan por el mismo camino que las
  leyes plásticas y las vigas (sus fuerzas internas entran como las de cualquier grupo), pero no está
  comprobado. Se deja a la propietaria.

## Tests

- `tests/test_cases_070_074_v0128.py` (7): cada caso contra su solución cerrada y sus tolerancias,
  leídas de su `esperado.json`; los archivos de los modelos son los modelos; la malla de cada caso.

**Mutaciones** (por un script, cada una hace fallar un test): (1) la masa del terreno con g = 1; (2)
el contorno absorbente sin su amortiguador de corte; (3) la velocidad inicial dejada fuera.

## Versión

0.0.128 en `ogr_fem2d/__init__.py` y `pyproject.toml`. Las partes C, D y E van en un commit: la suite
entera de la parte C encontró, antes de su commit, la leyenda sin velocidades (v0.0.127, «Lo
encontrado»).

---

© 2026 Samuel Sáez López — UPCT — AGPL-3.0-or-later
