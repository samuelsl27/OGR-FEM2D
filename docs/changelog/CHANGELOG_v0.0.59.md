# OGR FEM2D v0.0.59

**Spec 016, parte B: las líneas de las interfaces estructurales y de los pilotes en la malla.** En
`main`; no toca `rust/`.

## Lo nuevo

- **La entrada del mallador** (`mesh/geometry.py`): `JointInput.sides`, vacío para una junta de la
  015 y, para la línea de una interfaz o de un pilote, las caras con junta: «plus», «minus», «both»
  o «none» (D4). La línea de una interfaz puede ser **un anillo** (su primer punto repetido al final:
  la pared de un túnel); una junta no.
- **El anillo** (`mesh/joints.py`): una línea cerrada no tiene extremos y corta en todos sus nudos.
- **Las copias del revestimiento** (`mesh/interfaces.py`, nuevo): con una junta, el revestimiento va
  sobre la cara sin junta y cada elemento junta une esa cara con la otra; con dos, cada nudo de la
  línea (esquinas e intermedios) tiene una copia más, sin triángulos, que es el revestimiento, y cada
  lado de la línea son dos elementos junta (la cara ⁻ con el revestimiento, el revestimiento con la
  cara ⁺); en un extremo cerrado el terreno es un nudo y el revestimiento conserva el suyo (la punta
  de un pilote); sin juntas, no se parte nada y el revestimiento va sobre los nudos de la línea.
  `JointElement.liner` y `side` dicen qué cara es del revestimiento y a qué lado de la interfaz está
  la junta.
- **El resultado del mallador** (`Mesh.liners`): los nudos del revestimiento de cada línea, en orden,
  esquinas e intermedios; las notas cuentan las interfaces y los nudos de revestimiento.

## Lo que se encontró

Nada nuevo: la línea de una interfaz no parte las regiones (es un contorno de clase `joint`, como en
la 015), así que las láminas de P22 no aparecen por construcción.

## Tests

- `tests/test_mesh_interfaces_v0059.py` (7): una junta (el revestimiento en la otra cara), dos (sus
  nudos propios, sin triángulos; los dos elementos por lado; el extremo cerrado), ninguna (sobre la
  línea, con los intermedios), el anillo, una junta cerrada rechazada, la misma malla dos veces y la
  de la 015 sin revestimientos.
- Regla 7, con mutaciones (en `tasks.md`).
