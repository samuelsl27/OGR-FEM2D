# Spec 032 — Distribución, ayuda y páginas de los casos

> **Cerrada por la propietaria el 2026-12-17**: OK a D1–D22, a las herramientas de D2 (Inno Setup 6 y WiX 7.0.1)
> y al archivo de D13, en el plan de cierre de lo pendiente (`spec/plan-de-cierre.md`, §2.b; `pendientes.md`,
> 032-01). Los instaladores se reanudan en la spec 051, al final de todo.
>
> **Los instaladores, en pausa por decisión de la propietaria (2026-12-15)**: «de momento no vamos a
> hacer instaladores, vamos a terminar todas las spec primero». `packaging/` y `release.yml` quedan
> escritos y sin usar (el flujo solo corre con una etiqueta o a mano); el `.msi` y macOS y Linux, sin
> comprobar. La ayuda, los tutoriales, el registro y las páginas de los casos siguen en uso.
>
> **Hecha el 2026-12-15** (v0.0.144 a v0.0.149), **a falta del OK de la propietaria a D1–D22**, a
> las herramientas de D2 (Inno Setup 6 y WiX 7.0.1, ya en este PC) y al archivo del agente de D13. Los
> instaladores de Windows, construidos, instalados, comprobados y desinstalados en este PC; los de
> macOS y Linux, escritos en `release.yml`, **sin correr en la CI** (corre con una etiqueta o a mano).
> La ayuda describe cada entrada de los menús de las dos ventanas y cada cálculo con sus fuentes, sus
> valores por defecto y sus casos; tres tutoriales vivos; el registro de lo que mide cada caso y sus
> páginas. Hallazgos: el caso 037 nombra el programa comercial (su página, retenida; el caso, sin
> tocar); la suite tiene dos modelos de ayuda (D7).
>
> **Revisada el 2026-12-15 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 032, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las quince dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D22) tomadas con el código de la v0.0.143, con lo que ya tienen el núcleo (`ogr_core` v0.2.26),
> `ogr_ui` (v0.2.0) y OGR Slip2D (v0.1.570, solo lectura) y con **la spec 011 de Slip2D**
> («Instaladores», aprobada por la propietaria el 2026-12-08), que fija para la suite la forma de un
> instalador. **Las decisiones van con este documento para su OK**; las de fondo, las primeras a
> revisar: **los instaladores, como los de Slip2D (D2)**: `.exe` y `.msi` en Windows, `.pkg` en
> macOS, `.deb` y `.rpm` en Linux, sin portátil, sin firmar (D3), con la etiqueta `vX.Y.Z` (D11);
> **la ayuda sigue dentro del programa y sin red (D7)**, como la aprobó la 006, y crece hasta cubrir
> **cada entrada de cada menú de las dos ventanas** y **cada cálculo con sus fuentes, sus valores por
> defecto y sus casos** (D8); **tres tutoriales sobre modelos propios** que un test construye y calcula
> (D10); **las páginas de los casos** generadas con el resultado de la versión, que anotan los propios
> tests de los casos (D9). Nada de esto calcula ni cambia un número. El cómo, en `plan.md`; las
> tareas, en `tasks.md`. Versiones (D21): **v0.0.144** (A), **v0.0.145** (B), **v0.0.146** (C),
> **v0.0.147** (D), **v0.0.148** (E) y **v0.0.149** (F).

## Revisión del 2026-12-15

### Lo que hay hoy en el código (v0.0.143)

- **El congelado** (spec 001, T15; spec 006, T36): `poc/freeze/build.py` congela con PyInstaller 6.22
  (D6 de la 001: herramienta del `.venv`) dos programas en carpeta, `ogr-fem2d-casos` (los casos 001 a
  004 en consola) y **`ogr-fem2d`, el programa con su interfaz**, con `validacion/casos` dentro y una
  **autoprueba** (`poc/freeze/gui.py --self-test INFORME`): el caso 007 abierto, mallado (la malla del
  caso, bit a bit), calculado y consultado por la ventana sin pantalla, contra Lamé. Resuelve también
  que el hijo de un trabajo del núcleo sea el propio programa congelado (pendiente en OGR-Core,
  `docs/consumidores.md`). **La CI** (`wheels.yml` → `platform.yml`, una llamada por plataforma)
  construye la rueda abi3, pasa la suite entera sobre ella con Python 3.11, 3.12 y 3.13 y congela y
  ejecuta los dos programas en Windows x64, macOS ARM y Linux x86_64. **No hay instalador**, ni
  etiquetas, ni orden de publicación.
