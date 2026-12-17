# Tareas — Spec 032, distribución, ayuda y páginas de los casos

> **Escritas el 2026-12-15** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`.

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22; la fila en `plan_de_desarrollo.md`.

## Parte A — v0.0.144: la base de la publicación

- [x] T1. **El test de versiones** (D13).
  *Hecho cuando:* cada sitio, cambiado en una copia, lo hace fallar; los dos pines son etiquetas.
- [x] T2. **El test de marcas** (D14). Lo que encuentre, informado antes de corregir.
  *Hecho cuando:* una marca escrita en un archivo temporal de su alcance lo hace fallar.
- [x] T3. **La orden de publicación**: `docs/publicar.md` y `.claude/commands/release.md`.
- [x] T4. Cierre de la parte A: changelog v0.0.144, suite entera, commit.

  *T0 a T4 hechas el 2026-12-15* (CHANGELOG_v0.0.144, `5f86bfc`): la suite entera en verde (2678).

## Parte B — v0.0.145: la ayuda

- [x] T5. **La estructura**: el árbol de páginas, `entries.py` con cada acción de las dos ventanas
  descrita, las páginas de menú generadas.
- [x] T6. **Los temas** (`topics.py`): fuentes, valores por defecto, casos; `TOPIC_CASES`;
  `DIALOG_TOPICS` y F1 en los diálogos; las páginas de primeros pasos, al día.
- [x] T7. **El menú Ayuda** (D19): tutoriales, casos, buscar actualizaciones, «Acerca de» con las
  versiones, el enlace al fuente y los avisos; `THIRD-PARTY-NOTICES.md` y su test (D5).
- [x] T8. **El español** de todo lo nuevo; los tests de la parte; la lista de la guía de interfaz;
  changelog v0.0.145, suite entera, commit.
  *Hecho cuando:* los censos de RF-9 en verde y con dientes; ningún socket.

  *T5 a T8 hechas el 2026-12-15* (CHANGELOG_v0.0.145): 23 tests; el censo de los diálogos cazó dos que
  faltaban en la tabla al escribirla.

## Parte C — v0.0.146: los tutoriales

- [x] T9. **`tutoriales/`**: `tutorial.json` de los tres, con su tolerancia escrita **antes de medir**.
- [x] T10. **`construir.py`** por las operaciones; los tres `modelo.ogrfem2d`.
- [x] T11. **Las páginas** de los tutoriales en la ayuda (es y en) y abrir una copia del modelo.
- [x] T12. **El test** (construir = guardado, calcular, comparar); changelog v0.0.146, suite, commit.

  *T9 a T12 hechas el 2026-12-15* (CHANGELOG_v0.0.146): los tres cumplen (túnel −1.36 % y +0.58 %,
  talud +1.90 %, pozo +0.17 %); construir dos veces da el mismo archivo. Commit con D y E (sus suites
  van juntas).

## Parte D — v0.0.147: el registro y las páginas

- [x] T13. **`validacion/registro.py`** y su test (sin la variable no envuelve; con ella, veredictos;
  los mismos bits, D22).
- [x] T14. **La adopción**: el decorador en cada test de cada caso, `mide` donde hay un dict; el banco
  anota. El censo: cada caso, decorado o en el banco.
- [x] T15. **`validacion/paginas.py`** y su test; `validacion/README.md`.
- [x] T16. Changelog v0.0.147, suite, commit.

  *T13 a T16 hechas el 2026-12-15* (CHANGELOG_v0.0.147): 75 tests decorados en 29 archivos; 037, 063 y
  064, pendientes por la suite; la página del 037, retenida (nombra un producto).

## Parte E — v0.0.148: los instaladores

- [x] T17. **El icono** en el paquete y en la ventana (D20).
- [x] T18. **La autoprueba** en `gui/selftest.py` (el caso 007 y el tutorial 1); el archivo del
  argumento que no se puede abrir (D18).
- [x] T19. **`packaging/`** para este programa: `build.py`, `ogr-fem2d.spec`, `launcher.py`,
  `windows/`, `macos/`, `linux/`, `README.txt`, `check_installers.py`.
- [x] T20. **`release.yml`** y las notas de la versión (`docs/notas/`); el README con la instalación.
- [x] T21. **Windows en este PC**: `.exe` y `.msi` construidos, instalados en silencio, autoprueba,
  actualizar encima, desinstalar; tamaños y tiempos al changelog v0.0.148; suite, commit.

  *T17 a T21 hechas el 2026-12-15* (CHANGELOG_v0.0.148): el congelado pasa su autoprueba; el `.exe`
  (93 MB) comprobado entero en este PC; el `.msi` (105 MB) construido e instalado, con dos comprobaciones
  que no se pueden hacer desde la app (el registro privado; el idioma con interfaz en español y formato
  en inglés): pendientes en un terminal normal o en la CI; macOS y Linux, solo en la CI, sin correr.

## Parte F — v0.0.149: el cierre

- [x] T22. **La suite entera con el registro** y las páginas generadas de él.
- [x] T23. **El cierre**: criterios de `spec.md`, la fila del plan, changelog v0.0.149, commit.

  *T22 y T23 hechas el 2026-12-15* (CHANGELOG_v0.0.149): la suite entera con el registro, las páginas
  y el cierre; el banco no se corrió (sus 19 casos, «no medidos en esta versión»).
