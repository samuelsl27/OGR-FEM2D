# OGR FEM2D v0.0.27

**Spec 009, parte B: el modelo, los resultados y las operaciones.** En `main`, con la spec, el plan y
las tareas aprobados por la propietaria el 2026-12-05 (D1–D18), y su «continúa con el resto de
tareas hasta completar la spec».

## T7: el SSR en el modelo y en el archivo

- **El modelo** (D15):
  - `SsrSettings`: si se hace, en qué fase (por defecto, la última) y cómo se busca el factor, con
    los valores por defecto del motor;
  - `Material.ssr`, marcado por defecto (D11);
  - `SsrArea`, un polígono de búsqueda o de exclusión (D12);
  - `SolverSettings.cpu_percent`, por defecto 50 (D18).
- **El archivo, versión 4**: `ssr`, `ssr_areas`, `ssr` en cada material y `cpu_percent` en
  `solver`. Una versión anterior se lee con el SSR inactivo, todo marcado y el 50 %, y se guarda
  como 4.
- **La huella** cambia con cada campo del SSR, con la marca de un material y con cada área. **No
  cambia con los procesadores** (D18), ni con el id de un área o un área escrita desde otra esquina.
  La fase del SSR cuenta por su lugar.
- `docs/modelo/formato.md`, al día.

### Lo que se encontró

**Con la versión 4, los resultados de antes quedan obsoletos.** La huella del modelo incluye ahora el
SSR, también cuando está inactivo, así que un `.h5` calculado con la v0.0.26 o antes dice que su
modelo cambió. Es lo mismo que pasó con la versión 2 (spec 007, D9), y T7 lo pide así: «la huella
cambia con cada campo».

### Tests

- `tests/test_ssr_model_v0027.py`, 10 tests. Las 4 mutaciones se detectan:
  - `cpu_percent` dentro de la huella;
  - la marca sin escribir;
  - la clase de un área sin leer;
  - una versión 3 leída con los materiales sin marcar.
- **Los modelos de los casos 005 a 015** se leen y se reescriben iguales salvo lo que añade la versión
  4. `tests/_format.py` quita eso, y los censos de `test_validation_cases_v009` y
  `test_cases_013_015_v0025` lo usan. Los tests que construían una versión anterior desde un archivo
  de ahora (`test_model_laws_v0020`, `test_solver_model_v0017`) también lo quitan.

## T8: la validación

Las reglas `ssr` y `ssr_area` están en `model.RULES`, con su frase en `gui/problems.py` y su
traducción:
- **`ssr`**: los ajustes que el motor no admite (`strength_reduction.Settings.problems`), y una fase
  que no existe. Borrar la fase del SSR se rechaza por eso.
- **`ssr_area`**: un área que no es un polígono simple con área, sin un id propio o de una clase que
  no existe, y áreas de las dos clases a la vez (D12). El polígono se comprueba como el de una
  ventana de refinado (`geometry.polygon_problem`, la misma comprobación, ahora compartida).
- **`solver, cpu_percent`**: un entero de 1 a 100 (D18).

### Lo que se encontró

**Lo que el SSR no puede reducir no es un problema del documento.** Al principio, Hoek-Brown marcado
y «ningún material que reducir» (RF-7, D9) eran una regla del modelo, aunque fuera de dibujo. Una
mutación enseñó que así bloqueaban el mallado: `regions.build` valida el modelo entero, y un modelo
con el SSR activo y solo materiales elásticos no se podía mallar.

Se dejó como un material sin E: la regla `ssr_material`, en `model.ssr_material_problems`, que solo
cuenta con el SSR activo. El modelo se dibuja, se malla y se guarda con ella. `project_validate` la
lista y dice que no está listo, y el cálculo la rechazará (T9). La tarea decía «reglas `ssr` y
`ssr_area`»; la tercera tiene este porqué.

### Tests

`tests/test_ssr_validation_v0027.py`, 10 tests. Las 4 mutaciones se detectan:
- Hoek-Brown sin mirar la marca;
- lo que se reduce, comprobado sin el SSR activo;
- las dos clases sin comparar;
- la fase sin comprobar.

El censo de reglas (`test_gui_files_v0014`) pasa.
