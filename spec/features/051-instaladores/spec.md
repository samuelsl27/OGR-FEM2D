# Spec 051 — Instaladores, al final de todo

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. **Completado con la reproducción terminada (2026-12-29, sin
> aprobar)**, con el §4 de `spec/analisis-reproduccion-2026-12-29.md` (lo caducado): lo que cambió la v0.0.180 en
> los instaladores, el hijo congelado con el núcleo v0.2.36 y la regla de versiones (D9). La reproducción terminada
> no le añade nada más.
>
> Es la última de las specs nuevas del plan de cierre (`spec/plan-de-cierre.md`, §1). Recoge 3 entradas de
> `spec/pendientes.md`, las tres de la spec 032:
> [032-02](../../pendientes.md#p-032-02), [032-03](../../pendientes.md#p-032-03) y
> [032-04](../../pendientes.md#p-032-04).
>
> **Va al final de todo**, por decisión de la propietaria (2026-12-15): «de momento no vamos a hacer instaladores,
> vamos a terminar todas las spec primero». Las tres recomendaciones del plan tienen su «sí» (§2.b):
> - reanudarlos al cerrar lo demás;
> - el `.msi` en español;
> - `release.yml` lanzado a mano para macOS y Linux.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **Todo está escrito y casi nada usado** (spec 032, v0.0.144 a v0.0.149):
  - `packaging/`: `build.py` (el congelado y los instaladores), `check_installers.py` (instalar, comprobar y
    desinstalar), `launcher.py` (el punto de entrada del programa congelado), `notices.py`, `ogr-fem2d.spec`
    (PyInstaller, con su lista `EXCLUDES`) y las carpetas `windows/`, `macos/` y `linux/`;
  - `.github/workflows/release.yml`:
    - corre con una etiqueta `v*` o a mano (`workflow_dispatch`); a mano lo hace todo menos publicar;
    - `check` comprueba que la etiqueta es la versión del paquete;
    - `build` va en `windows-latest`, `macos-15` y `ubuntu-22.04`, con `fail-fast: false`;
    - después, `check-rpm`, en un contenedor Fedora, y `release`;
  - la orden del agente, `.claude/commands/release.md`, y `docs/publicar.md`: preparar, la etiqueta y el push son
    de la propietaria;
  - `tests/test_packaging_v0148.py`, 12 tests (13 desde la v0.0.180, abajo).
- **Windows, en este PC (v0.0.148)**:
  - el `.exe` (Inno Setup 6, 93 MB) comprobado entero con `check_installers.py --scope user`;
  - el `.msi` (WiX 7.0.1, 105 MB), construido e instalado, pero **con dos comprobaciones que fallan desde la app de
    escritorio** (032-03):
    - (a) el tipo `.ogrfem2d`: el registro de Windows Installer muestra las claves escritas, pero la app ve una
      copia privada del registro;
    - (b) el idioma: `MSI_CULTURES` construye el paquete en inglés con el español como transformación incrustada
      (`msi_tools.embed_language`, todos los LCID del español). Este PC tiene la interfaz en español (0x0C0A) y el
      formato regional en inglés (0x0409). Windows Installer aplicó el inglés; Inno Setup, el español.
- **macOS y Linux**: `release.yml` no se ha corrido nunca (032-04). Ni el `.pkg`, ni el `.deb`, ni el `.rpm`.
- **El tamaño**: el congelado del programa pesa en la CI 291 MB en Windows, 340 MB en macOS y **602 MB en Linux**
  (CHANGELOG_v0.0.15). La 039 (D10) mide qué arrastra el de los casos. Lo que encuentre vale también aquí.
  Leído el 2027-01-01 (039-01): el del programa, 329, 373 y 642 MB; lo que más pesa es PySide6 (104, 92 y 132 MB).
  Las cifras de macOS y Linux cuentan dos veces las bibliotecas enlazadas; desde la v0.0.200 ya no.
- **El hijo de un trabajo en el programa congelado** lo resuelve `packaging/launcher.py`. Está pedido a OGR-Core
  (`spec/pedidos/pedido-ogr-core-2026-12-17.md`, punto 9; 006-08 y 032-12).
- **OGR Slip2D** tiene los mismos `MSI_CULTURES` y su spec 011 («Instaladores», en su `spec/features/`) dice que
  el asistente «sale en español si Windows está en español». No dice si mira la interfaz o el formato regional.

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*: este apartado es de la v0.0.178. Entre medias
han entrado la v0.0.180 y la v0.0.181:
- **La v0.0.180 quita la institución del editor** (`docs/changelog/CHANGELOG_v0.0.180.md`): `PUBLISHER` de
  `packaging/build.py`, `AppPublisher` de `windows/ogr-fem2d.iss` y `Manufacturer` de `windows/ogr-fem2d.wxs` son
  ahora «Samuel Sáez López», y `packaging/README.txt`, `notices.py` y `macos/welcome.html` no nombran ninguna
  institución. `test_packaging_v0148.py` gana `test_the_publisher_is_the_author_and_no_institution` (13 tests).
  El `.exe` y el `.msi` comprobados en la v0.0.148 llevaban el editor anterior: lo que se comprobó con ellos (bajar
  de versión, la carpeta con espacios y «ñ») se repite con los de ahora en la corrida a mano.
- **La v0.0.181 sube el núcleo a la v0.2.36.** El hijo de un trabajo sigue sin resolverse allí: en la v0.2.36,
  `ogr_core/api/jobs` sigue lanzando `sys.executable -m ogr_core.api.jobs.worker` y no mira `sys.frozen` (mirado en
  el núcleo instalado el 2026-12-29). El punto 9 del pedido sigue haciendo falta, y `launcher.py` se queda (D7).
  **Desde la v0.0.199 (2026-12-31) el núcleo fijado, v0.2.42, ya lo resuelve** con `ogr_core.api.jobs.freeze_support()`:
  D7 se revisa al abrir esta spec, probándolo con el instalador.
- Lo demás (las herramientas, los tamaños, `release.yml`), **a revisar al abrir**: la v0.0.180 solo cambió la
  cabecera de los flujos de la CI.

### Las fuentes

- **No hay cálculo.** Lo que se valida es la autoprueba del programa instalado, que ya compara con algo externo: el
  caso 007 contra Lamé y el tutorial 1 (spec 032).
- **Cómo elige Windows Installer la transformación de idioma incrustada** (la interfaz o el formato regional): la
  documentación de Microsoft, **por leer en T1**. No está en la carpeta.

### Decisiones

- **D1. Alcance: las tres entradas**, más lo que la 039 (D10) encuentre del tamaño del congelado.
  - No entran el hijo congelado en el núcleo (pedido a OGR-Core) ni nada de lo cerrado en la 032: firmar y
    notarizar (032-13), otras plataformas (032-14) y el índice de Python (032-10).
- **D2. Cuándo**: al cerrar la 050, o antes si la propietaria lo pide. Al abrirla, T1 comprueba que las herramientas
  siguen siendo las aprobadas (PyInstaller 6.22.3, Inno Setup 6 y WiX 7.0.1). Si alguna cambió, se pregunta antes
  de subirla.
- **D3. El idioma del `.msi`: el de la interfaz de Windows**, como el `.exe` (ya aprobado: «español, como la
  interfaz»).
  - T1 lee cómo elige Windows Installer la transformación.
  - Si con la transformación incrustada no se puede seguir a la interfaz, se propone una de dos, para su OK:
    - (i) dejarlo como está y decirlo en las notas: el `.msi` es para quien despliega, y el asistente de cada usuario
      es el `.exe`;
    - (ii) dos `.msi`, uno por idioma.
  - Lo que se decida se le cuenta a la sesión de Slip2D con una nota en `spec/pedidos/`, sin enviarla sin su OK:
    los dos programas tienen la misma construcción.
- **D4. Las dos comprobaciones del `.msi`** (032-03): dos sitios donde la app no estorba.
  - En la CI: `release.yml` a mano, que comprueba los dos ámbitos en el ejecutor de Windows.
  - En un terminal normal de este PC: la propietaria corre `python packaging/check_installers.py --scope user
    --only msi`. Desde la app de escritorio no se puede (ve una copia privada del registro).
  - La comprobación no se cambia para que pase (regla 6).
- **D5. macOS y Linux** (032-04): `release.yml` a mano (`workflow_dispatch`), sin etiqueta.
  - Hace falta que `main` esté subido: el push lo pide la propietaria.
  - Lo que falle se corrige en una rama corta `dev/051-instaladores` (AGENTS.md: la CI, el caso típico), y se fusiona
    con la corrida a mano en verde.
  - **macOS sin máquina**: se da por bueno lo que diga la CI, como en la 027.
- **D6. El tamaño**: con lo que mida la 039 (D10), las exclusiones de `ogr-fem2d.spec` se revisan para Linux.
  - Se dice el tamaño de cada instalador antes y después.
  - No hay un objetivo fijo, porque no hay base para uno. Si algo que se quiere excluir lo importa el programa, se
    queda.
- **D7. El hijo congelado**: se queda `launcher.py`, salvo que el núcleo lo haya resuelto (pedido, punto 9) y la
  etiqueta fijada lo traiga. En ese caso se quita el rodeo, con el test del programa congelado que calcula.
- **D8. La primera versión publicada** (la etiqueta `vX.Y.Z`) **no es de esta spec**.
  - La spec termina con los cinco instaladores comprobados en una corrida a mano.
  - La etiqueta, el push y la versión de GitHub los decide la propietaria, con `docs/publicar.md`. Esta spec deja
    escritas las notas (`docs/notas/vX.Y.Z.md`) si ella da el número.
- **D9. Versiones**: una, v0.0.N, y otra, v0.0.N+1, si la corrida a mano obliga a cambiar `packaging/` o
  `release.yml`.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: las versiones se numeran al abrir la
    spec, a partir de la que tenga `main` ese día (el 2026-12-29, la v0.0.182).
- **D10. Lo que no se toca**: OGR-Core, OGR-GUI y Slip2D. A Slip2D, solo la nota de D3.

## Contexto y objetivo

Hoy OGR FEM2D se instala con Python y pip. Los instaladores (como los de Slip2D) dejan que un ingeniero lo instale
con un doble clic en Windows, macOS y Linux. Están escritos desde la 032 y se pararon a propósito hasta terminar el
resto. Faltan tres cosas: correrlos en los dos sistemas sin máquina, cerrar las dos comprobaciones del `.msi` y
decidir su idioma.

## Usuarios / actores

El ingeniero que instala el programa; quien lo despliega en varios equipos con el `.msi`; la propietaria, que
publica las versiones.

## Historias de usuario

- H1: Como ingeniero quiero instalar OGR FEM2D en mi sistema con un asistente en mi idioma.
- H2: Como quien despliega quiero un `.msi` que registre el tipo `.ogrfem2d` y se desinstale sin dejar nada.
- H3: Como propietaria quiero saber, antes de subir la primera etiqueta, que los cinco instaladores funcionan.

## Requisitos funcionales (EARS)

- RF-1: CUANDO se lanza `release.yml` a mano, EL SISTEMA construye los cinco instaladores en sus tres sistemas y
  los deja como artefactos, sin publicar (D5).
- RF-2: CUANDO se comprueba un instalador, EL SISTEMA lo instala, corre la autoprueba del programa instalado, abre un
  `.ogrfem2d` y lo desinstala sin dejar nada, en su sistema (D4, D5).
- RF-3: CUANDO se instala el `.msi` en un Windows con la interfaz en español, EL SISTEMA muestra el asistente en
  español, o lo que decida D3.
- RF-4: EL SISTEMA registra con el `.msi` el tipo `.ogrfem2d` con su orden de apertura, y la comprobación lo ve
  (D4).

## Validación numérica

**No aplica**: los instaladores no calculan. La autoprueba del programa instalado sí calcula, y ya compara con
referencias externas: el caso 007 contra Lamé y el tutorial 1 (spec 032).

## Requisitos no funcionales

- Los tres sistemas de la 032: Windows x64, macOS ARM (macOS 15) y Linux x86_64 (glibc de Ubuntu 22.04).
- Sin firmar (032, D3).
- El tamaño de cada instalador, en el changelog (D6).

## Casos límite

- Un ejecutor de macOS que no llega (pasó en la 027): se repite. Si no llega, se dice y se cierra como en la 027.
- Un instalador más nuevo ya instalado: se niega a bajar de versión (ya comprobado con el `.exe`).
- Una carpeta con espacios y «ñ»: ya en la comprobación del `.exe`. Se repite con el `.msi`.
- La transformación del español no se aplica: D3.

## Fuera de alcance

- Firmar y notarizar, otras plataformas y tiendas, y las ruedas en el índice de Python: cerrados en el plan de
  cierre (032-10, 032-13 y 032-14).
- El hijo congelado en el núcleo: pedido a OGR-Core.
- Subir la etiqueta y publicar (D8).

## Criterios de finalización

- [ ] Los cinco instaladores construidos y comprobados en una corrida a mano de `release.yml`
- [ ] Las dos comprobaciones del `.msi`, en verde
- [ ] El idioma del `.msi`, el que diga D3, y la nota a Slip2D redactada
- [ ] Todo texto nuevo con traducción española
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; las 3 entradas, marcadas
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D3: si el `.msi` no puede seguir a la interfaz, ¿(i) o (ii)?
- [NECESITA ACLARACIÓN] D4: ¿corre ella la comprobación del `.msi` en un terminal normal, o basta la CI?
- [NECESITA ACLARACIÓN] D8: ¿escribe esta spec las notas de la primera versión publicada?
