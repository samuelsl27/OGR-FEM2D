# OGR FEM2D v0.0.109

**Spec 025, parte D (T9 y T10): el caso 067 y el cierre.** La spec queda hecha (v0.0.106 a
v0.0.109) para el OK de la propietaria, con D1–D24 y «Los RF, uno a uno».

## Lo nuevo

- **El caso 067**, «Biaxiales de roca diaclasada: el plano de debilidad» (`validacion/casos/067-…`),
  escrito antes de medir (T0b): 58 variantes en el banco con el cortante libre, contra la menor de
  la (4.42) de Jaeger, Cook y Zimmerman (2007) para cada familia y la de la matriz (4.45) o
  Hoek-Brown (2002), en forma cerrada (`tests/_jointed_rock_025.py`): la Fig. 4.18 de la fuente con
  sus dos confinamientos (leídos con la errata de sus rótulos), los datos de T07a §9.6 con una
  familia y con dos perpendiculares, un plano de Barton-Bandis, una matriz de Hoek-Brown y el
  residual de un plano (en la probeta: lo marca el solver). Tolerancia 10⁻⁶.
- El estudio (`spec/completed/025-roca-diaclasada/comprobaciones/estudio_067.py` y su `.txt`) y el
  test de la suite (`tests/test_case_067_v0109.py`, con `tests/_case_067.py`).
- La spec, el plan de desarrollo, la tabla de fuentes de `Bibliografia/00_LEEME.md` (JCZ §3.5 y
  §4.9, con la errata de la Fig. 4.18; de Souza Neto et al. §6.3 y §16.4–16.6) y S06 (*Define
  Ubiquitous Joints*, con destino), al día.

## Lo encontrado

- **El caso cumple con mucho margen**: el peor error, 9.2·10⁻¹³ en el punto (la bisección de la
  referencia de Barton-Bandis) y 2.1·10⁻¹¹ en la probeta de T6 y de Q8 (la tolerancia de su
  Newton), frente a 10⁻⁶; en el residual, la meseta tras la caída es la resistencia residual a
  7.4·10⁻¹⁶ y ningún escalón queda por encima del pico. En todas, el último escalón plastifica por
  el mecanismo de la referencia (la roca o la familia).
- **Q8 con una matriz de Hoek-Brown no se ensaya**: Hoek-Brown solo está validado con T6 (008,
  D12) y la roca diaclasada hereda lo de su matriz (D16).
- Un test de tiempos de la interpretación (`test_gui_interpret_v0015.py`, caso 005) se pasa de su
  segundo en este equipo mientras otras sesiones lo cargan, **también con el código de la
  v0.0.105** (medido el 2026-12-14: 1.28–1.33 s en las dos): no es de esta spec. En la suite
  entera, con menos carga, pasó.

## Comprobado

- La suite entera: **2276 de 2276** (`--jobs 8`).
- `tests/test_case_067_v0109.py` (3): todas las variantes en el punto, con su mecanismo; el
  residual en la probeta; cuatro variantes en la probeta de T6 y dos también con Q8.
