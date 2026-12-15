# OGR FEM2D v0.0.145

**Spec 032, parte B (T5 a T8): la ayuda cubre el programa.** Sin cambios en el cálculo.

## Lo hecho

- **La ventana de ayuda es un árbol** con cinco grupos: *Primeros pasos* (las ocho páginas de la 006,
  con el inicio reescrito: decía que los soportes y las juntas llegaban «en fases posteriores»),
  *Cálculos* (doce), *Menús de la ventana del modelo* (17), *Menús de la interpretación* (11) y *Casos
  de validación*. 49 páginas; las claves de siempre (`start`, `compute`, `ssr`…) no cambian.
- **Cada entrada de cada menú, descrita** (`gui/help/entries.py`, D8): 131 de la ventana del modelo
  y 50 de la de interpretación, con su texto y su tecla, que un test compara con las acciones de las
  ventanas. Las frases se comprobaron contra sus diálogos; seis se corrigieron al hacerlo (las
  preferencias no tienen separador decimal; los ajustes del proyecto no llevan el peso del agua, que
  está en los del agua con Hu; el sísmico son kh y kv por fase; la relajación es la fracción liberada
  de la fuerza de cada región; los bulones son de cuatro clases, no de cinco; el círculo son cuatro
  arcos).
- **Cada cálculo, con sus fuentes, sus valores por defecto y sus casos** (`gui/help/topic_data.py`,
  RF-7): elástico y malla, leyes plásticas, fases, SSR, agua, no drenado y consolidación,
  sostenimientos, juntas (conformes y XFEM), leyes avanzadas, probabilístico, dinámico y calor. Las
  fuentes son las de las specs y de los casos (autor y año); los valores por defecto, los del modelo
  (`SolverSettings`, `SsrSettings`, `JointProperty`, `Dynamics`, `Statistics`, `ThermalSettings`,
  `WaterSettings`, `FlowSettings`), leídos del código. Los 83 casos están en algún tema; las
  comparaciones se dicen como tales.
- **F1 en los diálogos** (`gui/help/context.py`): un filtro de eventos de la ventana abre la página de
  cada diálogo (63 clases en la tabla) en una ayuda **del propio diálogo**, porque uno modal bloquea
  las demás ventanas. Ningún diálogo cambió.
- **El menú Ayuda** (D19): Temas de ayuda, Casos de validación, Buscar actualizaciones (no contacta
  con nada) y Acerca de, con las versiones del programa, del núcleo y de `ogr-gui`, el enlace al fuente
  de la versión y **los avisos de terceros**.
- **`THIRD-PARTY-NOTICES.md`**, escrito por `packaging/notices.py` desde el entorno (29 distribuciones
  de Python) y desde `rust/Cargo.lock` con `cargo metadata --offline` (129 crates), más las bibliotecas
  nativas de dentro de las ruedas (Qt, HDF5, GEOS, OpenBLAS…).
- Los menús de la interpretación pasan a una constante del módulo (`INTERPRET_MENUS`), para que la
  ayuda los lea sin abrir la ventana.

## Lo encontrado

- **El censo de los diálogos cazó dos que faltaban** en la tabla al escribirla (`DynamicLoadsDialog` y
  `DynamicBoundariesDialog`): una tabla escrita a mano se queda atrás si nada la compara.
- **`packaging/` no puede ser un paquete de Python**: la raíz del repositorio va la primera en el
  `sys.path` de los tests, y una carpeta `packaging` con `__init__.py` taparía la distribución
  `packaging` (que usan pip, matplotlib y el propio script). Sin `__init__.py` es una parte de un
  espacio de nombres y la distribución gana; el test carga `notices.py` por su ruta.
- La regla 2 vio cuatro cadenas nuevas fuera de `tr()` (el título de «Acerca de», el enlace al fuente
  y las claves de las páginas de menú): ninguna se muestra traducida; van a sus excepciones con su
  porqué.

## Los tests

`tests/test_help_v0145.py` (23): las entradas de las dos ventanas, sus textos y sus teclas; el censo
con dientes (una descripción que falta); cada diálogo con su página y F1 que la abre en una ayuda del
diálogo; cada caso en un cálculo y cada cálculo con fuentes, valores y casos; todo texto con su
español y una página en español sin inglés; ningún socket en ninguna página, enlace, «Acerca de», sus
avisos ni «Buscar actualizaciones»; el menú Ayuda; las versiones y el enlace; los avisos con cada
crate y cada distribución.

La lista de la guía de interfaz, en las acciones nuevas: en el menú Ayuda, con `tr()` y su español;
siempre habilitadas (no dependen del modelo); «Buscar actualizaciones…», el mismo nombre que en
Slip2D (sin icono, como allí). El diálogo de «Acerca de»: título que dice qué es, Cerrar con Esc, el
botón de los avisos deshabilitado si el archivo no está; sin valores que muevan un número (no aplica
la regla 7).
