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

- [x] T1. **La ley**: `engine/reference/hardening_soil.py`, los bits `CAP` y `FAILURE`, el tipo 10
  (`interface.py`, `solver.LAWS`).

  *Hecho cuando:* la hipérbola del triaxial y la isótropa con m = 0 a 10⁻⁹; la tangente igual a la
  derivada numérica en estados al azar en deformación plana y axisimetría (cono, rotura, casquete,
  tracción, esquinas); el signo; el estado inicial (en el cono, OCR por el casquete) y sus dos
  errores; cada parámetro mal dado rechazado con su frase.
- [x] T2. **La calibración** (`engine/hardening_soil_calibration.py`).

  *Hecho cuando:* los internos calibrados devuelven E_50, E_oed y K_0^nc a 10⁻⁶; con los internos de
  Benz para la arena densa de su Tabla D.1, a menos del 0.5 %.
- [x] T3. **El motor**: `VALIDATED`, las reglas (`engine/model.py`), el rechazo del SSR.

  *Hecho cuando:* un modelo pequeño con la ley se calcula con la referencia y con la variante de Rust
  (que delega: los mismos bits); cada regla con su test.
- [x] T4. **Regla 7 y cierre de la parte A**: m, R_f, ψ, OCR, s_min, σ_t, E_i^ref, α y K_s/K_c
  mueven el número; `docs/motor/leyes.md` y `entrada.md`; el changelog, la versión 0.0.110, la suite
  entera.

  *T1 a T4 hechas el 2026-12-14* (CHANGELOG_v0.0.110). Lo encontrado: la errata del signo de p² de
  Benz (7.20); E_i^ref puede pasar de E_ur^ref (Benz lo publica así); el casquete solo con p > 0;
  dos familias en la misma esquina, de tres en tres; en el vértice los multiplicadores no son
  únicos. Mutaciones, 8 de 8 (el signo de p², el 2 de 2q_a/E_i, el γᵖ de la rotura, s_min, el corte
  de Rowe, el factor del casquete, el γᵖ inicial, el corte a tracción hasta c cot φ).

## Parte B — v0.0.111: el modelo, el archivo, los resultados

- [x] T5. **El material en el modelo**: los campos `hs_*`, las reglas, la traducción con la
  calibración, el archivo 22 (`ogr_file`, `formato.md`).
- [x] T6. **El informe y las operaciones**: la ley con su fuente y su caso, los internos y los
  valores por defecto (RF-2, RF-4); `material_set`; el catálogo.
- [x] T7. **Los resultados**: las tres magnitudes, el factor de resistencia, los puntos por región;
  el changelog, la versión 0.0.111, la suite entera.

  *Hecho cuando:* un modelo con Hardening Soil se guarda, se abre, se traduce y se calcula; los
  internos calculados se muestran; E_50^ref, E_oed^ref y K_0^nc mueven el número a través de la
  calibración, y los internos dados también.

  *T5 a T7 hechas el 2026-12-14* (CHANGELOG_v0.0.111). Lo encontrado: el túnel de prueba con c =
  10 kPa y α = 1 no converge en 4 escalones (sí en 10, y con c = 50 kPa); el cálculo, lento.

## Parte C — v0.0.112: la ventana

- [x] T8. **Hardening Soil en Materiales** (con los internos calculados a la vista), **las regiones y
  las magnitudes en la interpretación**; la traducción; la lista por componente de la guía; el
  changelog, la versión 0.0.112, la suite entera.

  *Hecha el 2026-12-14* (CHANGELOG_v0.0.112).

## Parte D — v0.0.113: el caso y el cierre

- [x] T9. **068**: la medida (A a E), el test; las comparaciones F (Benz) y G (Hostun) en
  `comprobaciones/`.
- [x] T10. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-CNS-01` y `EJ-EXC-01`; el
  plan de desarrollo; el changelog, la versión 0.0.113, la suite entera.

  *T9 y T10 hechas el 2026-12-14* (CHANGELOG_v0.0.113): 068 cumple, el peor 2.3·10⁻¹² en el punto
  y en la probeta frente a 10⁻⁹ y 10⁻⁸; la identidad de E, 3.8·10⁻¹¹. Las partes A a D van en un
  commit, con la suite entera. Cerrada por la propietaria el 2026-12-14
  («ok a todo cierra 026»), con D1–D26 aprobadas y los hallazgos aceptados.
