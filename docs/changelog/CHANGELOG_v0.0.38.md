# OGR FEM2D v0.0.38

**Spec 011, parte H: el camino regularizado en el modelo, el archivo, las operaciones, la ventana y
el resultado** (D22; reglas 2, 3, 7 y 12). En `main`.

## H1: los ajustes (2026-12-07)

**En el modelo** (`model.SolverSettings`) hay tres ajustes nuevos, iguales para todas las fases:
- `regularized`, encendido por defecto;
- `regularized_kappa`, 1.25;
- `regularized_relaxations`, 1000.

Son los del estudio de la G3, los mismos de la fase del motor. `engine()` los pasa a cada fase.
Las reglas del modelo los comprueban: κ > 0 y relajaciones ≥ 1, rechazados por su nombre.

**En el archivo**, el formato pasa a la **versión 6**: las tres claves van en `solver`.
- Un archivo anterior se lee con los valores por defecto del programa, con el camino encendido, que
  el resultado lleva, y se guarda como 6, como hizo la versión 2 con los ajustes.
- La huella del modelo los incluye, así que **un resultado de antes queda obsoleto**, aunque en un
  modelo sin ψ < φ los números no cambien.
- Los archivos de los casos de validación no se tocan: siguen en su versión, y los tests que los
  leen y vuelven a escribir quitan lo de la 6 (`tests/_format.py`, `lines_as_version_5`).

**En las operaciones**, `analysis_configure` toma `regularized`, `regularized_kappa` y
`regularized_relaxations`, desde la línea de órdenes y desde MCP. Lo que decide el resultado (regla
12) dice:
- el camino, con su fuente;
- κ, con la suya («el estudio de la spec 011, G3»);
- las relajaciones, con la suya («el tope de Griffiths y Lane 1999»);
- «dado por el usuario» cuando no son los valores por defecto.

El catálogo de operaciones se ha regenerado.

**En la ventana** (regla 3), Análisis → Ajustes del cálculo tiene un grupo nuevo, «Flujo no asociado
(psi < phi)»: el interruptor, κ y las relajaciones, con su nota y los valores por defecto del
programa. Todo con su traducción (regla 2).

## H2: el resultado (2026-12-07)

- **El `.h5`**: una fase que fue por el camino lleva cómo fue, en un atributo `regularized` (JSON) con
  κ, los η̄, las iteraciones de la carga viscosa, las relajaciones, la sobretensión antes de
  proyectar, el residuo del cierre, y dónde y por qué se paró el camino normal, con sus incrementos.
  Una fase que no convergió tampoco por el camino guarda por qué en `failed` (`regularized`). Los
  dos son opcionales: un archivo de antes se lee como antes.
  - `Results.regularized(k)`, `outcome(k).regularized`, `solution(k)["regularized"]` y
    `failed().regularized`.
- **El cálculo**: la razón de una fase que no converge añade «the regularized path: …», también en
  la fila de una prueba del SSR.
- **El informe**: «fase: camino regularizado» con cómo fue, y «fase: el camino regularizado» con por
  qué no convergió.
- **La operación** `results_get` y **la interpretación** («Camino regularizado», «El camino
  regularizado») lo dicen igual.
- **Los avisos**:
  - **el de la 008 se completa** (RF-14): «… y una fase puede no converger; la que no converge se
    resuelve otra vez por el camino regularizado»;
  - para Hoek-Brown dice que no tiene camino regularizado (D15);
  - el del SSR con ψ < φ dice que una prueba que no converge se intenta otra vez por el camino, que
    no converge por encima del factor asociado.
- **El test que faltaba del aviso de Hoek-Brown** con m_g < m_b (anomalía 8 de la revisión).
- **La ayuda**: un párrafo con el camino, dónde se ajusta y qué leyes lo tienen.

**Los tests**: `tests/test_regularized_model_v0038.py`, 17 tests.
- **Ajustes:** los valores por defecto, el archivo, las reglas del modelo, la huella, la operación y
  la ventana en inglés y en español.
- **Resultado:** el resultado en el `.h5`, en el informe y en la interpretación; los avisos.
- Los tests que fijaban la versión 5 del formato pasan a la 6, a propósito.

Mutaciones: H1, 5 de 5 cazadas; H2, 6 de 6.
