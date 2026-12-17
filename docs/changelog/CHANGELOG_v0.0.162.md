# OGR FEM2D v0.0.162

**Spec 034, T0, T1 y parte A (T2 a T4): la advección del calor por el flujo, en el motor.** Abierta
por la propietaria el 2026-12-16; la spec revisada (D1–D22), el plan, las tareas, la fuente bajada y
las comprobaciones, en su commit. Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **La fuente** (D2): **Kurylyk, McKenzie, MacQuarrie y Voss (2014)**, bajada el 2026-12-16 de la
  página de reimpresiones de McGill a `Referencias/Bibliografia/13_Termico_y_cambio_de_fase/` y
  anotada en su `00_LEEME.md`, con lo que falta para lo que la spec deja fuera (Bredehoeft y
  Papadopulos 1965, que la NRC no deja bajar; el manual de SUTRA; Kurylyk y Watanabe 2013; Frind 1982;
  Lunardini 1998). Las otras dos, ya en la carpeta: McKenzie, Voss y Siegel (2007), la ecuación de la
  energía con advección, y Zienkiewicz y Taylor (2000), su forma de Galerkin (§3.3).
- **La matriz de advección** (D3; `thermal.py`): K_adv,ij = ∫ N_i ρ_w c_w q·∇N_j dV con la velocidad
  de Darcy en cada punto de integración (`ThermalSystem.velocity`, `integration_points`), en T3, T6,
  Q4 y Q8 y en axisimetría, **en los tres solvers**: el estacionario, el método θ y el NCZ con hielo.
- **El balance** (D10): la partida «advection», −Δt 1ᵀK_adv T, el calor que trae el agua; la identidad
  de las filas sigue.
- **El Péclet de celda** (D9): `peclet` y el aviso por elemento con P > 1, con el mayor y su centro.
- Sin velocidad, **los mismos bits**. `docs/motor/termico.md`, la sección de la advección.

## Lo encontrado

- **La ficha de VER-THM-08 lleva exp(+v_t X/α)** en la solución de Lunardini (copiada del manual de la
  referencia): **es exp(−v_t X/α)** (Kurylyk et al. 2014, ec. 33). Con el signo de la ficha, el frente a
  los 20 días sale a 0.061 m; con el bueno, a 0.2536 m, lo que la ficha lee en la figura (≈ 0.25).
- **VER-THM-08 es el caso de referencia 3 de Kurylyk et al. (2014)**: los α, v_t y S_T que la ficha no
  documentaba están en su tabla A1.
- **El prototipo coincide con lo publicado**: el frente del calor latente a los 20 días queda a −1.55 mm
  (−0.61 %) de Lunardini con cualquier malla y paso; Kurylyk et al. dan −1.6 mm (−0.6 %) para su
  numérico (SUTRA, 2000 elementos de 1 mm y 7 millones de pasos) en ese mismo caso.
- **El límite de Péclet de la referencia** (Pe = uL/α > 1000, con L una dimensión característica) no es
  el que decide si Galerkin oscila: lo decide el de cada elemento, P = ρ_w c_w |q| h/(2k), con el límite
  1, deducido aquí y comprobado (con P = 1.01 los nudos ya oscilan; con 0.99, no).
- **El frente de T = 0 se queda en los nudos** con la entalpía concentrada: su error es media celda
  (3.6 mm con 5 mm); el frente del calor latente, el que la energía fija, no depende de la malla. La
  primera redacción del plan pedía 3 mm al primero, menos de lo que el propio prototipo daba: se
  corrigió a 4 mm antes de escribir el caso.

## Comprobado

- `spec/completed/034-termico-agua-y-calor/comprobaciones/adveccion.py`: la solución estacionaria
  (residuo por diferencias, la lectura de la ficha), el Péclet de celda, Lunardini (su ec. 33 y su ec.
  diferencial integrada) y el prototipo con la entalpía y el NCZ de la 033 más la advección.
- `tests/test_advection_v0162.py` (11): la matriz de un T3 frente a su integral; un campo lineal en T3 y
  T6, plano y en axisimetría; la columna estacionaria con el flujo hacia arriba y hacia abajo; q = 0 con
  los bits de sin advección; el flujo horizontal, la recta; el transitorio de 088 a 150 días; la
  capacidad consistente; el deshielo de 089 con el NCZ (el frente latente a 0.25206 m, el del prototipo);
  el Péclet y su aviso; la velocidad mal dada. **Seis mutaciones**, cada una hace fallar alguno.
