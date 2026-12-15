# OGR FEM2D v0.0.148

**Spec 032, parte E (T17 a T21): los instaladores.** Sin cambios en el cálculo.

## Lo hecho

- **El icono del programa** (D20), el de la web (`Web/desarrollo/iconos`: SVG, ICO, ICNS y PNG de 16 a
  512), en `ogr_fem2d/gui/resources/app/` y en la ventana (`gui/app.py`, `app_icon`).
- **La autoprueba, en el paquete** (`ogr_fem2d/gui/selftest.py`, D16), movida desde
  `poc/freeze/gui.py` para que el árbol, el congelado y los instaladores corran la misma: el caso 007
  por la ventana (su malla bit a bit, el cálculo, las consultas contra Lamé) **y el tutorial 1**
  (construido por sus pasos igual al que lleva, y dentro de su tolerancia contra Kirsch).
- **`packaging/`**, escrito para este programa a partir del de OGR Slip2D (su spec 011), **sin
  tocarlo**: `build.py` (la etiqueta, el congelado, la autoprueba fuera del árbol en una carpeta con
  espacio y «ñ», la carpeta del programa con `LICENSE.txt`, `THIRD-PARTY-NOTICES.md` y `README.txt`,
  y los instaladores de cada sistema), `ogr-fem2d.spec` (PyInstaller, en carpeta: Qt y PySide6
  sustituibles), `launcher.py` (el hijo de los trabajos del núcleo, `--self-test`, el archivo del
  argumento), `check_installers.py`, `windows/` (Inno Setup y WiX, español e inglés), `macos/` y
  `linux/`. **Identificadores propios**: el AppId de Inno Setup y el UpgradeCode de WiX son nuevos
  (con los de Slip2D, un programa reemplazaría al otro al instalarse), el tipo `.ogrfem2d`
  («Proyecto de OGR FEM2D»), `org.opengeorock.fem2d` y `application/x-ogr-fem2d`.
- **Lo que lleva el programa**: los casos de validación (los de la ayuda), los tutoriales, los
  avisos, el icono y las soluciones cerradas de la autoprueba. `poc/freeze/build.py` (la CI de cada
  push) lleva también los tutoriales y los avisos.
- **`.github/workflows/release.yml`**: con la etiqueta `v*` (que sube la propietaria) o a mano; la
  rueda de cada sistema con maturin (como `platform.yml`), congelar, autoprueba, los instaladores,
  comprobarlos en su sistema (Windows en los dos ámbitos, macOS, el `.deb` en Ubuntu y el `.rpm` en
  Fedora) y, solo con la etiqueta, la versión de GitHub con los cinco y las notas de
  `docs/notas/vX.Y.Z.md`. A mano no publica nada.
- `README.md`: el estado (decía «todavía no hay interfaz») y la instalación; `docs/notas/README.md`.

## Lo encontrado

- **Dos tests de la ayuda se colgaban sin fin** al añadir los tutoriales: los de «sin red» (el de la
  006 y el de la parte B) siguen todos los enlaces, y el enlace nuevo `tutorial:` abre un diálogo de
  carpeta **modal**, que sin pantalla nadie cierra. Saltan `tutorial:` como ya saltaban `case:` (los
  dos los prueba su propio test, con la carpeta dada). Un test que abre un diálogo modal no falla: se
  queda esperando.
- **La autoprueba tocaba las preferencias de quien la corre**: abrir la copia del caso 007 apunta el
  modelo en los recientes. En la suite salió como una fuga del archivo de preferencias de la corrida;
  en un programa instalado habría escrito en las de la persona. Ahora corre con una carpeta de
  preferencias propia, temporal.
- **Los textos de Slip2D** que el empaquetado copiado arrastraba (la descripción del `.deb` y del
  `.rpm`, la del `.desktop` con sus palabras clave, la bienvenida de macOS y el README del
  instalador hablaban de equilibrio límite) y **sus identificadores** (el AppId de Inno Setup y el
  UpgradeCode de WiX: con los mismos, instalar un programa habría desinstalado el otro): cambiados, y
  un test lo vigila.
- La autoprueba del congelado escribía su informe como texto (la 006) y la de Slip2D como JSON; se
  queda el texto, que ya leía la CI (`poc/freeze/build.py`).
- **El modelo de un tutorial guarda la versión que lo escribió** (`written_by`): el congelado (0.0.148)
  construyó el tutorial 1 «distinto» del que llevaba (escrito con la 0.0.145) siendo el mismo modelo.
  La comparación (`tutorials.same_model`) deja fuera solo ese campo, con su test de dientes.

## Windows, en este PC (T21)

- **El congelado**: 4 min 32 s; la carpeta del programa, 330 MB. **La autoprueba del congelado**, fuera
  del árbol, en una carpeta con «ñ»: el caso 007 (malla bit a bit; σ y u a 0.0015 P0 y 6·10⁻⁵ u_R(a)
  como mucho, frente a 0.01 y 0.005) y el tutorial 1 (−1.36 % y +0.58 %): **pasa**.
- **Los instaladores**: `OGR-FEM2D-0.0.148-windows-x64-setup.exe`, **93 MB**, y
  `OGR-FEM2D-0.0.148-windows-x64.msi`, **105 MB**.
- **El `.exe` comprobado entero** (`check_installers.py --scope user`): instalación en silencio, una
  entrada de desinstalación con su versión y su editor, el acceso del menú Inicio y ninguno en el
  escritorio, `.ogrfem2d` → «Proyecto de OGR FEM2D» en el idioma de Windows con su orden de apertura,
  la licencia, los avisos y el README junto al programa, **la autoprueba del programa instalado**,
  **un `.ogrfem2d` abierto como con doble clic** (en una carpeta con espacios y «ñ»: la ventana del
  programa instalado se abre con el modelo), instalarlo otra vez encima (una sola entrada), negarse a
  instalarlo sobre una versión más nueva, y desinstalarlo sin dejar carpeta, acceso ni asociación,
  conservando los ajustes.
- **El `.msi`, construido e instalado, pero no comprobado entero desde aquí** (hallazgo, para la
  propietaria): dos comprobaciones fallan **desde dentro de la aplicación de escritorio** en la que
  corre el agente, que ve una copia privada del registro: la del tipo `.ogrfem2d` (el log de Windows
  Installer muestra las claves escritas, `.ogrfem2d` → `OGRFEM2D.Project` y su orden, pero no son
  visibles desde la copia privada; las del `.exe`, escritas por el propio instalador, sí lo son) y la
  del idioma: este PC tiene **la interfaz en español (0x0C0A) y el formato regional en inglés
  (0x0409)**, y Windows Installer aplicó el inglés, mientras Inno Setup aplicó el español. La
  comprobación no se cambió para que pase (regla 6). **Queda por correr** en un terminal normal
  (`python packaging/check_installers.py --scope user --only msi`) o en la CI (`release.yml`, a mano),
  y decidir si el idioma del `.msi` debe seguir a la interfaz o al formato regional. Las dos
  instalaciones de prueba se desinstalaron.
- **macOS y Linux**, solo en la CI: `release.yml` no se ha corrido (con una etiqueta o a mano).

## Los tests

`tests/test_packaging_v0148.py` (12): la etiqueta y sus dientes; los cinco nombres; los
identificadores propios (ninguno de Slip2D) y nada de sus nombres en `packaging/`; `.ogrfem2d` en los
cuatro sitios donde se declara; lo que lleva el programa; la autoprueba desde el árbol (con sus
propias carpetas de preferencias) y el lanzador; el flujo de publicación; el icono en todos sus
tamaños; un archivo que no se abre deja la ventana vacía y lo dice.
