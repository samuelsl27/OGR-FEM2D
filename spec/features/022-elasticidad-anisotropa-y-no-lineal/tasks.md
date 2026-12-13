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

- [x] T1. **La ley**: `engine/reference/anisotropic.py` (la compliancia, el giro, la reducida, D en
  los dos análisis, `integrate`, `elastic_matrix`, `to_material`, `anisotropic_problems`,
  `ELASTIC_LAWS`, `elastic_key`); la fila 5 (`interface.py`), `solver.LAWS`, la delegación de Rust.

  *Hecho cuando:* con constantes isótropas, D igual a la elástica a redondeo en los dos análisis
  (y σz = ν(σx + σy)); S simétrica y D por D⁻¹ = I; el giro: α y α + π iguales, la energía
  σ·ε la misma en los dos ejes, material y deformación girados lo mismo dan lo mismo en ejes del
  material; el ensayo uniaxial (en un punto) da εj/εi = −νij en la dirección de carga (D3); la
  reducida, ε_z = 0 exacto; la tangente igual a la derivada numérica; cada condición de D7 rechazada
  con su frase; Rust delega (los mismos bits que la referencia).
- [x] T2. **Lo que pregunta por E y ν**: `elastic_matrix`, la clave de la caché, `ELASTIC_LAWS` en
  sus sitios, `engine/model.py` (la rama de la ley, la regla `anisotropic`).

  *Hecho cuando:* un modelo isótropo da los mismos bits (la suite entera); un modelo de la ley en
  deformación plana y en axisimetría: un escalón por fase, la parcela (un campo lineal exacto en una
  malla distorsionada), las dos variantes iguales; los infinitos, el acoplamiento y los valores por
  punto negados con su regla.
- [x] T3. **Regla 7 y cierre de la parte A**: cada constante, el ángulo y el tipo mueven el número
  (o no lo mueven donde la fuente dice que no: G13, G23 no existen); `docs/motor/leyes.md` y
  `entrada.md`; el changelog, la versión 0.0.88, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.88). Lo encontrado: dos erratas de Jaeger, Cook y
  Zimmerman (2007) en §5.10 ((5.182) y (5.191), sin uso); la parcela en axisimetría con una ley
  anisótropa necesita σr = σθ y τrz = 0 (el test elige el campo). «Un escalón por fase» es de la
  traducción (parte B). Mutaciones, 12 de 12.

## Parte B — v0.0.89: el modelo, el archivo, los resultados

- [x] T4. **El material del usuario**: la ley `anisotropic` y sus campos, `plastic`, las reglas
  (constantes por tipo, admisibilidad, E y ν sin uso, la regla `anisotropic`), el archivo 17
  (`ogr_file`, `formato.md`), la traducción.
- [x] T5. **El informe y las operaciones**: las constantes y el ángulo en el informe y en el
  «decidiendo» (α de defecto dicho, la integración en Python); `material_set` y el catálogo.
- [x] T6. **Las magnitudes en ejes del material** (D10) y el cierre de la parte B: el changelog, la
  versión 0.0.89, la suite entera.

  *Hecho cuando:* un modelo anisótropo se guarda, se abre, se traduce y se calcula; las reglas, cada
  una con su test; en un material isótropo las magnitudes del material son las globales, y con α
  son las giradas.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.89). El archivo pasa a la 17 (sin claves nuevas); las
  magnitudes en ejes del material, solo con un material anisótropo.

## Parte C — v0.0.90: el banco sin Qt

- [x] T7. **El punto**: `engine/laboratory.py` (los tramos, el Newton de las componentes de
  tensión, las magnitudes del estado).
- [x] T8. **La probeta**: el modelo de un elemento con T3, T6, Q4 y Q8 (2 × 2), una fase por escalón.

  *Hecho cuando:* el triaxial elástico tiene pendiente E en q–εa y εr/εa = −ν; el edométrico, la
  rigidez del edómetro E(1 − ν)/((1 + ν)(1 − 2ν)); el uniaxial de la anisótropa da sus ν (D3); el
  de Mohr-Coulomb llega a la resistencia (4.10) de JCZ; el punto y la probeta iguales a 1e-8 con la
  elástica, la anisótropa y Mohr-Coulomb, con los cuatro elementos; una diferencia sembrada se ve.
