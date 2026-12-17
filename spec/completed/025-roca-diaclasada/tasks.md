# Tareas — Spec 025, roca diaclasada

> **Escritas el 2026-12-14** con D1–D24 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D24, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila de la 025.
- [x] T0b. **El caso 067 escrito antes de medir el programa** (D18): `caso.md` y `esperado.json`
  con la fuente, la tolerancia y su porqué; la referencia (`tests/_jointed_rock_025.py`) y la lectura
  de la figura (`comprobaciones/figura_418.py`).

## Parte A — v0.0.106: el motor y el banco

- [x] T1. **La ley**: `engine/reference/jointed_rock.py` (los planos, el escalón, la búsqueda, la
  tangente, el estado, `reached`, `jointed_rock_problems`, `reduced`), `JOINT` en `laws.py`, el tipo 9
  (`interface.py`, `solver.LAWS`).

  *Hecho cuando:* la tangente igual a la derivada numérica con una, dos y tres familias, Coulomb y
  Barton-Bandis, con la matriz elástica, Mohr-Coulomb y Hoek-Brown, en el corte, la tracción y la
  esquina; los planos muy resistentes dan la matriz a redondeo (RF-4); el estado final cumple todas
  las condiciones (λ ≥ 0, todos dentro, los activos en su superficie, el signo); el signo (un
  biaxial de compresión desliza con γᵖ del signo de τ y dilata con ψ); la marca (`reached`) por
  mecanismo; cada parámetro mal dado rechazado con su frase; la ley rehecha de su fila no integra.
- [x] T2. **El banco con el cortante libre** (`engine/laboratory.py`, D17): el punto y la probeta.

  *Hecho cuando:* con una ley isótropa, el cortante libre da lo mismo que el sujeto; con un plano
  inclinado, el punto y la probeta (T6 y Q8) dan lo mismo a 10⁻⁸; lo que no se puede (axisimetría,
  la lateral en deformación) se rechaza con su frase.
- [x] T3. **El motor**: la marca por mecanismo en el solver, las leyes con la geometría, las reglas
  (`engine/model.py`), el SSR (`reduction.py`).

  *Hecho cuando:* un modelo con la ley se calcula con la referencia y con la variante de Rust (que
  delega: los mismos bits); el residual de un plano cae en la probeta a la resistencia residual; las
  reglas, cada una con su test; el SSR reduce la matriz y la familia marcada, y no la otra.
- [x] T4. **Regla 7 y cierre de la parte A**: el número de familias, el criterio, el residual, la
  dilatancia, la tracción y la casilla del SSR mueven el número; `docs/motor/leyes.md`, `entrada.md`
  y `ensayos.md`; el changelog, la versión 0.0.106, la suite entera.

  *T1 a T4 hechas el 2026-12-14* (CHANGELOG_v0.0.106). Lo encontrado: la errata de la Fig. 4.18
  de JCZ; ningún texto describe el retorno entero (D5); el banco rechazaba una ley que acopla el
  cortante. Mutaciones, 12 de 12 (una equivalente, n → −n, sustituida por un giro de 90°).

## Parte B — v0.0.107: el modelo, el archivo, los resultados y el postproceso

- [x] T5. **Las familias del material y el postproceso en el modelo**: `JointFamily`,
  `Material.families`, `Ubiquitous`, las reglas, la traducción, el archivo 21 (`ogr_file`,
  `formato.md`), la huella.
- [x] T6. **El informe y las operaciones**: las familias en el informe y en el «decidiendo»;
  `material_set` y `ubiquitous_set`; el catálogo.
- [x] T7. **Los resultados**: las familias en el archivo de resultados, las seis magnitudes, el factor
  de resistencia, el postproceso (`results/ubiquitous.py`) y su magnitud, lo que dice el cálculo; el
  changelog, la versión 0.0.107, la suite entera.

  *Hecho cuando:* un modelo con familias se guarda, se abre, se traduce y se calcula; las magnitudes
  valen lo que el estado en los puntos y NaN fuera; el factor del postproceso es el calculado a mano
  en una tensión uniforme, con «tracción» y el menor con la roca; cambiar el postproceso no cambia la
  huella.

  *T5 a T7 hechas el 2026-12-14* (CHANGELOG_v0.0.107). Lo encontrado: un túnel con planos débiles
  colapsa (la fase acaba con la negativa de la ley en el iterado que diverge); dos defensas más en
  la búsqueda del conjunto activo; un factor infinito no se dibuja.

## Parte C — v0.0.108: la ventana

- [x] T8. **Las familias en Materiales**, **la plastificación y las magnitudes en la interpretación**
  y **el diálogo de juntas ubicuas** con su menú; la traducción; la lista por componente de la guía;
  el changelog, la versión 0.0.108, la suite entera.

  *Hecha el 2026-12-14* (CHANGELOG_v0.0.108).

## Parte D — v0.0.109: el caso y el cierre

- [x] T9. **067**: el estudio (`comprobaciones/estudio_067.py`), la medida, el test.
- [x] T10. **Cierre**: «Los RF, uno a uno» en `spec.md`; el plan de desarrollo; la tabla de fuentes
  de `Bibliografia/00_LEEME.md`; el changelog, la versión 0.0.109, la suite entera.

  *T9 y T10 hechas el 2026-12-14* (CHANGELOG_v0.0.109): 067 cumple, el peor 9.2·10⁻¹³ en el punto y
  2.1·10⁻¹¹ en la probeta frente a 10⁻⁶. Las partes A a D van en un commit, con la suite entera.

*Cerrada el 2026-12-14 por la propietaria*, con D1–D24 aprobadas y los hallazgos aceptados.