- **La ayuda** (spec 006, RF-21, T36): Ayuda > Temas de ayuda (F1) abre una ventana **del programa,
  sin red** (`gui/help/__init__.py`: el navegador no carga ningún recurso que no se le dé y no sigue
  enlaces de fuera), con **nueve páginas** escritas en `tr()` y su español en `i18n/es_help.py`, y la
  lista de casos leída de `validacion/casos` (su ficha, su fuente, su tolerancia y una copia del
  modelo para abrir). **Se ha quedado atrás**: describe la fase 1 («los soportes y las juntas llegan
  en fases posteriores»), no nombra el agua, los soportes, las juntas, el dinámico, el térmico, el
  probabilístico ni XFEM, y no tiene página por menú ni ayuda desde los diálogos. El menú Ayuda tiene
  dos entradas: Temas de ayuda y Acerca de; **Acerca de** da la versión, la licencia y la atribución de
  los iconos, sin los avisos de las demás bibliotecas ni el enlace al fuente de la versión.
- **Los menús**: 17 en la ventana del modelo (`gui/menus.py`, 117 acciones) y 11 en la de
  interpretación (`gui/interpret/window.py`, unas 60), con 27 diálogos en `gui/dialogs/`. Los tests
  de la regla 2 y de la 3 vienen de `ogr_ui.testing` (`texts`, `menus`).
- **Los casos**: 83 carpetas en `validacion/casos/` (más la plantilla), 21 con `modelo.ogrfem2d`, 19
  medidos en el banco (`validacion/banco.py`); los demás, por 35 archivos de tests con formas
  distintas de `esperado.json` (una tolerancia, varias, por variante). **Nadie guarda lo que calcula
  una versión**: los tests comparan y callan.
- **La versión** vive en `pyproject.toml` y en `ogr_fem2d/__init__.py` (0.0.143), sin test que las
  compare. **No hay test de marcas comerciales.** El icono del programa no está en el repositorio:
  está diseñado en la carpeta de la web (`../../Web/desarrollo/iconos/`: `ogr-fem2d.svg`, `.ico`,
  `.icns` y los PNG de 16 a 1024).
- **Nada de esto lo tienen el núcleo ni `ogr_ui`** (ni ayuda, ni «Acerca de», ni avisos de licencias,
  ni empaquetado). Lo compartido que sirve: `ogr_core.testing.runner` (la versión fijada del núcleo,
  `pinned_from_pyproject`, `declared_version`) y `ogr_ui.testing` (el censo de `tr()` y de los menús).
- **OGR Slip2D** (solo lectura): su **spec 011** hizo los instaladores (`packaging/`: `build.py`,
  `check_installers.py`, `launcher.py`, Inno Setup 6, WiX 7.0.1, `pkgbuild`/`productbuild`,
  `dpkg-deb`/`rpmbuild`; `release.yml` con la etiqueta; `THIRD-PARTY-NOTICES.md`; la autoprueba;
  el vínculo de `.ogr`); su ayuda es **la del sitio** (F1 abre el navegador); «Buscar actualizaciones»
  no contacta con nada; su orden de publicación (`.claude/commands/release.md`) y su test de versiones
  (`test_version_consistency_v176.py`); su test de marcas (`test_no_vendor_names_v1160.py`, con las
  palabras partidas, como el `test_no_vendor_names_v10.py` de OGR-Core). Inno Setup 6 y WiX 7.0.1
  están instalados en este PC (la licencia de WiX la aceptó la propietaria para Slip2D).

### Las fuentes

