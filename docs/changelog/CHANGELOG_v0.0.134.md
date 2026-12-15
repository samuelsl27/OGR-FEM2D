# OGR FEM2D v0.0.134

**Spec 030, T0, T0b y parte A (T1 a T4): la deformación térmica en el motor tensional.** Abierta por la
propietaria el 2026-12-15; la spec revisada (D1–D22), el plan, las tareas, los borradores 033 a 035 de
la partición (D1) y los casos 078 a 080 escritos antes de medir, en su commit. Sin tocar `rust/` ni el
núcleo.

## Lo nuevo

- **La spec se parte** (D1): la 030 es la deformación térmica en el análisis tensional, el único bloque
  del borrador con todas sus fuentes en la carpeta (Zienkiewicz y Taylor 2000 §4.2.4 y §5.2.3; Jaeger,
  Cook y Zimmerman 2007 §7.8; Timoshenko y Goodier §135). El cambio de fase y las leyes de propiedades
  van a la **033**, el agua con el calor a la **034** y los contornos especiales a la **035**, como
  borradores con el texto que les tocaba.
- **`engine/reference/thermal_strain.py`**: D 4 × 4 de cada ley admitida, el desplazamiento
  S = D·αΔT·(1, 1, 1, 0) por punto, y las leyes negadas con su porqué (D4).
- **`solve_stage(..., thermal_strain=, beam_thermal_strain=)`** (D3): en cada incremento, la tensión de
  partida de cada punto se da a la variante como σₙ − Δλ·S. El predictor de toda ley de elasticidad
  lineal queda σₙ + D(Δε − Δλ ε₀) **con la componente fuera del plano**, que la deformación de tres
  componentes no puede llevar. La fuerza de S, en la escala del residuo; con todo su peso en grados
  impedidos (un bloque coaccionado), es la escala. Ninguna variante cambia: Rust recibe la tensión
  desplazada.
- **Las vigas** (D9): cada componente resta (1 + ν)·Δλ·ε₀ de su deformación axial (la tira en
  deformación plana, coherente con el E/(1 − ν²) de la 013); `beam.point_functions` interpola en sus
  puntos.
- **Las fases** (D8): `Stage.thermal_strains` y `Stage.beam_thermal_strains`, en totales; el motor
  toma la diferencia con la fase anterior en los puntos activos en las dos; `same_data` las compara; la
  regla `thermal_strain` valida su tamaño.
- **Lo que se niega**: Duncan-Chang, Cam-Clay y Hardening Soil con deformación térmica (su rigidez
  depende de la tensión); el endurecimiento y ablandamiento con su estado sin iniciar (lo iniciaría con
  la tensión desplazada, 024 D8); una fase dinámica o acoplada (D11).
- `docs/motor/termico.md`, la sección de la deformación térmica.

## Lo encontrado

- **THM-15 y THM-16: la referencia no pone la deformación térmica fuera del plano** (T12 §1.2.E, «i = 1
  o 3»). En deformación plana, la columna libre se alarga (1 + ν)αΔT (ZT 4.28; T&G (b)): las fichas dan
  αΔT, lo mismo solo con ν = 0.
- **El cilindro hueco de Timoshenko y Goodier**: las constantes de la pág. 412 dan σ_r y σ_θ de (247) a
  10⁻¹³ y σ_z de (247) menos la C₃ de los extremos libres (`comprobaciones/cilindro_hueco.py`). Una fila
  de Q8 con w = 0 es el elemento cuadrático de una dimensión: el prototipo predice el error del programa
  (con 16 elementos, 3.4·10⁻⁶ en u y 1.5·10⁻⁴ en σ_θ).
- **El endurecimiento y ablandamiento no es una ley de solo la tensión de prueba** cuando su estado está
  sin marcar: inicia su parámetro con la tensión de partida (024, D8). Con el estado iniciado, sí.
- **Anomalía de antes, sin corregir** (regla 6): **la referencia no resuelve una fase sin ningún grado
  de libertad libre** (`factorise_tangent` reduce una matriz vacía: «zero-size array to reduction
  operation»); Rust sí. Aparece con un bloque de todos sus nudos coaccionados y deformación térmica.
  Queda para que la propietaria decida.
- **Un fallo mío, encontrado por el test con dientes**: el bucle de las fases ya ha sustituido
  `was_active` por el de la fase actual cuando se resuelve; el incremento térmico toma ahora la
  actividad de la fase anterior, guardada antes.

## Comprobado

- `tests/test_thermal_strain_v0134.py` (18): **el mismo predictor** en las ocho leyes admitidas (plano y
  axisimetría donde valen; elástico y plástico; a 10⁻¹⁰) y su fallo en Duncan-Chang; **el bloque
  coaccionado** (σ = −EαΔT/(1 − 2ν)) y **la columna libre** ((1 + ν)αΔT en plano con σ_zz = −EαΔT;
  αΔT en axisimetría, sin tensión) en T3, T6, Q4 y Q8, a 10⁻¹⁰, con una corrección; **los vértices** de
  Mohr-Coulomb (c cot φ) y Hoek-Brown (s σ_ci/m_b) al enfriar, en la referencia y en Rust; una fase
  entera en Rust; **el flujo plástico** de una columna confinada que se calienta, Rust igual a la
  referencia; incrementos cortados y automáticos con el mismo final; sin deformación térmica, los mismos
  bits; **los totales** y el elemento que entra; **la viga** coaccionada (N = −E′A(1 + ν)αΔT) y la libre;
  las negaciones.
- `tests/test_engine_input_v002.py`: el censo de las reglas del motor, con `thermal_strain`.
- Mutaciones (por script), 7 de 7: el signo del desplazamiento, sin su zz, la iteración 0 de las vigas,
  la fracción del incremento, el 1 + ν de la viga, el total de un punto inactivo, la fracción de las
  vigas sin pasar.
