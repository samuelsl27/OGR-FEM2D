# v0.0.176 — Las specs cerradas pasan a `spec/completed/`

Fecha: 2026-12-17.

## Qué hay

- **Las specs 001 a 037, cerradas por la propietaria, están en `spec/completed/`** (con `git mv`, la historia
  de cada archivo se conserva). En `spec/features/` queda solo `000-plantilla`: desde ahora guarda las specs
  abiertas.
- **La regla, en `AGENTS.md`** (decisión de la propietaria del 2026-12-17): al cerrarla, una spec pasa a
  `completed` con las rutas que la citan, **y no se reabre ni vuelve a `features`**. Lo que deja fuera va a
  `spec/pendientes.md` y se resuelve en una spec nueva, que en su revisión dice qué identificadores recoge y
  enlaza su origen, o, si es un fallo de una spec cerrada, en una versión puntual que cita su identificador
  (como la v0.0.138 y la v0.0.173). La plantilla añade el paso a sus criterios de finalización, y el
  `README.md` explica las dos carpetas y el registro de pendientes.
- **Las rutas**: 323 menciones de `spec/features/NNN-…` en 244 archivos versionados pasan a
  `spec/completed/NNN-…`. Son de tres clases:
  - **código que lee las comprobaciones al ejecutarse**: unos 30 tests que cargan las soluciones cerradas de
    `comprobaciones/`, el autotest de la ventana (`ogr_fem2d/gui/selftest.py`), los dos empaquetados
    (`packaging/build.py` y `poc/freeze/build.py`, que meten en el programa las soluciones de la 002) y los
    scripts de comprobación que importan los de otra spec;
  - **referencias en texto**: los `caso.md` y `esperado.json` de los casos de validación, los changelogs, los
    ADR, `docs/motor/` y `spec/pendientes.md`;
  - **sin cambiar a propósito**: `spec/constitution/plan_de_desarrollo.md` (cuenta dónde estaban los borradores
    el 2026-11-23) y las trazas de error guardadas en `spec/completed/008-…/comprobaciones/estudios_2026-12-04/`
    (con rutas de Windows, son la salida de aquel día).
  Cada archivo se reescribió byte a byte, con los finales de línea que tenía.

## Qué se encontró

- **Mover una carpeta de spec no es solo cambiarla de sitio**: el código lee las comprobaciones de las specs
  al ejecutarse, y en los empaquetados van dentro del programa. Esa fue una de las razones para que una spec
  cerrada no vuelva a `features`: con cada ida y vuelta habría que cambiar otra vez las rutas.

## Suite

La suite entera con el registro (`--jobs 8`): ver el commit.
