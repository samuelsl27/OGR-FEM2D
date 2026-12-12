# Tareas — Spec 022, elasticidad anisótropa, banco de ensayos (y Duncan-Chang)

> **Escritas el 2026-12-12** con D1–D21 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D21, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila de la 022.
- [x] T0b. **El caso 061 escrito antes de medir** (D19): `caso.md` y `esperado.json` con la fuente,
  las tolerancias y su porqué, y el protocolo del estudio de malla; la solución de la ficha
  comprobada como identidad (`comprobaciones/lekhnitskii.py`).

## Parte A — v0.0.88: el motor

- [ ] T1. **La ley**: `engine/reference/anisotropic.py` (la compliancia, el giro, la reducida, D en
  los dos análisis, `integrate`, `elastic_matrix`, `to_material`, `anisotropic_problems`,
  `ELASTIC_LAWS`, `elastic_key`); la fila 5 (`interface.py`), `solver.LAWS`, la delegación de Rust.

  *Hecho cuando:* con constantes isótropas, D igual a la elástica a redondeo en los dos análisis
  (y σz = ν(σx + σy)); S simétrica y D por D⁻¹ = I; el giro: α y α + π iguales, la energía
  σ·ε la misma en los dos ejes, material y deformación girados lo mismo dan lo mismo en ejes del
  material; el ensayo uniaxial (en un punto) da εj/εi = −νij en la dirección de carga (D3); la
  reducida, ε_z = 0 exacto; la tangente igual a la derivada numérica; cada condición de D7 rechazada
  con su frase; Rust delega (los mismos bits que la referencia).
- [ ] T2. **Lo que pregunta por E y ν**: `elastic_matrix`, la clave de la caché, `ELASTIC_LAWS` en
  sus sitios, `engine/model.py` (la rama de la ley, la regla `anisotropic`).

  *Hecho cuando:* un modelo isótropo da los mismos bits (la suite entera); un modelo de la ley en
  deformación plana y en axisimetría: un escalón por fase, la parcela (un campo lineal exacto en una
  malla distorsionada), las dos variantes iguales; los infinitos, el acoplamiento y los valores por
  punto negados con su regla.
- [ ] T3. **Regla 7 y cierre de la parte A**: cada constante, el ángulo y el tipo mueven el número
  (o no lo mueven donde la fuente dice que no: G13, G23 no existen); `docs/motor/leyes.md` y
  `entrada.md`; el changelog, la versión 0.0.88, la suite entera.

## Parte B — v0.0.89: el modelo, el archivo, los resultados

- [ ] T4. **El material del usuario**: la ley `anisotropic` y sus campos, `plastic`, las reglas
  (constantes por tipo, admisibilidad, E y ν sin uso, la regla `anisotropic`), el archivo 17
  (`ogr_file`, `formato.md`), la traducción.
- [ ] T5. **El informe y las operaciones**: las constantes y el ángulo en el informe y en el
  «decidiendo» (α de defecto dicho, la integración en Python); `material_set` y el catálogo.
- [ ] T6. **Las magnitudes en ejes del material** (D10) y el cierre de la parte B: el changelog, la
  versión 0.0.89, la suite entera.

  *Hecho cuando:* un modelo anisótropo se guarda, se abre, se traduce y se calcula; las reglas, cada
  una con su test; en un material isótropo las magnitudes del material son las globales, y con α
  son las giradas.

## Parte C — v0.0.90: el banco sin Qt

- [ ] T7. **El punto**: `engine/laboratory.py` (los tramos, el Newton de las componentes de
  tensión, las magnitudes del estado).
- [ ] T8. **La probeta**: el modelo de un elemento con T3, T6, Q4 y Q8 (2 × 2), una fase por escalón.

  *Hecho cuando:* el triaxial elástico tiene pendiente E en q–εa y εr/εa = −ν; el edométrico, la
  rigidez del edómetro E(1 − ν)/((1 + ν)(1 − 2ν)); el uniaxial de la anisótropa da sus ν (D3); el
  de Mohr-Coulomb llega a la resistencia (4.10) de JCZ; el punto y la probeta iguales a 1e-8 con la
  elástica, la anisótropa y Mohr-Coulomb, con los cuatro elementos; una diferencia sembrada se ve.
- [ ] T9. **El ensayo del usuario y su operación**: `model/laboratory.py` (kPa, compresión positiva,
  los ensayos con nombre, las curvas de D16, el CSV), `api/ops/laboratory.py`;
  `docs/motor/ensayos.md`; el changelog, la versión 0.0.90, la suite entera.

## Parte D — v0.0.91: la ventana

- [ ] T10. **El material anisótropo en el diálogo de materiales** y **Análisis > Ensayo de
  laboratorio…** (los tramos, los ensayos con nombre, Calcular, las gráficas, Exportar), la
  traducción; la lista por componente de la guía; el changelog, la versión 0.0.91, la suite entera.

## Parte E — v0.0.92: el caso y el cierre

- [ ] T11. **061**: el modelo, su estudio de malla, la medida, la variante con α = 30°.
- [ ] T12. **Cierre de A–E**: «Los RF, uno a uno» en `spec.md`; la ficha con su «Seguimiento»; el
  plan de desarrollo; el changelog, la versión 0.0.92, la suite entera.

## Parte F — Duncan-Chang (a la espera de la fuente, D1)

- [ ] T13. Con Duncan y Chang (1970) en `Bibliografia`: las dudas 5, 6, 8 y 9 a decisiones; la ley
  con su estado y su esquema; el punto contra la hipérbola en el banco; `VER-STR-29`.
