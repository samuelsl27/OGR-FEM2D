# Plan — Spec 032, distribución, ayuda y páginas de los casos

> **Escrito el 2026-12-15** con D1–D22 de `spec.md`. «La 011» es la spec 011 de OGR Slip2D
> (instaladores), que se lee y no se toca.

## Parte A — v0.0.144: la base de la publicación

- **`tests/test_version_consistency_v0144.py`**: la lista que manda de los sitios de la versión
  (`pyproject.toml`, `ogr_fem2d/__init__.py`), una sola versión con forma `X.Y.Z`, su
  `docs/changelog/CHANGELOG_vX.Y.Z.md`, el núcleo y `ogr-gui` fijados a etiquetas (`@vX.Y.Z`, nunca
  una rama) y el `ogr_core` importado igual al fijado (`ogr_core.testing.runner.pinned_from_pyproject`
  y `declared_version`). Con dientes: cada sitio, cambiado en una copia, la hace fallar.
- **`tests/test_no_vendor_names_v0144.py`** (D14): las marcas, partidas, en una expresión; recorre los
  archivos versionados que se distribuyen o se leen (`ogr_fem2d/`, `poc/`, `packaging/`,
  `tutoriales/`, `validacion/*.py` y `validacion/casos/*/esperado.json` y `caso.md`, `README.md`,
  `docs/` salvo `changelog/`, `.github/`) y, si existen, las páginas generadas (`build/paginas`). Se
  lee a sí mismo (no se nombra entero). Lo que encuentre hoy **se informa antes de corregirse**
  (regla 6).
- **`docs/publicar.md`** y **`.claude/commands/release.md`** (D13), a partir del de Slip2D.

## Parte B — v0.0.145: la ayuda

### La estructura (`gui/help/`)

- `__init__.py` deja de ser una lista de nueve páginas: **un árbol** (`QTreeWidget`) con cinco grupos:
  *Primeros pasos* (el inicio, el trabajo en orden, los convenios, el puente), *Menús de la ventana del
  modelo* (17), *Menús de la interpretación* (11), *Cálculos* (los temas de D8) y *Tutoriales* (C);
  más *Casos de validación*. La clave de cada página sigue siendo una cadena (`page:clave`), y
  `HelpWindow.show_page(clave)` la de siempre: el test de la 006 sigue valiendo.
- **`gui/help/entries.py`**: `MAIN` y `INTERPRET`, acción → descripción (en inglés, por `tr()`, con su
  español en `i18n/es_help.py`). Cada página de menú se genera: el título del menú, y por entrada su
  texto (`tr()` de la acción, el mismo que en el menú), su tecla y su descripción. Las entradas
  `SOON` y `FUTURE` se describen como tales.
- **`gui/help/topics.py`**: los temas, cada uno una función que devuelve su HTML con tres partes
  fijas: *Qué hace*, *Fuentes* (autor y año), *Valores por defecto que cambian el resultado* (regla
  12) y *Casos que lo validan* (enlaces `case:` y `sheet:`, generados de una tupla de identificadores).
  `TOPIC_CASES`: tema → casos. Los temas y sus fuentes salen de las specs cerradas (no se inventa
  ninguna fuente: cada una está en su spec o en el `esperado.json` de su caso).
- **`DIALOG_TOPICS`**: clase de diálogo → tema. **F1 en los diálogos**: un filtro de eventos
  instalado una vez en la aplicación por la ventana (`gui/help/context.py`), que ante F1 con un
  `QDialog` activo cuya clase esté en la tabla abre la ayuda en su tema; sin la clase, el inicio. No
  hay que tocar los 27 diálogos.

### El menú Ayuda (D19)

`help` (F1), `tutorials` (la ayuda en el grupo de tutoriales), `validation_cases` (la página de
casos), ─, `check_updates` (un mensaje: la versión instalada y dónde se publican; nada de red), ─,
`about` (versión del programa, del núcleo y de `ogr-gui`, licencia, enlace al fuente de la etiqueta,
avisos de terceros: el texto de `THIRD-PARTY-NOTICES.md` en un visor de solo lectura). `inventory.py`
recibe las tres acciones nuevas (sin operación: son de la ventana).

### `THIRD-PARTY-NOTICES.md` (raíz del repositorio)

