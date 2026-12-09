# OGR FEM2D v0.0.70

**Spec 018, parte B: el transitorio y la succión en los resultados, las operaciones, la apertura de
OGR Slip2D y el informe.** En `main`, en un mismo commit con la parte C (v0.0.71), como en la 017.

## Lo nuevo

- **El `.h5`** (`results/flow.py`, `results/store.py`; D13, D14): cada triángulo del flujo guarda su
  **contenido de agua θ** y su **grado de saturación Sr = θ/θs** (la retención de su material en la
  presión de su centro; NaN sin retención), campos opcionales (`FLOW_OPTIONAL`): un archivo anterior
  se lee con NaN. Las notas del flujo llevan el tiempo de la fase, su duración, los pasos, el `dt`,
  el agua almacenada y su cambio, y los puntos cuya succión toma un χ. El catálogo del flujo suma
  `water_content` y `saturation`.
- **La historia de un punto** (`queries.history`, `results_query` de tipo `history`) da el tiempo
  de cada fase de un transitorio (`Results.flow_notes`, sin leer los campos).
- **Las operaciones** (D15): `flow_settings` con `transient`, `initial`, `initial_pressure_head`,
  `time_steps` y `step_iterations` (un campo inicial desconocido se niega por su nombre; volver al
  estacionario quita P0); `hydraulic_property_set` con `wc_sat`, `wc_res`, `wc_alpha`, `wc_n` y `mv`;
  `hydraulic_set` con `chi` y `chi_se` (se vuelve a nada con otro χ; `clear: ["chi_se"]`);
  `stage_time` (de la parte A). `docs/operaciones/catalogo.md`, regenerado.
- **La apertura de OGR Slip2D** (D16): la retención de cada material (θs, θr, y el α y la n de la
  retención, los de su función de van Genuchten cuando es esa) y mv = Ss/γw, los de su archivo; su
  transitorio no viene (sus etapas van por los nudos de su malla), y se dice.
- **El informe** (D13): por fase de un transitorio, su tiempo, su duración, los pasos y el `dt`, el
  agua almacenada y su cambio; los puntos cuya succión toma un χ.

## Lo que se encontró (regla 6)

- La historia de un punto no admite las magnitudes del flujo (lee los tensores de la fase); el
  tiempo va en la historia de las magnitudes de siempre. Sin cambio: no lo pide ningún caso.

## Tests

- `tests/test_transient_results_v0070.py` (6): θ y Sr frente a van Genuchten escrita en el test, en
  la presión del centro de cada triángulo; sin retención y en un archivo de antes, NaN; la historia
  con los tiempos; las operaciones, cada una un paso de deshacer; el informe; la apertura de Slip2D.
- `tests/test_flow_results_v0064.py`: la propiedad que trae Slip2D lleva ahora su retención y mv.
- Mutaciones, 4 de 4 atrapadas: Sr con θr; el centro en el primer nudo; el tiempo fuera de la
  historia; mv sin γw.