**Ninguna fórmula.** Lo que hacía falta conseguir eran condiciones de licencia, y están en los
paquetes instalados: la AGPL-3.0 (`LICENSE`), la LGPL-3.0 de PySide6 y Qt (permite el congelado en
carpeta, que deja sustituir sus bibliotecas), las licencias de NumPy, SciPy, h5py/HDF5, Shapely/GEOS,
matplotlib, qtawesome y Font Awesome, y las de los crates del motor (`rust/Cargo.lock`, cada uno con
su licencia en su `Cargo.toml`: MIT, Apache-2.0, BSD). Las fuentes que citan la ayuda y las páginas
son las de cada spec de cálculo, ya comprobadas; **el índice de casos** (`../Referencias/Ejemplos/
Casos_por_problema/00_INDICE.md`, «Cómo se usará», punto 4) fija qué lleva una página publicable:
modelo propio, datos, comparación y fuente científica, nunca el PDF, el texto, las figuras ni el
nombre del programa comercial. **El menú Ayuda de la referencia** (carpeta A,
`menus_modelo/00_arbol_menus_modelo.md`, «Help»): temas, tutoriales, soporte, actualizaciones y
«Acerca de»; su nota: se adapta al de la suite, no se copia.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1: quién hace el instalador | **Esta spec.** La 006 dejó el congelado con la interfaz y su autoprueba en la CI (T36), que es la base; su línea de RNF («instalador congelado con la interfaz») queda cumplida aquí. La 006 no se reabre | La 006 está cerrada y su congelado funciona |
| D2 | 2: la forma del instalador | **Los de Slip2D (su spec 011)**: `OGR-FEM2D-<v>-windows-x64-setup.exe` (Inno Setup 6, con asistente, para todos o solo para el usuario), `OGR-FEM2D-<v>-windows-x64.msi` (WiX 7.0.1, español e inglés), `OGR-FEM2D-<v>-macos-arm64.pkg` (`pkgbuild`/`productbuild`, la app en `/Applications`), `ogr-fem2d_<v>_amd64.deb` y `ogr-fem2d-<v>-1.x86_64.rpm` (en `/opt/ogr-fem2d`, la orden en `/usr/bin`, su `.desktop` y su icono). **Nada portátil.** El programa congelado es el de la 006 (carpeta de PyInstaller), con su icono, los tutoriales y los casos dentro. `packaging/` se escribe para este programa **a partir del de Slip2D, sin tocarlo** (ni el núcleo ni `ogr_ui` tienen empaquetado, y lo de cada programa es suyo: nombres, iconos, extensión, autoprueba). Herramientas, no dependencias: PyInstaller (D6 de la 001), Inno Setup 6 y WiX 7.0.1 (**pido su OK para usarlas también aquí**), y las de cada sistema en la CI | La suite instala igual todos sus programas; la propietaria eligió estos formatos el 2026-12-08 |
| D3 | 3: la firma | **Sin firmar**, como Slip2D: SmartScreen y Gatekeeper avisan; las notas de la versión y el README dicen cómo abrirlos la primera vez | Firmar pide cuentas de pago de Microsoft y Apple: decisión y coste suyos |
| D4 | 4: plataformas | **Windows x64, macOS arm64 (`macos-15`) y Linux x86_64 (`ubuntu-22.04`, por la glibc)**, las de la CI y de Slip2D. Intel en macOS y ARM en Linux y Windows, fuera | Lo que la CI ya prueba |
| D5 | 5: licencias | En cada instalador y junto al programa: **`LICENSE`** (AGPL-3.0), **`THIRD-PARTY-NOTICES.md`** (cada biblioteca congelada con su licencia y su fuente, y los crates del motor de `rust/Cargo.lock`) y un `README.txt`. **El fuente correspondiente, por enlace a la etiqueta** de esa versión (`github.com/samuelsl27/OGR-FEM2D/tree/vX.Y.Z`), en «Acerca de», en el README y en las notas; la AGPL lo permite con el fuente en un servidor accesible mientras se distribuya. Congelado **en carpeta** (la LGPL pide poder sustituir Qt y PySide6; un solo archivo no lo dejaría). **Un test** compara los avisos con lo que se congela: cada crate de `Cargo.lock` y cada distribución de las que importa el programa tiene su línea | Lo que piden las licencias, sin copiar el fuente en el instalador |
| D6 | 6: las ruedas | **No se publican** en el índice de Python: `ogr-core` y `ogr-gui` van por `git+…@vX.Y.Z`, que el índice no admite. Siguen construyéndose y probándose en la CI como artefactos; quien quiera la rueda la instala desde la etiqueta con pip (README). Publicarlas exigiría publicar antes el núcleo y `ogr-gui`: petición a sus sesiones, **no ahora** | Como Slip2D; nada que no se pueda sostener |
| D7 | 7: dónde vive la ayuda | **Dentro del programa, sin red**, como la aprobó la 006 (RF-21): páginas escritas en Python con `tr()` y su español, en este repositorio, viajando en el instalador. **Diferencia con Slip2D** (su F1 abre el sitio): se anota como hallazgo para la propietaria (la suite tiene dos modelos de ayuda); llevarla también al sitio es trabajo de la web, fuera | No cambiar una decisión aprobada sin motivo; sin red funciona en cualquier equipo |
| D8 | 8: ayuda contextual | **Las dos cosas.** (i) **Una página por menú** de las dos ventanas (28), con **cada entrada** descrita en una o dos frases (qué hace, su tecla); **un test** exige que toda acción de un menú tenga su descripción y que no haya descripciones sin acción. (ii) **Una página por cálculo** (los temas: elástico y malla, leyes plásticas, fases, SSR, agua, soportes, juntas y XFEM, leyes avanzadas, dinámico, térmico, probabilístico), cada una con **sus fuentes (autor y año), los valores por defecto que cambian el resultado (regla 12) y los casos que la validan**, enlazados; un test exige que cada caso esté en algún tema y que cada caso nombrado exista. (iii) **F1 en cada diálogo** abre su tema; un test exige que todo diálogo de `gui/dialogs/` tenga el suyo | RF-6, RF-7, RF-9; H2 |
| D9 | 9: las páginas de los casos | **Generadas** por `validacion/paginas.py` (sin dependencias: HTML estático, sin recursos de fuera) en `build/paginas/`, una por caso y un índice, a partir de `caso.md`, `esperado.json` y **el registro de la versión**: `validacion/registro.py`, un decorador `@registro.caso("NNN-…")` en cada test de un caso y `registro.mide(...)` con lo medido, que **solo escribe con `OGR_FEM2D_REGISTRO=<carpeta>`** (sin ella no hace nada: regla 5) y anota el veredicto del test (cumple o no, con el error si falla); el banco anota igual. **Un test** exige que cada caso tenga al menos un test decorado o vaya al banco. Sin historia por versión (la historia son los changelogs). **Las comparaciones en la misma lista, marcadas «comparación, no validación»**. Las páginas, **en español**, como las fichas. Un caso sin registro en la corrida dice «no medido en esta versión»; uno que falla, «no cumple» (RF-12) | Lo que calcula la versión, anotado por el test que lo mide, sin reescribir 35 archivos ni guardar capturas como valor esperado |
| D10 | 10: tutoriales | **Tres, sobre modelos propios** (nunca los de la referencia): **1, un túnel circular en roca elástica** (dibujar, materiales, tensión de campo, mallar, calcular, consultar σθ en la pared frente a Kirsch); **2, el factor de seguridad de un talud por reducción de resistencia** (frente a Bishop y Morgenstern 1960, en Griffiths y Lane 1999, ejemplo 1); **3, la filtración hacia un pozo en un acuífero confinado** (frente a Thiem 1906, en axisimetría). Cada uno: su página en la ayuda (es y en), con cada paso por su menú; su `modelo.ogrfem2d` en `tutoriales/NN-…/`, **construido por las operaciones** que corresponden a esos menús (`tutoriales/construir.py`); **un test** lo construye otra vez (igual al guardado), lo calcula y compara con la solución cerrada con una tolerancia escrita antes de medir, propia de su malla gruesa (no es un caso de validación: regla 9). Viajan en el instalador y se abren como copia desde la ayuda | Un tutorial vivo (RF-8) que no puede quedarse atrás del programa |
| D11 | 11: cada cuánto un instalador | **Con cada etiqueta `vX.Y.Z` que suba la propietaria**, no con cada 0.0.x: `release.yml` corre con la etiqueta (o a mano, sin publicar) y crea la versión de GitHub con los cinco instaladores y sus notas; **la etiqueta debe ser la versión del paquete**, o no publica | Como Slip2D; la decisión de publicar es suya |
| D12 | 12: un instalador por programa | **Uno por programa**, como Slip2D. El de la suite, fuera | Fijan etiquetas distintas del núcleo |
| D13 | 13: la orden de publicación | `docs/publicar.md` (el procedimiento, en el repositorio) y **`.claude/commands/release.md`** a partir del de Slip2D: la versión en sus sitios, con **`test_release_v0144.py`** como lista que manda (`VERSION_SITES`: `pyproject.toml` y `ogr_fem2d/__init__.py`, una versión `X.Y.Z`; los pines del núcleo y de `ogr-gui`, etiquetas; lo que ya comprobaba `test_project_setup_v001`, que las dos coinciden, que su changelog existe y que el núcleo importado es el fijado, sigue allí), el changelog con lo encontrado, la suite entera, las páginas de los casos con el registro, y el resumen antes del commit. **Pido su OK** al archivo de herramientas del agente | Lo pide el RF-13 |
| D14 | 14: marcas sin escribirlas | **Un test con las palabras partidas** («Rocs» + «cience»), el patrón de OGR-Core y de Slip2D, que recorre el código, la ayuda, los tutoriales, las páginas generadas y los avisos; se lee a sí mismo. Las fichas y el changelog quedan fuera de su alcance (no se distribuyen) | El patrón que la suite ya usa |
| D15 | 15: idioma por defecto | **El del sistema la primera vez** (español si el sistema está en español, inglés si no), y el guardado después: lo que ya hace `gui/app.py`. El asistente de Windows, igual | Ya está así |
| D16 | RF-2: qué comprueba el instalado | **La autoprueba de la 006** (`--self-test`: el caso 007 abierto, mallado bit a bit, calculado y consultado por la ventana, dentro de su tolerancia contra Lamé) **más un tutorial** (el 1, contra Kirsch), en el programa instalado, sin pantalla. **No todos los casos**: viven en los tests (muchos se montan en Python y algunos tardan horas); la suite entera ya corre en la CI sobre **el mismo motor compilado** de la rueda. «Idéntico bit a bit a la suite» se exige donde se puede medir: la malla del caso | Lo comprobable en el instalado, con referencia externa |
| D17 | Comprobar los instaladores | `packaging/check_installers.py`, como Slip2D: instalar en silencio, autoprueba del instalado, icono, acceso y vínculo de `.ogrfem2d`, actualizar encima (Windows) y desinstalar sin dejar archivos. **Windows, en este PC**; macOS y Linux, en la CI (a mano o con la etiqueta) | Lo que la 011 de Slip2D comprueba |
| D18 | El archivo del proyecto | **`.ogrfem2d` asociado** al programa instalado en los tres sistemas («Proyecto de OGR FEM2D», con su icono, doble clic); el programa abre el archivo de su argumento (ya lo hace) y, si no existe o no se puede leer, abre la ventana vacía y dice por qué | H1 y la 011 de Slip2D |
| D19 | El menú Ayuda | **Temas de ayuda (F1)**, **Tutoriales**, **Casos de validación**, ─, **Buscar actualizaciones…** (dice la versión instalada y dónde se publican; **no contacta con nada**), ─, **Acerca de** (versión, núcleo y `ogr-gui` con sus versiones, licencia, el enlace al fuente de la versión, los avisos de terceros y los iconos). Todo por `tr()` | La nota de la carpeta A: el de la suite, no el de la referencia |
| D20 | El icono | **El de la web** (`../../Web/desarrollo/iconos/`), copiado a `ogr_fem2d/gui/resources/app/` (SVG, ICO, ICNS y PNG): ventana, asistente, accesos, documentos `.ogrfem2d` | El diseño ya está hecho, por la propietaria |
| D21 | Partes y versiones | **A, v0.0.144**: spec, plan y tareas; el test de versiones, el de marcas y la orden de publicación. **B, v0.0.145**: la ayuda (páginas por menú y por cálculo, F1 en los diálogos, el menú Ayuda, «Acerca de», avisos de terceros). **C, v0.0.146**: los tutoriales. **D, v0.0.147**: el registro y las páginas de los casos. **E, v0.0.148**: los instaladores (`packaging/`, el icono, el vínculo, `release.yml`, Windows comprobado aquí). **F, v0.0.149**: el cierre (la suite con el registro, las páginas, el changelog) | Como las specs anteriores |
| D22 | Regla 7 | Nada de esta spec cambia un número: **un test** calcula un caso con y sin el registro y da los mismos bits; los ajustes nuevos (idioma, ayuda) no tocan el cálculo | Ningún ajuste que no haga nada; ninguno que cambie lo que no debe |