- [x] T9. **El ensayo del usuario y su operación**: `model/laboratory.py` (kPa, compresión positiva,
  los ensayos con nombre, las curvas de D16, el CSV), `api/ops/laboratory.py`;
  `docs/motor/ensayos.md`; el changelog, la versión 0.0.90, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.90). Lo encontrado: en la probeta, la deformación se
  impone con su campo homogéneo en todos los nudos (con solo la cara, el primer tanteo del motor no
  es homogéneo y Mohr-Coulomb con ψ = 0 falla en su vértice); en el punto, el predictor elástico;
  un estado no homogéneo (ejes que acoplan el corte) se niega. La identidad, de 1e-16 a 1e-12.

## Parte D — v0.0.91: la ventana

- [x] T10. **El material anisótropo en el diálogo de materiales** y **Análisis > Ensayo de
  laboratorio…** (los tramos, los ensayos con nombre, Calcular, las gráficas, Exportar), la
  traducción; la lista por componente de la guía; el changelog, la versión 0.0.91, la suite entera.

  *Hecha el 2026-12-12* (CHANGELOG_v0.0.91).

## Parte E — v0.0.92: el caso y el cierre

- [x] T11. **061**: el modelo, su estudio de malla, la medida, la variante con α = 30°.
- [x] T12. **Cierre de A–E**: «Los RF, uno a uno» en `spec.md`; la ficha con su «Seguimiento»; el
  plan de desarrollo; el changelog, la versión 0.0.92, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.92). 061 con n = 40 (14 400 Q8): σθ 0.336 y 0.682 %, u
  0.038 y 0.032 % (α = 0 y 30°), en la suite. Las partes A a E van en un commit, con la suite entera.

## Parte F — Duncan-Chang (fuente conseguida el 2026-12-13; D22–D33)

- [x] T13. Las fuentes leídas (Duncan y Chang 1970; Duncan et al. 1980; Potts y Zdravković 1999);
  las dudas 5, 6, 8 y 9 a decisiones, con las de la propietaria (D26, D27, D24 y los casos); la spec,
  el plan y estas tareas.
- [x] T14. **Los casos escritos antes de medir**: 062, 063 y 064, con las curvas de las figs. 15–16,
  19 y 18 leídas y su tolerancia de lectura; las fichas con lo que la fuente aclara.
- [x] T15. **F1, v0.0.93, la ley y el motor**: `duncan_chang.py` (módulos, rama, punto medio,
  tangente), el tipo 6 y su delegación, la primera corrección, las reglas; sus tests en un punto
  (la hipérbola en el límite y su orden, Eur, ν, B y sus límites, E_f, σ3 ≤ 0, la tangente contra
  diferencias, el signo); `docs/motor/leyes.md`; el changelog, la suite entera.
- [x] T16. **F2, v0.0.94, el modelo y la ventana**: el material, sus reglas, el archivo 18, la
  traducción, el informe, las operaciones, los resultados, el banco con Duncan-Chang (la identidad
  del punto y la probeta), Materiales; el changelog, la suite entera.
- [x] T17. **F3, v0.0.95**: el caso 062 (`VER-STR-29`).
  *T14–T17 hechas el 2026-12-13* (CHANGELOG_v0.0.93 a v0.0.95): la ley, el modelo, la ventana y
  062 dentro de su tolerancia; 063 y 064 escritos antes de medir.
- [x] T18. **F4, v0.0.96**: el escalón del cálculo de la fuente (D33, decisión de la propietaria
  del 2026-12-13 tras la evaluación de las tres salidas: el Newton no convergía con la ley de la
  fuente, CHANGELOG_v0.0.95) y el caso 063 (`VER-STR-15`), con su estudio.
- [x] T19. **F5, v0.0.97**: el caso 064 (`VER-STR-14`), con su estudio, y el cierre de F («Los RF,
  uno a uno», el plan de desarrollo).
  *T18 y T19 hechas el 2026-12-13* (CHANGELOG_v0.0.96 y v0.0.97): con el escalón de D33 cada
  escalón converge con su primera corrección y las dos zapatas llegan al final; **063 y 064 son
  hallazgos** (ninguna malla de su familia cumple el criterio escrito; 063, convergido a 1.5 t/ft²,
  +49 % de la fuente; 064 se hunde entre 5 y 10 psi), sin malla fijada y pendientes en la suite
  con su motivo; las tolerancias no cambian. Las fichas, fuera del repositorio, para la propietaria.

*Cerrada el 2026-12-13 por la propietaria*, con D1–D33 aprobadas y los hallazgos aceptados (063 y 064
fuera de su tolerancia, pendientes en la suite con su motivo).
