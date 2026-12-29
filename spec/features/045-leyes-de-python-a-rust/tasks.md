# Tareas — Spec 045, las leyes de Python a Rust

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` y el plan de `plan.md`, sin el OK de la
> propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, v0.0.N… (D11).

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el `.pyd` recompilado y la versión del crate subida (038, D11);
- el commit en la rama de D9 (o en `main`, si ella lo elige), sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a las decisiones (D1–D12), y a la rama (D9). Comprobar que la 038 está
  cerrada (D10).
- [ ] T1. **Medir y leer, sin tocar el motor**:
  - el `grep` del ancho (16, `MATERIAL_WIDTH`, `VISCOSITY`, `Geometry.laws`) en `ogr_fem2d/`, `tests/`, `poc/`
    y `rust/`, con la lista en `comprobaciones/ancho.txt`;
  - qué llama el solver fuera de la variante (Duncan-Chang, D30 de la 022; las marcas de la 025);
  - el tiempo de hoy de 055, 061, 062, 065, 066 y 067 con la variante de Rust (que delega), con el equipo libre;
  - la decisión de D6 (Brent) y si el archivo de resultados sube de versión (plan, «La tabla»).
  - Si algo no sale como dicen la spec o el plan, se para y se reporta (regla 6).

## Parte A — v0.0.N: la tabla y la anisótropa

- [ ] T2. La tabla de 24 columnas y `law_data` en `interface.py` y en el solver (D2), con su test.
- [ ] T3. `results/store.py`: guardar y leer `law_data`; leer un archivo de 16 columnas (RF-5), con su test.
- [ ] T4. `lib.rs`: el `match` del tipo y el rechazo de un tipo desconocido (D3, RF-3), con su test.
- [ ] T5. La anisótropa (tipo 5) en Rust, con su identidad (D5) y la regla 7 (RF-2).
- [ ] T6. Sus notas fuera del diálogo y del informe, con la traducción (D8). Changelog; suite; commit.

## Parte B — v0.0.N+1: la curva potencial

- [ ] T7. La curva potencial (tipo 4) en Rust, con el `_solve` y la `_tangent` de `hoek_brown.rs`, y su
  identidad.
- [ ] T8. El caso 055 con Rust, medido (tiempo antes y después). Notas, changelog, suite, commit.

## Parte C — v0.0.N+2: Cam-Clay y Duncan-Chang

- [ ] T9. Cam-Clay (tipo 7), con su identidad y su estado.
- [ ] T10. Duncan-Chang (tipo 6), con su identidad, su estado y la primera corrección de la 022 (D30).
- [ ] T11. Los casos 062 y 065 con Rust. Notas, changelog, suite, commit.

## Parte D — v0.0.N+3: el endurecimiento

- [ ] T12. `brent.rs` (D6), con un test contra `scipy.optimize.brentq` en funciones de prueba.
- [ ] T13. El endurecimiento (tipo 8) con su tabla en `law_data`, su identidad y la ley rehecha del archivo
  (024-05).
- [ ] T14. El caso 066 con Rust. Notas, changelog, suite, commit.

## Parte E — v0.0.N+4: la roca diaclasada

- [ ] T15. Las leyes de junta como funciones de punto en Rust (D7), con su identidad contra `joint.py`.
- [ ] T16. La roca diaclasada (tipo 9) con sus familias en `law_data`, el `solve` y la pseudoinversa, con su
  identidad.
- [ ] T17. El caso 067 con Rust. Notas, changelog, suite, commit.

## Parte F — v0.0.N+5: el cierre

- [ ] T18. Los casos de las seis leyes con Rust en el banco, con el equipo libre; las cifras de tiempo al
  changelog.
- [ ] T19. La CI de la rama en las tres plataformas; la fusión en `main` y el borrado de la rama (D9).
- [ ] T20. `docs/motor/leyes.md`; `spec/pendientes.md` con las 5 entradas marcadas; los criterios de
  finalización; changelog; suite; commit.