### Consecuencias en el resto del proyecto

- `plan_de_desarrollo.md`: la fila de la 032.
- `validacion/README.md`: el registro y las páginas; `README.md`: instalación y descargas.
- **Para la propietaria** (hallazgos): la suite tiene dos modelos de ayuda (D7); el empaquetado se
  repite por programa (D2), candidato a una pieza común si llega un tercer programa con instalador; el
  hijo de un trabajo en el programa congelado sigue resuelto en cada programa (pendiente en OGR-Core).

## Depende de

- Spec 001 (el congelado y las ruedas, D6) y `006-interfaz-y-calculo` (la interfaz que se congela,
  la autoprueba, el menú Ayuda, la traducción).
- Spec `004-modelo-y-proyecto`: el `modelo.ogrfem2d` de cada caso y tutorial.
- Cada spec de cálculo, para su página de ayuda y sus casos.

## Contexto y objetivo

Hoy el programa solo se usa desde el árbol de fuentes, con el `.venv`. Para que lo use un ingeniero
hacen falta tres cosas, que el plan agrupa como trabajo transversal: un **instalador** por versión
publicada que funcione sin Python en las tres plataformas, a partir del congelado de la 006; la
**ayuda de usuario**, en español y en inglés, al día con todo lo que hace el programa, con
**tutoriales**; y la **página de cada caso de validación** con lo que calcula la versión, que es lo que
permite auditar el programa (`mission.md`: un resultado que no se puede comprobar no vale nada).