La tabla de Slip2D adaptada a lo que este programa congela (Python, Qt, PySide6/shiboken6, NumPy,
SciPy, h5py/HDF5, Shapely/GEOS, matplotlib y sus dependencias, qtawesome y Font Awesome, ogr-core,
ogr-gui) y **los crates del motor**, generados por `packaging/notices.py --crates` de
`rust/Cargo.lock` y de los `Cargo.toml` del registro local (nombre, versión, licencia, repositorio).
El test (D5) lee `Cargo.lock` y las importaciones de primer nivel de `ogr_fem2d`, `ogr_core` y
`ogr_ui` (sus `requires` de `importlib.metadata`) y exige una línea para cada uno.

### Tests

`test_help_v0145.py`: toda acción de los menús de las dos ventanas tiene su descripción y ninguna
sobra; todo diálogo de `gui/dialogs/` (las clases `QDialog` de sus módulos) tiene su tema; todo caso
de `validacion/casos` está en algún tema y todo caso nombrado existe; cada página se muestra en los
dos idiomas con todo su texto traducido (el censo de `ogr_ui.testing.texts` sobre `gui/help`); todos
los enlaces internos llevan a algo; ningún socket se abre; F1 en un diálogo abre su tema; el menú
Ayuda tiene sus seis entradas; «Buscar actualizaciones» no abre sockets; «Acerca de» dice las tres
versiones y el enlace a la etiqueta.

## Parte C — v0.0.146: los tutoriales

- `tutoriales/NN-nombre/`: `tutorial.json` (título, la solución cerrada, la tolerancia escrita antes
  de medir y su porqué, dónde se compara) y `modelo.ogrfem2d`.
- `tutoriales/construir.py`: una función por tutorial que lo construye con `ogr_fem2d.api` (las
  operaciones de los menús que dice su página: `project_new`, `project_settings`, `boundary_add`,
  `boundary_circle`, `material_set`, `region_assign`, `field_stress`, `mesh_setup`, `mesh_generate`,
  `project_save`…), sin tocar el modelo por dentro. `python tutoriales/construir.py` los escribe.
- Las páginas, en `gui/help/tutorials.py`: los pasos numerados con el menú de cada uno (los nombres,
  por `tr()`), qué mirar en la interpretación, qué da la solución cerrada y por qué difiere un poco
  (la malla gruesa). Un enlace abre una copia del modelo (como los casos).
- **Tutorial 1**, el túnel: un cuarto de modelo no; el modelo entero, como lo dibujaría un
  estudiante: una caja de 20 diámetros, un hueco circular de 2 m de radio, roca elástica E = 5 GPa,
  ν = 0.25, tensión de campo σv = 10 MPa, σh = 5 MPa (compresión), T6. Kirsch: σθ = 3σv − σh = 25 MPa
  en los hastiales y 3σh − σv = 5 MPa en clave. Tolerancia: 5 % en σθ (la caja finita y la malla
  gruesa).
- **Tutorial 2**, el talud: el ejemplo 1 de Griffiths y Lane (1999) (H = 10 m, 2:1, c′ = 10 kPa,
  φ′ = 20°, γ = 20 kN/m³), FOS = 1.380 de Bishop y Morgenstern (1960). Tolerancia: 8 % (malla
  gruesa; el FE de desplazamientos sobrestima, caso 013), escrita antes de medir.
- **Tutorial 3**, el pozo: el caso 039 en pequeño (axisimetría, rw = 0.15 m, re = 40 m, b = 5 m,
  k = 2·10⁻³ m/s, H = 16 m, Q = 0.125 m³/s): h en la pared 4.887 m. Tolerancia: 2 % en h.
- `tests/test_tutorials_v0146.py`: cada tutorial se construye en una carpeta temporal y su archivo es
  igual al guardado (salvo la marca de tiempo, si la hay); se calcula por las operaciones; da su
  número dentro de su tolerancia; su página existe en los dos idiomas y nombra solo menús que existen.

## Parte D — v0.0.147: el registro y las páginas

### `validacion/registro.py`

```python
@registro.caso("081-junta-tunel-kirsch-xfem")
def test_the_stiff_joint(self): ...
    registro.mide(got)          # un dict con lo medido (números, cadenas)
```

