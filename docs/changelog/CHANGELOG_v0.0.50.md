# OGR FEM2D v0.0.50

**Spec 014, parte B: los bulones en el modelo, el archivo, la traducción, las operaciones y los
resultados.** En `main`; no toca `rust/`.

## Lo nuevo

- **El modelo** (`model/model.py`, `docs/modelo/formato.md`): `BoltProperty` (el tipo, E, el diámetro
  o el área, la capacidad y la residual, la separación fuera del plano, la rigidez y la resistencia
  de la interfaz, la placa, el tramo adherido de un anclaje, el pretensado y su modo; los valores por
  defecto de la referencia) y `Bolt` (la propiedad de la cabeza a la cola, sus fases, la fuerza de
  arranque y sus factores, el nombre y el patrón); sus reglas (`bolt_property`, `bolt`).
- **El archivo**, versión 9, que lee la 8 (sin bulones) y la escribe como 9; **la huella** con los
  bulones solo cuando los hay (un modelo sin ellos conserva la que tenía), sin sus nombres ni sus
  patrones.
- **El patrón** (`model/bolts.pattern`, D7): cabezas cada separación a lo largo de un tramo, sin
  repetir la del cierre de un contorno cerrado (72, no 73); normal al segmento (en un vértice, la
  bisectriz; en un arco, radial), radial desde un punto o con un ángulo; hacia el terreno de la fase
  de instalación, o invertido.
- **La traducción** (`model/bolts.engine_bolts`, `translate.to_engine`): cada bulón sobre la malla
  guardada, sus números por metro (D6), sus fases y su fuerza de arranque; un bulón fuera de la malla
  se rechaza con su nombre; los problemas del motor nombran el bulón; lo que decide el resultado
  dice la separación, la compresión elástica, el modo del pretensado y la placa (regla 12).
- **Las operaciones** (`docs/operaciones/catalogo.md`): `bolt_property_set`, `bolt_property_delete`,
  `bolt_add`, `bolt_pattern_add`, `bolt_edit` (con las fases y la fuerza de arranque),
  `bolt_delete`, `bolt_ungroup`; y `bolt_forces`, las fuerzas por bulón de una fase.
- **Los resultados** (`results/store.py`, `results/bolts.py`, `docs/resultados/formato.md`): los
  bulones de cada fase en el `.h5`, por metro como el motor; leídos **por bulón** (× separación) y con
  tracción positiva (`conventions.user_bolt`, el único sitio); el informe con su sección.

## Tests

- `tests/test_bolts_model_v0050.py` (14): las reglas; las fases y lo que se conserva al insertar y
  borrar fases; la propiedad en uso, el desagrupar y la fuerza de arranque; el patrón (72 alrededor
  del hueco, radiales y hacia la roca; un tramo abierto, una esquina, radial, ángulo, invertido); el
  archivo 9 y la lectura de la 8; la huella (la de la v0.0.49 sin bulones, y lo que la mueve); cada
  tipo traducido, los números por metro, la fuerza de arranque por metro, los errores con nombre, lo
  que decide; la regla 7 (la separación mueve el número, y dos bulones cada dos metros son uno por
  metro); las operaciones, cada una un paso; el `.h5`, `bolt_forces` y el informe.
- Al día con la versión 9 los tests de los archivos anteriores (`_format.py` con `as_version_8` y las
  líneas de la 9, los casos releídos y reescritos, y las
  aserciones de la versión), el censo de las ediciones, la tabla de las reglas del modelo, el
  catálogo y las traducciones de los pasos de deshacer.
- `tests/test_bolts_engine_v0049.py`: el signo de τ en un arranque (D3).
- **Mutaciones**, 17 de 19 detectadas a la primera y 19 de 19 al final (en `tasks.md`).

## Lo que se encontró (regla 6)

- **La sección por diámetro o por área**: la propiedad trae un diámetro por defecto (19 mm, el de la
  referencia), y dar el área por la operación dejaba los dos (la regla los rechaza); la operación
  quita el otro cuando se da uno.