## Usuarios / actores

- **El ingeniero** que instala el programa sin saber Python, en Windows, macOS o Linux.
- **El docente y el estudiante**, que siguen los tutoriales.
- **Quien audita un resultado**: lee la página del caso, su fuente y su tolerancia, y lo repite.
- **La propietaria**, que publica cada versión con su instalador y sus páginas.

## Historias de usuario

- H1: Como ingeniero quiero instalar una versión concreta con un instalador y abrirla sin tener
  Python, para usarla en un equipo de trabajo.
- H2: Como ingeniero quiero pulsar F1 o ir al menú Ayuda y leer, en mi idioma, qué hace la entrada o
  el diálogo que tengo delante, de dónde sale su fórmula y qué valores por defecto cambian el resultado.
- H3: Como estudiante quiero seguir un tutorial paso a paso con un modelo que se abre y calcula.
- H4: Como auditor quiero ver, para cada caso de validación, su fuente científica, su tipo de
  referencia, su malla, su tolerancia y lo que calcula esta versión, y repetirlo desde el programa.

## Requisitos funcionales (EARS)

**Instalador**

- RF-1: CUANDO la propietaria sube la etiqueta `vX.Y.Z` (o lanza el flujo a mano), EL SISTEMA
  construye en la CI los cinco instaladores de D2 con la interfaz, el motor compilado, los tutoriales
  y los casos, y, con la etiqueta, crea la versión de GitHub con ellos y sus notas (D11); SI la
  etiqueta no es la versión del paquete, ENTONCES no publica y lo dice.