Sin `OGR_FEM2D_REGISTRO`, el decorador devuelve la función tal cual y `mide` no hace nada (cero
coste, regla 5). Con ella, el decorador envuelve: guarda el caso en curso, llama, y escribe
`<carpeta>/<caso>__<Clase.método>.json` con `{"caso", "test", "veredicto": "cumple"|"no cumple",
"mensaje", "medido": [...], "version", "commit"}`; vuelve a lanzar la excepción. Un nombre por test:
dos tramos del runner no chocan. El banco llama a `registro.anota(caso, test="banco", ...)`.

**La adopción**: cada test de cada caso recibe el decorador; donde el test tiene ya un dict con lo
medido (`got`, `errors`…), una línea `registro.mide(...)`. Los tests no cambian en nada más.

`tests/test_case_record_v0147.py`: cada caso de `validacion/casos` (menos la plantilla) tiene al menos
un test decorado o va al banco (`se_corre_en`); cada caso decorado existe; el decorador sin la variable
no envuelve; con ella escribe el veredicto de un test que pasa y de uno que falla (y relanza); un
cálculo con y sin el registro, los mismos bits (D22).

### `validacion/paginas.py`

`python validacion/paginas.py --registro CARPETA [--salida build/paginas]`: lee cada caso y su
registro y escribe `index.html` (la tabla: caso, ficha, fuente, tipo, tolerancia, veredicto) y
`NNN-….html` (el `caso.md` pasado a HTML por un conversor mínimo propio de títulos, párrafos, listas,
tablas y código; el `esperado.json` legible; lo medido; el veredicto). Sin recursos externos, CSS en
línea. Un caso con un registro «no cumple» es rojo; sin registro, «no medido en esta versión». La
cabecera dice la versión, el commit y la fecha. Su test genera las páginas de un registro de prueba
en una carpeta temporal y comprueba lo de RF-10 a RF-12, y que no se cuela ninguna marca (D14).

## Parte E — v0.0.148: los instaladores

- **El icono** (D20) en `ogr_fem2d/gui/resources/app/` (SVG, ICO, ICNS, PNG 16–512); la ventana lo
  usa (`setWindowIcon`).
- **`packaging/`**, a partir del de Slip2D: `build.py` (comprobar la etiqueta, congelar con la
  autoprueba, preparar la carpeta del programa con `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.txt`,
  los tutoriales y los casos, y construir el instalador de la plataforma), `ogr-fem2d.spec` (la de
  PyInstaller, que sustituye a la línea de órdenes de `poc/freeze/build.py` para el programa con
  interfaz), `launcher.py` (el punto de entrada: el hijo de trabajo, `--self-test`, el archivo del
  argumento), `check_installers.py`, `windows/` (`.iss`, `.wxs`, `.wxl`), `macos/`
  (`distribution.xml`, `uninstall.sh`, `welcome.html`), `linux/` (`.desktop`, tipo MIME, `postinst`,
  `postrm`, plantilla del `.spec` de rpm). Identificadores propios (AppId de Inno, UpgradeCode de
  WiX, `org.opengeorock.fem2d`), nunca los de Slip2D.
- **La autoprueba** (D16): la de `poc/freeze/gui.py` más el tutorial 1; `poc/freeze/gui.py` pasa a
  `ogr_fem2d/gui/selftest.py` para que el programa instalado y el árbol usen la misma.
- **`.github/workflows/release.yml`**: con la etiqueta `v*` o a mano; la rueda de cada plataforma
  (como `platform.yml`), congelar, construir, comprobar con `check_installers.py`, y con la etiqueta
  `gh release create` con los cinco y las notas `docs/notas/vX.Y.Z.md`. A mano: artefactos, sin
  publicar.
- En este PC: `.exe` y `.msi` construidos, instalados en silencio, autoprueba del instalado,
  actualizados encima y desinstalados.

## Parte F — v0.0.149: el cierre

La suite entera con `OGR_FEM2D_REGISTRO`, las páginas generadas de ese registro (los casos del banco,
«no medidos» salvo que se corra el banco), la revisión de la ayuda frente al programa, el changelog,
las filas del plan de desarrollo, `validacion/README.md` y `README.md`.
