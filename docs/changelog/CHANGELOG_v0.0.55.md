# OGR FEM2D v0.0.55

**Spec 015, parte C: las juntas en el modelo, el archivo, la traducción, las redes, las
operaciones y los resultados.** En `main`.

## Lo nuevo

- **El modelo** (`model/model.py`, `docs/modelo/formato.md`): la clase de contorno `joint` (una
  polilínea abierta que parte la malla y no limita regiones); `JointProperty` (el criterio, kn y ks,
  Mohr-Coulomb con su residual, Barton-Bandis con φmáx, la casilla del SSR; los valores por defecto
  de la referencia), `Joint` (su contorno, su propiedad, sus extremos, las fases en que está
  instalada y en que desliza, su red) y `JointNetwork` (la familia paralela); tres reglas nuevas
  (`joint_property`, `joint`, `joint_network`). Las regiones no ven las juntas.
- **Las ediciones** (`model/edit.py`): propiedades; `add_joint` (cortada con los contornos que cruza,
  como un contorno, y **recortada en el exterior**); `set_joint`, `delete_joint` (con su contorno);
  redes (`add_joint_network`, `set_joint_network`, que rehace sus juntas, `delete_joint_network`,
  `ungroup_joints`); las fases de las juntas siguen a las de las fases insertadas y borradas.
- **Las redes** (`model/networks.py`, D10): líneas a un ángulo, a una separación, por un punto,
  recortadas al contorno; infinitas o de una longitud con su puente y el desfase entre líneas; sin
  azar.
- **El archivo**, versión 10, que lee la 9: las juntas, las redes y, en la malla, los elementos
  junta y las copias. **La huella** de un modelo sin juntas es la de antes.
- **La traducción** (`model/joints.py`, `model/translate.py`): las juntas a la entrada del mallador;
  los elementos junta de la malla guardada al motor con la ley de su propiedad, la fase desde la que
  deslizan y por fase si están instaladas; **una condición sobre un vértice o un tramo actúa sobre
  todas las copias** de sus nudos; lo que decide el resultado (la integración, la tracción, el
  estado de entrada, kn y ks, φmáx, la casilla del SSR y los extremos de cada junta; regla 12).
- **Las operaciones** (`api/ops/model.py`, `docs/operaciones/catalogo.md`): `joint_property_set`,
  `joint_property_delete`, `joint_add`, `joint_edit`, `joint_delete`, `joint_network_add`,
  `joint_network_edit`, `joint_network_delete`, `joint_ungroup`; `boundary_add` no dibuja juntas.
- **Los resultados** (`results/store.py`, `results/joints.py`, `docs/resultados/formato.md`): por
  fase en el `.h5`, como el motor; la consulta `joint_values`, por junta a lo largo de ella, con σn
  de **compresión positiva** (`conventions.user_joint_normal`, el único sitio); el informe, con su
  sección de juntas.

## Tests

- `tests/test_joints_model_v0055.py` (13): el modelo y sus cortes (el contacto y el exterior); las
  regiones sin juntas; cada regla con su sitio; las fases con las ediciones de fases; el archivo 10 y
  el 9; la huella de antes de las juntas; los elementos junta y sus fases en el motor; **una
  condición en un vértice partido sujeta las dos copias** (por tramo y por vértice); lo que decide y
  la regla 7 (los extremos, la fase de instalación); las redes (sobre sus líneas, a su separación,
  dentro, con su longitud, su puente y su desfase); **un bloque con una familia de juntas paralelas a
  compresión tiene el módulo de Jaeger, Cook y Zimmerman (2007), ec. (12.86)**, a 1e-9; las
  operaciones con deshacer; los resultados en el `.h5`, la consulta y el informe.
- Los tests que releen archivos de versiones anteriores (`tests/_format.py`, `as_version_9`) y los que
  fijaban la versión 9; las reglas nuevas en `tests/test_model_input_v009.py`; las ediciones en
  `tests/test_api_model_v0013.py`; las frases del informe en `tests/test_gui_report_v0015.py`.
- **Mutaciones**, 11 de 11 detectadas (10 a la primera; la que se escapó ganó su test): una
  condición sobre un tramo que no llega a las copias; una sobre un vértice (se escapó: el test solo
  miraba tramos; ahora también un vértice); la huella con las claves vacías; las copias sin escribir;
  la fase desde la que desliza, siempre la primera; el desfase de la red ignorado; la junta sin
  recortar en el exterior; σn de tracción positiva para el usuario; las regiones que ven las juntas;
  las juntas fuera de las ediciones de fases.

## Lo que se encontró (regla 6)

- **Una junta dibujada más allá del contorno exterior** dejaba puntos sueltos fuera de toda región,
  que el mallador rechazaba con un mensaje que no decía por qué; ahora se recorta en el exterior al
  dibujarla (la referencia hace lo mismo, D07), y una que sale y vuelve a entrar se rechaza.
- **Una residual por defecto por encima del pico**: la propiedad trae c_r = 0, φ_r = 35°; con φ = 30°
  y residual, la regla la rechaza (la residual no puede pasar del pico): hay que dar la residual.
