# v0.0.170 — Spec 036, parte A: el agua dentro de las juntas; las juntas XFEM con agua, consolidación y dinámico en el motor

Fecha: 2026-12-16.

## Qué hay

- **La presión del agua dentro de las juntas** (D2), conformes (015) y XFEM (031): una sola presión,
  continua, la del terreno a sus dos lados (de Borst 2017, §3.1, ec. 48): la fuerza de la junta pasa a
  ser ∫B_dᵀ(t_d − p n) dΓ, con t_d la tracción de su ley en efectivas. El término de p, como carga de la
  fase en totales (`analysis.joint_water_force`, con la regla de Newton-Cotes de la junta). La presión
  de cada punto, la media de sus caras, cada una el campo de presión de su elemento allí
  (`joint_pressures`, `_pressure_field`). **Desaparece la regla `joint_water`** («la presión dentro de
  la junta es de la fase 4», 015, D7).
- **Los puntos de los elementos cortados en todo lo que se monta por elemento** (D5, D10): el peso por
  punto de la fase, la fuerza del agua (`model_points`, `pore_force`), la fuerza de excavación de un
  cortado con agua, `initial_balance`, la fuerza del exceso congelado; `EngineModel.point_elements()`.
- **La consolidación con XFEM** (D4): `SystemCoupling.parts` y `coupling.part_matrices`, Q, H y S de
  cada parte con sus copias; el exceso de los nudos intermedios y de los puntos, de las esquinas de su
  parte. La junta XFEM es impermeable, como la conforme. `joint_coupled` también para los tramos XFEM.
- **El dinámico con XFEM** (D6): `dynamics.part_mass` (Wells 2001, ec. 5.23 en la base de copias: la
  regla de la masa de la 028 llevada a cada subtriángulo de la parte), `add_masses`; la densidad media
  por los pesos de los puntos; los módulos y el registrador por `points_of`; un contorno que absorbe,
  de campo libre, una entrada o una fuerza dinámica en el lado de un elemento cortado, negado.
- **Las negativas de la 031 que quedan** (D7): XFEM con deformación térmica, «out of spec 036».
- `docs/motor/juntas.md`, `xfem.md`, `agua.md`, `entrada.md`, `consolidacion.md` y `dinamico.md`.

## Qué se encontró

- **La «presión uniforme» no deja quieto un bloque si el agua no está también fuera**: con p uniforme y
  los contornos libres, el esqueleto toma σ′ = +p (tracción) y se hincha, y la junta se abre lo mismo
  (σ′n = +p): es lo correcto, y así lo da el motor. La identidad del parche pone el agua también en el
  contorno (un cuerpo sumergido): entonces no se mueve nada, a 10⁻⁸ de p/E con los cortados (el redondeo
  de sus partes pequeñas, como en la 031) y a 10⁻¹⁷ con la junta conforme.
- **Con ν ≠ 0 y la base sobre rodillos, el campo hidrostático uniaxial no está en el espacio de los T6**
  (la base impide el término x² de u_y que pide el efecto Poisson): la identidad hidrostática va con ν = 0,
  y entonces σ′n de la junta horizontal es σ′_v a 2·10⁻⁸. Con una junta oblicua bajo una tensión que
  varía, el salto varía y el campo ya no es el del terreno: no es una identidad.
- Un parámetro del generador de las fases (`first`) tapado por una variable local con el mismo nombre
  dejaba sin resolver las fases después de la primera: lo vieron los tests de la 019 en la primera
  pasada, antes de ningún commit.
- **Con varios hilos de BLAS el prototipo de una dimensión del caso 093 no avanzaba** (dos procesos a la
  vez se estorbaban en sistemas de 160 × 160); con un hilo tarda dos segundos.

## Tests

`tests/test_joint_water_v0170.py`: 13 tests. La presión uniforme no mueve nada (T3 y T6, oblicua, en X,
conforme) y sin la fuerza de la junta la junta se cierra (los dientes: la prueba quita la fuerza y la
vuelve a poner); bajo carga, las tracciones son las de sin agua; la hidrostática con T6; la XFEM por los
lados = la conforme con agua, en una consolidación y en un dinámico; la XFEM sin instalar = la malla sin
ella en una consolidación y en un dinámico (con la masa consistente, a 10⁻¹⁰); las partes suman la masa
del elemento; las negativas; Rust = referencia. `test_engine_input_v002` pierde el caso de `joint_water`;
`test_xfem_v0139`, la negativa del agua pasa a la de la deformación térmica.
