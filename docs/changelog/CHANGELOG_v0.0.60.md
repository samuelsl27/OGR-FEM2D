# OGR FEM2D v0.0.60

**Spec 016, parte C: las interfaces estructurales, los pilotes, los geosintéticos y el contorno
infinito en el modelo, el archivo, la traducción, las operaciones y los resultados.** En `main`; no
toca `rust/`.

## Lo nuevo

- **El modelo** (`model/model.py`, D13): `Interface` (un revestimiento sobre una línea de clase
  `joint`, abierta o cerrada, con la propiedad de junta de cada cara o ninguna, sus extremos y su
  fase de instalación, sin retirada), `Pile` (la línea con la cabeza en su primer vértice, la sección
  por pilote, la junta del fuste, la separación S, el diámetro y el perímetro, la punta y la carga en
  cabeza por fase), la formulación `geosynthetic` de las propiedades de revestimiento (J sin valor
  por defecto, la resistencia a tracción y su residual), la condición `infinite` (en todas las fases,
  solo en el exterior; también como condición por defecto) y `Model.infinite_pole`. Tres reglas
  nuevas (`interface`, `pile`, `infinite`); la sección de un pilote es elástica (se divide por S y
  una plástica se integra por capas por metro).
- **El archivo, versión 11** (`model/ogr_file.py`, `docs/modelo/formato.md`), que lee la 10; la malla
  guarda los revestimientos de cada línea y las caras de cada elemento junta. La huella de un modelo
  sin nada de esto no cambia.
- **La traducción**: las líneas al mallador con sus caras (`model/joints.mesh_joints`); las vigas de
  las interfaces y de los pilotes (`model/liners.runs`, la sección del pilote dividida por S); los
  elementos junta de cada cara, con su propietario (`joint_owners`: las juntas, luego los lados de
  las interfaces y de los pilotes) y la escala del fuste; los enlaces de los geosintéticos y de las
  puntas y la carga en cabeza (`model/interfaces.py`); los elementos infinitos y su polo
  (`model/infinite.py`); lo que decide el resultado (regla 12: el polo y los tramos infinitos, la
  entrada de las juntas de una interfaz, S, el perímetro y el factor de cada pilote, J y la
  resistencia de cada geosintético).
- **Las operaciones** (`docs/operaciones/catalogo.md`): `interface_add`, `interface_edit`,
  `interface_delete`, `pile_add`, `pile_edit`, `pile_delete`, `infinite_pole_set`; `condition_default`
  admite `infinite`; `liner_property_set`, el geosintético; y en los resultados `link_forces`,
  **`support_table`** (la tabla de revestimientos, bulones, juntas o enlaces de una fase, con las filas
  de lo que no está, celdas vacías y el motivo, y su CSV) y **`support_evolution`** (una magnitud de un
  punto de un soporte, fase a fase).
- **Los resultados** (`results/store.py`): los enlaces (por propietario) y las fuerzas de los elementos
  infinitos y el aviso por fase; el «joint» de un elemento junta es su propietario; `results/links.py`
  y `results/supports.py`; el informe da las interfaces, los pilotes y las fuerzas de los enlaces.

## Lo que se encontró

- **Con contorno infinito y sin peso, una fase sin carga no se resolvía** (en el motor; dicho y
  corregido en CHANGELOG_v0.0.58, porque el arreglo es del solver).
- **Los nudos propios del revestimiento entre dos juntas no eran copias de su nudo**, así que una
  condición en el contorno donde acaba la línea no los sujetaba: ahora lo son (`Mesh.copies`).
- Un anillo con ks = 0 deja girar el revestimiento como un sólido rígido: no hay solución única. El
  caso 035 usa el cuarto de corona con los rodillos de la simetría, que lo impiden.

## Tests

- `tests/test_interfaces_model_v0060.py` (10): el archivo y la huella; las reglas; un geosintético sin
  J; la traducción del geosintético entre dos juntas, del pilote y del contorno infinito; los enlaces,
  los propietarios, las filas de lo que no está, la evolución y el CSV; las operaciones con deshacer.
- Regla 7, con mutaciones: el fuste sin su escala; la carga en cabeza sin dividir por S; el polo por
  defecto en el origen; las filas de lo que no está fuera; el propietario de las juntas, la línea.
  Las cinco, atrapadas.