- RF-2: CUANDO se instala en un equipo sin Python, EL SISTEMA arranca, pasa la autoprueba (el caso
  007 por la ventana, su malla bit a bit, y el tutorial 1) y sale con 0 (D16).
- RF-3: EL SISTEMA incluye la licencia AGPL, el enlace al fuente de esa versión y los avisos de cada
  biblioteca congelada y de cada crate del motor (D5).
- RF-4: EL SISTEMA no hace ninguna llamada de red al instalar, al arrancar, al calcular ni al
  «Buscar actualizaciones» (D19).
- RF-5: EL SISTEMA asocia `.ogrfem2d` al programa instalado y abre el archivo de su argumento; si no
  se puede, abre la ventana vacía y dice por qué (D18). Se actualiza encima y se desinstala sin dejar
  sus archivos ni tocar los ajustes y los proyectos (D17).

**Ayuda y tutoriales**

- RF-6: EL SISTEMA ofrece ayuda de usuario en español y en inglés, dentro del programa y sin red,
  alcanzable desde el menú Ayuda (regla 3) y con F1 desde cada diálogo; abre la del idioma de la
  interfaz (D7, D8).
- RF-7: Cada página de un cálculo cita la fuente científica de sus fórmulas (autor y año), lista los
  valores por defecto que cambian el resultado (regla 12) y enlaza los casos que lo validan; no copia
  texto de los manuales del programa de referencia ni nombra productos.
- RF-8: Cada tutorial va con su `modelo.ogrfem2d`, construido por las operaciones, y un test lo
  construye, lo calcula y lo compara con su solución cerrada en cada versión (D10).
- RF-9: SI una acción de menú no tiene su descripción, un diálogo no tiene su tema, un caso no está en
  ningún tema o un texto no tiene su español, ENTONCES un test falla.

