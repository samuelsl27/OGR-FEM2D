# Tareas — Spec 030, la deformación térmica en el análisis tensional

> **Escritas el 2026-12-15** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22; los borradores 033, 034 y 035 (D1); las filas en
  `plan_de_desarrollo.md`.
- [x] T0b. **Los casos 078 a 080 escritos antes de medir el programa** (D19): `caso.md` y
  `esperado.json`; el prototipo del cilindro hueco que deduce y contrasta la referencia y estima el
  error (`comprobaciones/cilindro_hueco.py`).

## Parte A — v0.0.134: el motor

- [x] T1. **La deformación térmica de un punto** (`engine/reference/thermal_strain.py`): D 4 × 4 de
  cada ley admitida, S = D Δε₀, las negadas con su porqué (D4).

  *Hecho cuando:* el mismo predictor se cumple en cada ley admitida, elástica y plástica, y no en
  Duncan-Chang.
- [x] T2. **`solve_stage` con deformación térmica** (D3, D11): el desplazamiento de σₙ por incremento,
  la escala, la iteración 0; las vigas (D9); la dinámica y la acoplada, negadas.

  *Hecho cuando:* el bloque coaccionado y la columna libre (plano y axisimetría; T3, T6, Q4, Q8), a
  redondeo; el vértice de Mohr-Coulomb y de Hoek-Brown en la referencia y en Rust; la viga coaccionada
  y la libre; los incrementos cortados y automáticos; sin deformación térmica, los mismos bits.
- [x] T3. **Las fases** (`engine/model.py`, `engine/analysis.py`): los totales por fase y el
  incremento (D8), el elemento que entra, las vigas activas; `same_data`.
- [x] T4. **Cierre de la parte A**: regla 7, `docs/motor/termico.md`, el changelog, la suite entera.

  *T0 a T4 hechas el 2026-12-15* (CHANGELOG_v0.0.134): 18 tests; el mismo predictor en las ocho leyes
  admitidas, el bloque coaccionado y la columna libre en los cuatro elementos y las dos hipótesis, los
  vértices de Mohr-Coulomb y Hoek-Brown en las dos variantes, la viga; mutaciones 7 de 7. Encontrado:
  el endurecimiento sin iniciar (negado) y, de antes, la referencia sin grados libres (reportado).

## Parte B — v0.0.135: el modelo, el archivo, los resultados y las operaciones

- [x] T5. **El modelo y su traducción** (D5–D11): `expansion` en las propiedades; los totales por punto
  desde las temperaturas de la 029; las reglas.
- [x] T6. **El archivo 27 y la huella** (D15).
- [x] T7. **Los resultados** (D14): la deformación térmica en el `.h5`, el catálogo, la consulta; los
  valores que deciden.
- [x] T8. **Las operaciones, el informe**, el SSR que se mueve, el anillo frente a (247), y el cierre de
  la parte B.

  *T5 a T8 hechas el 2026-12-15* (CHANGELOG_v0.0.135): 17 tests; la columna por todo el programa, los
  totales, el anillo frente a (247), la huella de la v0.0.133, la regla 7 en el terreno, la viga y el
  SSR; mutaciones 5 de 5. Encontrado: el factor del SSR no cambia con la dilatación (D13).

## Parte C — v0.0.136: la ventana

- [x] T9. **Los campos α** en los diálogos de las propiedades térmicas y del revestimiento; la magnitud
  en Interpretar; la traducción; la lista por componente; el cierre de la parte C.

  *T9 hecha el 2026-12-15* (CHANGELOG_v0.0.136): 4 tests; mutaciones 2 de 2.

## Parte D — v0.0.137: los casos y el cierre

- [x] T10. **078 a 080**: los modelos, la medida y los tests.
- [x] T11. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-THM-15` y `-16`; el plan de
  desarrollo; el changelog, la versión 0.0.137, la suite entera.

  *T10 y T11 hechas el 2026-12-15* (CHANGELOG_v0.0.137): los tres casos **cumplen** con los números
  predichos (078, a 10⁻¹²; 079, a 3·10⁻¹¹; 080, los errores del prototipo); 4 tests. Las partes B, C y D
  van en un commit. Queda el OK de la propietaria a D1–D22.

**Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D22 aprobadas. El código es el
de a0b6865. Sin subir.
