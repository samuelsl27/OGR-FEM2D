# Tareas — Spec 019, no drenado y consolidación acoplada

> **Escritas el 2026-12-11** con D1–D20 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D20, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 019.
- [x] T0b. **Los casos 048 a 051 escritos antes de medir** (D17): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/terzaghi.py`, `mandel.py`, `cilindro.py`, comprobadas con
  diferencias finitas), las tolerancias y su porqué; las mallas y los pasos por fijar.

  *Hecho el 2026-12-11.* Lo encontrado al escribirlos: la errata de de Souza Neto et al. (2008,
  pág. 245: Y = σy/√3 en la ec. 7.155 de Hill; tiene que ser 2k, como su ec. 7.159 y Yu 2006, pág.
  478); la serie de Mandel, escrita primero con un factor 2 de más (la comprobación dio p₀ = q y no
  q/2). Los cuatro, en `PENDING` hasta la parte D.

## Parte A — v0.0.74: el motor

- [x] T1. **El acoplamiento** (`engine/reference/coupling.py`; D2, D3): las matrices de elemento Q,
  H y S del T6/C3 en deformación plana y en axisimetría; la estructura (patrón, fuerzas, rigidez,
  estado).

  *Hecho cuando:* Q, H y S contra campos lineales en un elemento (εv, el caudal, ∫Np Npᵀ).
- [x] T2. **`solve_stage`** (D1, D4, D12): `Model.coupling` y `duration`; el Δt de cada escalón;
  SuperLU; la escala de una fase de disipación.
- [x] T3. **La entrada y `analysis.py`** (D5–D8, D11, D13): `Material.permeability`, `storage`,
  `undrained`; `Stage.duration`, `drained`, `theta`; `EngineModel.water_unit_weight`; las reglas;
  los grados de presión de cada fase, el exceso entre fases, el congelado, el resultado. Empieza
  `CHANGELOG_v0.0.74.md`.

  *Hecho cuando:* la columna edométrica (Kw y sin Kw), Terzaghi en una malla corta, el largo plazo,
  k = 0 = no drenado, Rust = referencia; T3 y juntas plásticas negados.
- [x] T4. **Regla 7 y cierre de la parte A**: θ, Kw, n, k, duración y drenaje mueven el número;
  `docs/motor/consolidacion.md` y `entrada.md`; el changelog, la versión 0.0.74, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.74). Lo encontrado: el drenaje de un contorno a lo largo de
  la fase dejaba un gradiente estacionario y estropeaba las primeras isócronas de Terzaghi (D8
  enmendada: lo pierde en el primer escalón, `imposed_at_start`); `_rotation_reactions` tomaba
  cualquier grado restringido más allá de las traslaciones. Mutaciones, 9 de 9 (θ solo en la
  tangente sobrevivía: la convergencia en una iteración, añadida para ella).

## Parte B — v0.0.75: el modelo, el archivo, la traducción, los resultados, las operaciones y el informe

- [x] T5. **El modelo** (D5–D7, D15): `Material.drainage`, `porosity`, `fluid_bulk`;
  `Stage.consolidation`; `SolverSettings.theta`; sus reglas. El archivo 14 (lee el 13), la huella,
  las ediciones, `docs/modelo/formato.md`. Empieza `CHANGELOG_v0.0.75.md`.
- [x] T6. **La traducción** (D4–D8, D14): los tiempos (al calcular), la permeabilidad y 1/M, los
  contornos drenantes, los escalones de una fase de consolidación, lo que se niega (T3, transitorio,
  SSR acoplado, sin permeabilidad); `consolidation_values` (regla 12).
- [x] T7. **Los resultados** (D11): el exceso por nudo y por punto y la presión total en el `.h5`;
  la magnitud del exceso; `docs/resultados/formato.md`.
- [x] T8. **Las operaciones y el informe** (D15): los argumentos nuevos; la consolidación en el
  informe. Cierre de la parte B: el changelog, la versión 0.0.75, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.75), en un mismo commit con la parte C. Lo encontrado: un
  instante no drena nada (con el contorno drenante en la fase no drenada la presión oscilaba junto a
  él, hasta 1.5 q; D8 al día). Mutaciones de B y C, 8 de 8 (un instante que drena, 1/M, los
  escalones de una consolidación, θ en la huella, la duración en el `.h5`, la consolidación al leer,
  θ y `clear` en los diálogos).

## Parte C — v0.0.76: la ventana

- [x] T9. **Los diálogos**: drenaje, n y Kw; la consolidación de la fase; θ.
- [x] T10. **La interpretación**: el exceso de presión. Cierre de la parte C: censos, la lista por
  componente, el changelog, la versión 0.0.76, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.76).

## Parte D — v0.0.77: los casos y el cierre

- [x] T11. **El caso 048** (CON-01): estudio de malla y de paso, medido y en la suite.
- [x] T12. **El caso 049** (CON-02): lo mismo.
- [x] T13. **Los casos 050** (CON-04) **y 051** (CON-05): lo mismo.
- [x] T14. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/`, el plan de desarrollo
  y la hoja de ruta, las fichas con su «Seguimiento», el changelog de la v0.0.77, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.77; `comprobaciones/estudios_048_051.txt`): 048 (0.34, 0.27,
  0.28, 0.27 y 0.67 % de q; U a 0.0042), 049 (0.44 % en el centro, 0.25 % en la línea), 050 (Hill a
  4.5·10⁻⁶, horquillas 1.19/1.21 y 1.01/1.04, rampas a menos del 1 %) y 051 (4.75/4.9 frente a 4.83).
  Lo encontrado: la factorización de una fase acoplada se repetía en cada iteración aunque la matriz
  fuera la misma (×3 de tiempo; ahora se guarda la última, los mismos bits); una placa demasiado
  rígida deja el residuo en el redondeo (049); la horquilla del 051 depende de las fases; lo que
  entra (un relleno) llevaba el exceso de antes (corregido, con su test). Pendiente de
  la propietaria: cerrar la spec, D1–D20 y CON-03.

*Cerrada el 2026-12-11 por la propietaria*, que aprobó D1–D20 y deja CON-03 (Booker) fuera de los
que la cierran.
