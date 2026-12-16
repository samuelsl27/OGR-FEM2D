# Tareas — Spec 036, juntas con agua; XFEM con agua, consolidación y dinámico

> **Escritas el 2026-12-16** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Si una tarea pide tocar `rust/`, se para y se propone la
rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22; de Borst (2017) y Wells (2001, cap. 5) leídos (ya
  estaban en la carpeta; su fila del `00_LEEME.md`, al día).
- [x] T1. **Las comprobaciones**: `plano_debilidad_con_agua.py`, `onda_por_junta.py` (con el prototipo
  de una dimensión) y `terzaghi_dos_capas.py`.
- [x] T1b. **Los casos 092 a 094 escritos antes de medir el programa** (`caso.md` y `esperado.json`), con
  sus tolerancias de T1.

## Parte A — v0.0.170: el motor

- [x] T2. **La presión del agua en las juntas** (D2): `joint_water_force` en `stage_load`, conformes y
  tramos XFEM; fuera `joint_water`.

  *Hecho cuando:* la presión uniforme con una junta (T3, T6, oblicua, conforme y XFEM, en X) no mueve
  nada y deja σ′n la de sin agua; la hidrostática con T6, σ′n = σ′_v; sin la fuerza de la junta (la
  prueba la quita), se mueve (dientes).
- [x] T3. **Los puntos de los cortados en lo que se monta por elemento** (D5, D10): `point_elements`,
  `stage_load` con pesos por punto, `pore_force`, la excavación con agua, `initial_balance`, el exceso
  congelado; fuera la negativa del agua.

  *Hecho cuando:* la junta XFEM por los lados = la conforme con nivel freático y pesos saturados, a
  redondeo; un cortado que se excava con agua.
- [x] T4. **El acoplamiento por partes** (D4); `joint_coupled` con los tramos.

  *Hecho cuando:* XFEM por los lados = conforme en una consolidación; una junta que no se instala = sin
  junta; la plástica, negada.
- [x] T5. **La masa por partes** (D6), la densidad, los módulos, el registrador; la negativa de los
  contornos sobre un cortado.

  *Hecho cuando:* la masa de un cortado suma ρA y con la junta sin instalar es la del elemento entero
  (consistente y concentrada); XFEM por los lados = conforme en un dinámico; Rust = referencia.
- [x] T6. **Cierre de la parte A**: `docs/motor/` (juntas, xfem, agua, entrada, consolidación,
  dinámico), el changelog, la suite entera.

## Parte B — v0.0.171: el modelo, la traducción y lo que se dice

- [x] T7. **Las presiones por punto en el modelo** (D5, D11): `water`, `cracks`, `flow` con el elemento
  de cada punto; las copias XFEM, un nudo del flujo.

  *Hecho cuando:* un modelo con junta XFEM y nivel freático, con flujo estacionario y con grietas
  calcula, y por los lados es la conforme.
- [x] T8. **Las notas y el informe** (D12, D13): la presión de la junta y su σ′n; las juntas XFEM
  impermeables en una fase acoplada.
- [x] T9. **La ventana y la ayuda** (D14, D20): los textos de la casilla XFEM, de la tabla de la junta y
  de los temas; sus traducciones.
- [x] T10. **Cierre de la parte B**: el changelog, la suite entera.

## Parte C — v0.0.172: los casos y el cierre

- [x] T11. **Caso 092** medido, conforme y XFEM.
- [x] T12. **Caso 093** medido, conforme y XFEM, las tres variantes.
- [x] T13. **Caso 094** medido.
- [x] T14. **Las fichas** VER-XFM-11 a -15 y VER-DYN-10 con su «Seguimiento» (D16); `spec/pendientes.md`
  (D22), `plan_de_desarrollo.md`; el tema de ayuda de los casos.
- [x] T15. **Cierre**: los RF uno a uno en `spec.md`, el changelog, la suite entera, la memoria.

*T2 a T15 hechas el 2026-12-16*: parte A (CHANGELOG_v0.0.170), B (v0.0.171) y C (v0.0.172). T9 se quedó
en la ayuda: la tabla de la junta no cambia (D14 corregida: la nota de D12 dice que σn es efectiva).
