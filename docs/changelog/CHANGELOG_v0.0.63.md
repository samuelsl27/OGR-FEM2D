# OGR FEM2D v0.0.63

**Spec 017, parte A: el flujo estacionario sobre la malla de la fase y sus presiones en el
análisis.** En `main`; no toca el motor ni `rust/` (D16): el motor ya recibía una presión por punto
desde la 010.

## Lo nuevo

- **El modelo del flujo** (`model/model.py`; D3–D5, D8, D9, D11): el método `fem` del material
  (`PORE_FEM`, el `FEM_SEEPAGE` del núcleo); su **propiedad hidráulica** (`Hydraulic`: Ks sin
  defecto, K2/K1, el ángulo de K1 y la función k(ψ) del núcleo con sus parámetros: constante por
  defecto, Brooks y Corey, Fredlund y Xing, Gardner, van Genuchten y la tabla del usuario; el
  *Simple*, no); las **condiciones del flujo** (`FlowCondition`: altura total, altura de presión,
  presión nula, caudal en un vértice, infiltración en un tramo y desconocida, con un valor por fase y
  la casilla de cara de rezume en un caudal); los **ajustes** (`FlowSettings`, los del núcleo); las
  **secciones de descarga** (`DischargeSection`). Cuatro reglas nuevas (`hydraulic`,
  `flow_condition`, `flow`, `discharge_section`), con su frase y su traducción.
- **El archivo, versión 12**, que lee la 11 sin flujo; la huella con el flujo solo cuando algún
  material lo usa (sin él, el modelo guarda su huella); las secciones de descarga, siempre fuera (no
  cambian ningún número).
- **El flujo sobre la malla** (`model/flow.py`, `docs/motor/flujo.md`): la malla del flujo de la fase
  (el triángulo de seis nudos en cuatro de tres; las copias de una junta, un nudo), las condiciones
  en los nudos con su prioridad (el vértice sobre el tramo, una altura sobre la desconocida y sobre
  un caudal, dos alturas en un nudo, error), la propiedad de cada material, el solver no saturado del
  núcleo con los ajustes del modelo y la presión de cada punto de integración (lineal en su
  sub-triángulo). Una fase con los datos de la anterior toma su resultado.
- **Las presiones en el análisis** (`model/water.py`, `translate.to_engine_with_flow`; D6): u =
  máx(p, 0) en los materiales `fem`, los puntos cortados contados; el peso saturado donde p > 0; lo
  que decide el flujo, con el resultado (`translate.flow_values`, regla 12).
- **Las operaciones** (adelantadas de la parte B, porque el censo de la suite pide una por edición
  pública): `hydraulic_property_set`, `flow_condition_set`, `flow_condition_delete`,
  `flow_condition_stage`, `flow_settings`, `discharge_section_set` y `discharge_section_delete`;
  `hydraulic_set` admite el método `fem`.
- Lo que se niega, con su motivo: ninguna altura (RF-3), un material activo sin propiedad hidráulica
  (D8), dos alturas en un nudo, la axisimetría hasta que la traiga el núcleo (D2) y el campo
  gravitatorio con la superficie real con un material de flujo que pesa saturado.

## Lo que se encontró (regla 6)

- **El campo gravitatorio con la superficie real (`TI-GRAV`) no puede partir la columna de un
  material de flujo que pesa saturado**: la columna se parte en los niveles freáticos de la 010, y la
  superficie libre del flujo no es uno de ellos (habría que resolver el flujo antes y seguir su
  isolínea p = 0 por la vertical). Se niega con su motivo, sin inventar un criterio. Ningún caso de
  la spec lo pide (SLP-36 carga el peso desde cero).
- **El mutante «el último sub-triángulo» no se puede atrapar y no es un fallo**: con la regla de tres
  puntos del triángulo de seis nudos los puntos están en sus nudos intermedios, y el sub-triángulo
  central (3, 4, 5) los contiene a los tres.

## Lo medido

- **La columna con flujo vertical** (T6, 44 nudos en el contorno): p y σ′v frente al equilibrio, a
  1e-12 hacia abajo, hacia arriba y sin flujo.
- **El dique de Charnyi** con la malla gruesa de los tests (64 nudos en el contorno, 128 triángulos):
  con Gardner a = 1e4, n = 5, el caudal a +3.5 % del de Charnyi (el caso 040 fija su malla en la
  parte D); con k(ψ) constante, +43 %: la zona sobre la superficie libre conduce entera.

## Tests

- `tests/test_flow_model_v0063.py` (12): el archivo, la 11 sin flujo, la huella, las reglas, las
  ediciones, las fases, los contornos y los vértices, las operaciones.
- `tests/test_flow_solve_v0063.py` (18): la malla del flujo, el flujo 1D exacto con T3 y T6 y con una
  junta, el campo lineal con el tensor girado, capas en serie y en paralelo, el balance, las
  condiciones, las negativas y las fases.
- `tests/test_flow_coupling_v0063.py` (11): la columna, sin gradiente = el nivel freático (p y los
  desplazamientos), el peso saturado, la succión, el punto en su triángulo, nada cambia sin flujo,
  `TI-GRAV`, la regla 7 y la 12.
- `tests/_flow.py`: el rectángulo, la columna y el dique.
- Los censos de la suite al día: las reglas, las ediciones con su operación, el catálogo, la versión
  12 del archivo (`tests/_format.py`, `as_version_11`).
- Mutaciones, 16 de 17 atrapadas y la que no, equivalente (en `tasks.md`).
