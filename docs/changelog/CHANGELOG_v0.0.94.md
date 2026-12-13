# OGR FEM2D v0.0.94

**Spec 022, parte F2 (T16): Duncan-Chang en el modelo, el archivo, los resultados, el banco y la
ventana.**

## Lo nuevo

- **El material** (D22–D29): la ley `duncan_chang` con `cohesion`, `phi`, `dc_k`, `dc_kur`, `dc_n`,
  `dc_rf`, `dc_ef`, `dc_pa` (101.325 kPa por defecto, D28) y la forma de ν (`dc_poisson`: `constant`,
  con el ν del material, o `bulk`, con `dc_kb` y `dc_m`). Sus reglas: E no hace nada, ni ν con el
  volumétrico, ni Kb y m con ν constante (regla 7); pa o la forma en otra ley tampoco; la regla
  `duncan_chang` del modelo para una variación, un material no drenado, una consolidación, un
  contorno infinito y **la reducción de resistencia** (ni la fuente ni la spec 009 dicen cómo
  reducirla).
- **El archivo, versión 18** (sin claves nuevas): la ley solo en un archivo de la 18.
- **La traducción** al motor, con φ en radianes; un parámetro que falta es `material_incomplete`.
- **Con el resultado** (regla 12): pa con su defecto, la forma de ν, **el esquema del escalón y que
  el resultado depende del número de escalones**; la ley en el informe.
- **La operación** `material_set`: la ley quita E, la forma volumétrica quita ν; de vuelta a otra
  ley, pa y la forma vuelven a su defecto.
- **Los resultados**: el factor de resistencia de Duncan-Chang es el de Mohr-Coulomb con su c y su
  φ (su ec. 6); su primera variable de estado (qmax) **no se lee como la marca de rotura** de la
  caída frágil (solo marcan las leyes `brittle`).
- **La ventana**: Propiedades > Definir materiales, «Duncan-Chang (hiperbólico)», con su página, la
  forma de ν (Kb y m solo con el volumétrico) y E, las variaciones y el SSR deshabilitados con ella.

## Lo encontrado

- **El factor de resistencia leía la primera variable de estado de cualquier ley como la marca de
  rotura** (`results/queries.py`): con Duncan-Chang, qmax > 0 habría juzgado cada punto con una
  resistencia residual que no tiene. Ahora solo marcan las leyes con `brittle`.

## Comprobado

- `tests/test_duncan_chang_model_v0094.py` y `tests/test_gui_duncan_chang_v0094.py`.
