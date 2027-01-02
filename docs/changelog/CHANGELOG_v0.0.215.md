# v0.0.215 — Las juntas y el sostenimiento

Fecha: 2027-01-02. Spec 042, parte C (T16–T22). No cambia ningún resultado: todo lo nuevo se pide.

## Qué se encontró

- **Un revestimiento con agua fuera lleva justo p·r** si la interfaz no aguanta tracción: el terreno, en equilibrio con su
  agua, no se mueve, y la interfaz se abre. Si la aguanta, lleva menos, y el reparto sale del anillo delgado, la interfaz y
  Lamé. El caso 100 da las dos cosas con un error que baja con el cuadrado del lado (0.01 % con 16 lados en el cuarto).
- **Un mensaje peor desde la v0.0.213**: al decir «el modelo entero» cuando no hay apoyos, una región que se quedaba sola al
  excavar la otra dejaba de nombrarse. Lo cazó la suite. Ahora el mensaje calla la región solo si es todo el modelo.
- **El factor del muro claveteado baja con la malla** (caso 101): 1.016, 1.000, 0.977 y 0.953 con lados de 1, 0.7, 0.5 y 0.35
  m. La mitad de esa bajada la pone la placa del clavo, que es una fuerza en un solo nudo de una arcilla sin rozamiento; el
  programa no tiene su ancho. Queda en `spec/pendientes.md`. El caso es una comparación y fija la malla de 1 m.

## Qué cambia

- **Cierre máximo de Bandis** en una propiedad de junta (D16, 015-03): kn es la rigidez de la junta sin tensión y crece al
  cerrarse. Vale con cualquiera de los tres criterios. En blanco, la ley de siempre.
- **Muelles a tierra** en un vértice (D14, 037-08), con kx y ky, por fases: *Desplazamientos > Añadir muelle*. El puntal
  que se quita (D15, REP-26) es un muelle que deja de estar en la fase.
- **Corte directo de una junta** en el banco (D18, 022-08): *Análisis > Corte directo de una junta* y `joint_shear_run`, en un
  punto y entre dos bloques, a tensión normal o a abertura controlada.
- **N, V y M de un revestimiento en el tiempo** (D21, 028-09): un punto de historia que está sobre un revestimiento los
  guarda en cada paso. No hay que pedirlo.

## Tests

- `test_joints_bench_v0215.py` (14): Bandis contra su fuente, su tangente y su retorno; los muelles por estática en sus
  fases, en axisimetría y en una fase dinámica; el corte directo, igual al caso 032 en sus seis variantes (1e-9).
- `test_cases_100_v0215.py` (3), el anillo con agua fuera (D17, 016-06).
- `test_dynamic_supports_v0215.py` (5): una carga lenta con bulones de tres clases es la estática (D20, 028-01); las
  historias de un revestimiento, paso a paso.
- `test_case_101_v0215.py`: el muro claveteado, comparado con OGR Slip2D (D19, 020-10).