**Páginas de los casos de validación**

- RF-10: EL SISTEMA genera, para cada carpeta de `validacion/casos/`, su página a partir de `caso.md`,
  `esperado.json` y el registro de la versión: fuente científica, tipo de referencia (una
  `comparacion` se dice como tal), malla y elemento con que se fijó la tolerancia, tolerancia, lo
  esperado, lo medido y el veredicto (D9).
- RF-11: La página de un caso no lleva el PDF, el texto, las figuras ni el nombre del programa
  comercial (`validacion/README.md`; índice de casos, punto 4; D14).
- RF-12: CUANDO un caso falla o no se midió en la versión, su página lo dice; no se publica una página
  verde de un caso rojo.

**Publicación**

- RF-13: EL SISTEMA tiene una orden de publicación propia: la versión en todos sus sitios con un test
  que los compara, el changelog con lo encontrado, la suite entera en verde, las páginas de los casos
  y el resumen antes del commit (D13).

## Validación numérica

**No aplica**: esta spec no calcula nada ni cambia ningún cálculo. Lo que tiene que demostrar es que el
programa instalado es el probado y que la documentación no miente ni se queda atrás. Esas
comprobaciones sustituyen a los casos:

| Comprobación | Referencia | Qué se compara |
|---|---|---|
| El instalado calcula | Lamé (1852) en Timoshenko y Goodier (1951) §121; Kirsch (1898) en JCZ (2007) §8.5 | La autoprueba del instalado: el caso 007 (malla bit a bit, tolerancia del caso) y el tutorial 1 |
| Los tutoriales calculan | Kirsch (1898); Griffiths y Lane (1999); Thiem (1906), en Davis y DeWiest (1966) | Cada tutorial, construido por las operaciones e igual al guardado, dentro de su tolerancia |
| Sin red | — | Ni la ayuda, ni «Buscar actualizaciones», ni la autoprueba abren una conexión |
| Licencias | — | Cada crate de `Cargo.lock` y cada distribución importada, con su aviso |
| Ayuda completa | — | Toda acción de menú con su descripción, todo diálogo con su tema, todo caso en un tema, todo texto en los dos idiomas, ningún enlace roto |
| Páginas de los casos | — | Una por caso, con fuente, tipo, malla, tolerancia, lo medido y el veredicto; un caso sin test decorado ni banco, error |
| Sin marcas | — | Nada distribuido nombra productos ni marcas comerciales (D14) |
| Regla 7 | — | El registro no cambia un bit (D22) |

## Requisitos no funcionales

- **Ninguna dependencia nueva del programa.** Herramientas de construcción: PyInstaller (aprobado,
  D6 de la 001), Inno Setup 6 y WiX 7.0.1 (D2, con su OK), las de macOS y Linux en la CI.
- Las tres plataformas de la CI; el tamaño de cada instalador y el tiempo de la autoprueba, medidos y
  anotados en el changelog, sin umbral inventado.
- Sin telemetría; sin comprobación automática de versiones.
- Todo texto de la interfaz que añada esta spec pasa por `tr()` (regla 2); toda acción, por un menú
  (regla 3); todo archivo nuevo lleva su cabecera (regla 4).

## Casos límite

| Caso | Qué hace (decisión) |
|---|---|
| Instalar dos versiones; actualizar sobre una anterior; desinstalar | D17: una entrada; actualizar reemplaza; una más vieja que la instalada no se instala (Windows); desinstalar deja ajustes y proyectos |
| Ruta con espacios o no ASCII; usuario sin permisos de administrador | D2: el asistente de Windows deja instalar solo para el usuario; la autoprueba se pasa en una ruta con espacios y «ñ» |
| Sistema sin navegador | No hace falta: la ayuda es del programa (D7) |
| Un caso sin `modelo.ogrfem2d` | Su página lo dice; la ayuda no ofrece abrirlo (como hoy) |
| Un caso rojo o no medido en la versión | D9, RF-12 |
| Ayuda de una función que cambió | La página se corrige con la función: el test de D8 obliga a que exista; su contenido, la revisión de cada spec |
| `.exe` y `.msi` a la vez | Dos entradas; las notas dicen que se use uno (como Slip2D) |

## Fuera de alcance

