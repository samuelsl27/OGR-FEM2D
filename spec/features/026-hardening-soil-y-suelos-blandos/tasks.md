# Tareas — Spec 026, Hardening Soil

> **Escritas el 2026-12-14** con D1–D26 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D26, y la fila de la 026 en `plan_de_desarrollo.md`;
  las dos fuentes nuevas en `Referencias/Bibliografia/10_Suelos_endurecimiento/` y su índice.
- [x] T0b. **El caso 068 escrito antes de medir el programa entero** (D17): `caso.md` y
  `esperado.json` con la fuente, la tolerancia y su porqué; la referencia en forma cerrada
  (`tests/_hardening_soil_026.py`).

## Parte A — v0.0.110: el motor

- [ ] T1. **La ley**: `engine/reference/hardening_soil.py`, los bits `CAP` y `FAILURE`, el tipo 10
  (`interface.py`, `solver.LAWS`).

  *Hecho cuando:* la hipérbola del triaxial y la isótropa con m = 0 a 10⁻⁹; la tangente igual a la
  derivada numérica en estados al azar en deformación plana y axisimetría (cono, rotura, casquete,
  tracción, esquinas); el signo; el estado inicial (en el cono, OCR por el casquete) y sus dos
  errores; cada parámetro mal dado rechazado con su frase.
- [ ] T2. **La calibración** (`engine/hardening_soil_calibration.py`).

  *Hecho cuando:* los internos calibrados devuelven E_50, E_oed y K_0^nc a 10⁻⁶; con los internos de
  Benz para la arena densa de su Tabla D.1, a menos del 0.5 %.
- [ ] T3. **El motor**: `VALIDATED`, las reglas (`engine/model.py`), el rechazo del SSR.

  *Hecho cuando:* un modelo pequeño con la ley se calcula con la referencia y con la variante de Rust
  (que delega: los mismos bits); cada regla con su test.
- [ ] T4. **Regla 7 y cierre de la parte A**: m, R_f, ψ, OCR, s_min, σ_t, E_i^ref, α y K_s/K_c
  mueven el número; `docs/motor/leyes.md` y `entrada.md`; el changelog, la versión 0.0.110, la suite
  entera.

## Parte B — v0.0.111: el modelo, el archivo, los resultados

- [ ] T5. **El material en el modelo**: los campos `hs_*`, las reglas, la traducción con la
  calibración, el archivo 22 (`ogr_file`, `formato.md`).
- [ ] T6. **El informe y las operaciones**: la ley con su fuente y su caso, los internos y los
  valores por defecto (RF-2, RF-4); `material_set`; el catálogo.
- [ ] T7. **Los resultados**: las tres magnitudes, el factor de resistencia, los puntos por región;
  el changelog, la versión 0.0.111, la suite entera.

  *Hecho cuando:* un modelo con Hardening Soil se guarda, se abre, se traduce y se calcula; los
  internos calculados se muestran; E_50^ref, E_oed^ref y K_0^nc mueven el número a través de la
  calibración, y los internos dados también.

## Parte C — v0.0.112: la ventana

- [ ] T8. **Hardening Soil en Materiales** (con los internos calculados a la vista), **las regiones y
  las magnitudes en la interpretación**; la traducción; la lista por componente de la guía; el
  changelog, la versión 0.0.112, la suite entera.

## Parte D — v0.0.113: el caso y el cierre

- [ ] T9. **068**: la medida (A a E), el test; las comparaciones F (Benz) y G (Hostun) en
  `comprobaciones/`.
- [ ] T10. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-CNS-01` y `EJ-EXC-01`; el
  plan de desarrollo; el changelog, la versión 0.0.113, la suite entera.
