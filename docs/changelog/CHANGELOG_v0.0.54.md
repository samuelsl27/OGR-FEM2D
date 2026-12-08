# OGR FEM2D v0.0.54

**Spec 015, parte B: la malla con juntas.** En `main`.

## Lo nuevo

- **La entrada del mallador** (`mesh/geometry.py`, `docs/malla/entrada.md`): `MeshInput.joints`
  (`JointInput`: una cadena de puntos, un segmento recto entre cada dos, y si sus extremos están
  abiertos); tres reglas nuevas: `joint` (menos de dos puntos, que no existen o repetidos),
  `joint_crossing` (un segmento que toca otro lejos de un punto compartido, o en dos juntas) y
  `joint_outside` (sobre el contorno exterior o fuera de toda región).
- **La discretización** (`mesh/discretize.py`): un segmento de junta dentro de una región toma sus
  extremos en una malla graduada y ⌈L/h⌉ divisiones en una uniforme; sobre un lado, los del lado.
- **El grafo** (`mesh/pslg.py`): los tramos de junta, segmentos forzados con etiqueta propia; una
  semilla de su región a cada lado del punto medio de cada segmento de junta (una junta de lado a
  lado parte la región); la semilla de una región que cae sobre una junta se quita.
- **El mallador** (`mesh/mesher.py`): después de mallar, los nudos de cada junta se parten por
  sectores (`mesh/joints.py`, de la parte A), y la malla lleva sus elementos junta (`Mesh.joints`) y
  las copias de cada nudo partido (`Mesh.copies`); las notas, cuántos.
- **La huella de la entrada del mallador** (`model/fingerprint.mesh_source`): sin juntas es la de
  antes, así que una malla guardada antes de las juntas no pasa por la de otro modelo.

## Tests

- `tests/test_mesh_joints_v0054.py` (9): una junta que cruza la región la parte en dos caras (cada
  lado de la junta, un elemento junta; la cara ⁺ a la izquierda; las áreas y la orientación de los
  triángulos; las copias en su sitio), con T3 y T6; la misma entrada, la misma malla; a través del
  motor se cierra p/kn; una junta dentro de un material con sus puntas cerradas; un extremo abierto
  dentro de un material, rechazado; cerrada en un lado libre, sus caras se unen allí; una T con dos o
  tres copias, una X con cuatro; una junta sobre el contacto de dos regiones.
- `tests/test_mesh_input_v008.py`: las tres reglas nuevas en su tabla.
- `tests/test_model_translate_v009.py`: la huella de una malla sin juntas es la de antes.

## Lo que se encontró (regla 6)

- **La semilla de una región podía caer sobre una junta** (el punto medio del intervalo más ancho a
  lo largo de una horizontal, en una junta vertical por el centro): el núcleo la rechaza. Se quita, y
  la región tiene las de los lados de esa junta.
- **Añadir un campo a la entrada del mallador cambia la huella de todas las mallas guardadas** (los
  casos con modelo se habrían dado por obsoletos): la huella se toma sin el campo cuando no hay
  juntas.