- La validación misma (cada fase cierra con sus casos) y los pendientes de interfaz de S06.
- Firmar o notarizar; Intel en macOS y ARM; tiendas y repositorios (winget, Homebrew, Flathub).
- La línea de órdenes y el servidor MCP en el instalador (siguen por pip, como en Slip2D).
- Informes en PDF; un servicio alojado; el sitio web; el instalador de la suite (D12).
- Traducciones a otros idiomas que el español y el inglés.

## Criterios de finalización

- [x] Decisiones aprobadas por la propietaria (y su OK a las herramientas de D2 y al archivo de D13): el 2026-12-17 (la
      cabecera; marcado el 2026-12-31, spec 039)
- [x] Los instaladores de Windows construidos; el `.exe` instalado, comprobado, actualizado y
      desinstalado en este PC; el flujo de publicación escrito para los cinco. **El `.msi`, con dos
      comprobaciones pendientes** (fuera de la app) y **macOS y Linux, sin correr** en la CI
- [x] Licencias y avisos dentro del instalador, con su test
- [x] Toda acción de menú con su descripción, todo diálogo con su tema, en español y en inglés, con test
- [x] Cada tutorial con su `modelo.ogrfem2d` construido y calculado por un test
- [x] Cada caso de `validacion/casos/` con su página generada y su resultado de la versión (los del
      banco, «no medidos» en esta versión)
- [x] La orden de publicación de este repositorio, con su test de versiones; el test de marcas
- [x] Changelog con lo encontrado

S06 es de `D_sintesis/` del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`); el árbol de menús, de su carpeta A. El
borrador de alcance (2026-11-23), con sus quince dudas, queda en el historial de este archivo.

## Los RF, uno a uno (2026-12-15)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Escrito: `release.yml` con la etiqueta (o a mano, sin publicar), la etiqueta = la versión, los cinco instaladores. **Sin correr en la CI** hasta que la propietaria suba una etiqueta o lo lance a mano | `packaging/build.py`, `.github/workflows/release.yml`; `test_packaging_v0148::TestTheTag`, `TestTheWorkflow` |
| RF-2 | Hecho en Windows (en este PC): la autoprueba del congelado, fuera del árbol y en una carpeta con «ñ», y la del programa instalado (caso 007 y tutorial 1). macOS y Linux, en la CI | `ogr_fem2d/gui/selftest.py`; `TestTheSelfTestAndTheLauncher` |
| RF-3 | Hecho: `LICENSE`, `THIRD-PARTY-NOTICES.md` (cada distribución y cada crate) y el enlace al fuente de la versión, en el instalador y en «Acerca de» | `packaging/notices.py`; `test_help_v0145::TestTheNotices`, `TestTheHelpMenu` |
| RF-4 | Hecho: ningún socket en la ayuda, «Acerca de», sus avisos ni «Buscar actualizaciones»; la autoprueba no toca las preferencias de la persona | `test_help_v0145::TestNoNetwork` |
| RF-5 | Hecho: `.ogrfem2d` asociado en los tres sistemas (con sus identificadores propios); un archivo que no se abre deja la ventana vacía y lo dice | `TestTheProjectType`, `TestTheArgument`; `check_installers.py` |
| RF-6 | Hecho: la ayuda en el programa, sin red, en los dos idiomas, desde el menú y con F1 en cada diálogo | `test_help_v0145::TestEveryDialog`, `TestBothLanguages` |
| RF-7 | Hecho: doce páginas de cálculo con fuentes, valores por defecto y casos; ninguna marca | `TestTheCalculations`; `test_no_vendor_names_v0144` |
| RF-8 | Hecho: tres tutoriales construidos por las operaciones y calculados por un test | `test_tutorials_v0146` |
| RF-9 | Hecho: los censos de entradas, diálogos, casos y textos, con dientes | `test_help_v0145::TestEveryEntry`, `TestEveryDialog`, `TestTheCalculations` |
| RF-10 | Hecho: una página por caso con lo medido en la versión | `validacion/paginas.py`; `test_case_record_v0147::TestThePages` |
| RF-11 | Hecho: ninguna página con una marca; la del 037, retenida | `test_no_page_names_a_product_nor_loads_anything` |
| RF-12 | Hecho: un caso que falla, en rojo; uno sin medir, dicho | `test_each_case_and_its_verdict` |
| RF-13 | Hecho: `docs/publicar.md`, `.claude/commands/release.md` y el test de versiones | `test_release_v0144` |
