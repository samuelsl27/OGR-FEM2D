# OGR FEM2D v0.0.46

**Spec 013, parte B: los revestimientos en el modelo, el archivo, las operaciones y los resultados.**
En `main`.

## Lo nuevo

- **El modelo** (`model/model.py`, `docs/modelo/formato.md`): `LinerProperty` (una tabla como la de
  materiales: formulación, capas y componentes `LinerComponent` con E, ν, espesor o A e I,
  resistencias y peso) y `Liner` (propiedad, tramo, una bandera por fase de una sola tanda, rótulas
  en vértices interiores, extremos con el giro impedido, nombre); dos reglas nuevas
  (`liner_property`, `liner`) con su frase en la interfaz; los revestimientos en axisimetría,
  rechazados (D12).
- **Las ediciones** (`model/edit.py`, `model/stages.py`): añadir, cambiar y borrar propiedades y
  revestimientos; las fases de un revestimiento sin borrarlo (`set_liner_stages`, D9); una
  propiedad en uso no se borra; un contorno con revestimientos solo con sus dependientes; un vértice
  movido se lleva las rótulas y los extremos del tramo; insertar y borrar fases conserva la tabla.
- **El archivo**, versión 8, que lee la 7 sin revestimientos (`model/ogr_file.py`); **la huella**:
  un modelo sin revestimientos conserva la suya; los nombres y los colores no cuentan.
- **La traducción** (`model/liners.py`, `model/translate.py`): las vigas sobre los nudos del tramo
  en su orden (dos por lado de T6 con Euler-Bernoulli, una de tres nudos con Timoshenko); un giro
  por nudo, común a todos los revestimientos que llegan, y uno por viga en una rótula; los extremos
  empotrados; las vigas instaladas en las fases de su revestimiento; una propiedad sin E se rechaza
  por su nombre; un problema del motor sobre una viga nombra su revestimiento, y una pieza suelta,
  sus revestimientos. Lo que decide el resultado (regla 12): la viga, el módulo E/(1 − ν²) y las
  capas de cada propiedad.
- **Las operaciones** (`api/ops/model.py`, `docs/operaciones/catalogo.md`): `liner_property_set`,
  `liner_property_delete`, `liner_add`, `liner_edit`, `liner_delete`, cada una un paso de deshacer;
  y `liner_forces` (`api/ops/results.py`): los esfuerzos de cada viga a lo largo de su revestimiento.
- **Los resultados** (`results/store.py`, `results/liners.py`, `docs/resultados/formato.md`): el
  `.h5` guarda las vigas (sus nudos y su revestimiento) y, por fase, los giros, los esfuerzos de los
  extremos y de los puntos, el reparto por componente, el estado y los momentos de los giros
  impedidos; N con compresión positiva en las consultas, en un solo sitio
  (`conventions.user_axial`). **El informe** gana la sección «Revestimientos».

## Tests

- `tests/test_liners_model_v0046.py` (14): las reglas, las ediciones, el archivo y la huella, la
  traducción (el orden, el anillo, los giros, la rótula, los extremos, las fases, los nombres, lo que
  decide, la regla 7), las operaciones con deshacer, el `.h5`, `liner_forces` y el informe.
- Censos al día: `tests/test_api_model_v0013.py` (cada edición con su operación),
  `gui/problems.py` (la frase de cada regla, con su traducción), el catálogo.
- **Mutaciones**, 21 de 22 detectadas (en `tasks.md`); la que no, equivalente.
