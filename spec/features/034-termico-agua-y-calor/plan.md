# Plan — Spec 034, el agua y el calor

> **Escrito el 2026-12-16** con D1–D22 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo: las
> fórmulas con su fuente o su deducción, los módulos y el orden.

MVS es McKenzie, Voss y Siegel (2007); KMMV, Kurylyk, McKenzie, MacQuarrie y Voss (2014); Z&T,
Zienkiewicz y Taylor (2000, vol. 1). Las dos primeras en `Bibliografia/13_Termico_y_cambio_de_fase/`,
Z&T en la 01, con sus páginas en el `00_LEEME.md`.

## Formulación

### La ecuación y su forma de Galerkin (D3)

La energía con advección, sin dispersión (MVS ec. 14, con ε S_w v = q; KMMV ec. 16 en una dimensión):

    C ∂T/∂t + ρ_w c_w q·∇T = ∇·(k∇T) + Q

q la velocidad de Darcy (m/s), ρ_w c_w el calor del agua por volumen (las constantes de la 033, D4).
Multiplicando por N_i e integrando por partes solo la conducción (Z&T ec. 3.36 con w = N_i; su u es
−ρ_w c_w q, porque escriben +u·∇φ en A(φ) = 0):

    K_adv,ij = ∫ N_i ρ_w c_w (q_x ∂N_j/∂x + q_y ∂N_j/∂y) dV          (Z&T 3.38a, segundo término)

con dV = dA en deformación plana y 2πr dA en axisimetría. **No simétrica** (Z&T, pág. 52). Se integra
con la regla exacta de la masa de cada elemento (la de la conducción, `mass_rule`), con **q en cada
punto** (D5). El contorno no lleva término nuevo: el natural de Galerkin es k∂T/∂n = 0, y el calor que
el agua saca o mete por él ya está en K_adv (D10).

### Los solvers (D8)

- **Estacionario**: (K + K_conv + K_adv) T = f; con tabla o ley, Picard como la 029.
- **Transitorio sin hielo**: el método θ de la 029 con K + K_adv en lugar de K (constante en la fase:
  q lo es, D5).
- **Con hielo**: el NCZ de la 033 con A = Δt (K + K_conv + K_adv). La descomposición de Jordan y el
  arranque no cambian; los residuos se escalan con la diagonal de A, como antes. Su prueba de
  convergencia pide una matriz de Stieltjes (simétrica): con la advección no se tiene, y si no converge
  se dice (033, D4).
- **El campo inicial estacionario** de la primera fase, con la advección de su flujo.

### El balance (D10)

Sumando todas las filas del sistema (029, D19), la conducción suma cero por columnas y la advección no:
1ᵀK_adv T = ∫ ρ_w c_w q·∇T dV = ∮ ρ_w c_w T q·n dS − ∫ ρ_w c_w T ∇·q dV. Con ∇·q = 0 es el calor que el
agua saca por el contorno. La partida nueva:

    advección = −Δt 1ᵀ K_adv T^θ           (positivo si el agua trae calor)

y la identidad «almacenado = lo que entra» sigue a la tolerancia (con hielo) o al redondeo (sin él).

### El Péclet de celda (D9), deducido

En una dimensión, elementos lineales de longitud h, k y q constantes, la fila de un nudo interior de
(K + K_adv)T = 0 es (Z&T 3.38a en una dimensión: k/h [−1, 2, −1] y ρ_w c_w q/2 [−1, 0, 1]):

    (−1 − P) T_{i−1} + 2 T_i + (−1 + P) T_{i+1} = 0,    P = ρ_w c_w q h/(2k)

Su solución general es T_i = A + B rⁱ con r = (1 + P)/(1 − P): **con P > 1, r < 0 y los nudos oscilan**
(cada uno es un extremo nuevo) sean cuales sean los datos; con P < 1 la solución es monótona. Comprobado
en `comprobaciones/adveccion.txt` (§2: con P = 1.01 los saltos cambian de signo 8 veces en 10 elementos y
la temperatura baja a −0.005 con datos 0 y 1). En dos dimensiones y con elementos cuadráticos es una
estimación (como la cota de la capacidad de la 029): por elemento, **h la extensión de sus esquinas a lo
largo de q** (máx − mín de las proyecciones) y **k la menor**: k₁ × mín(1, k₂/k₁), con tabla la menor de
la tabla, con una ley la de su punto más frío no se sabe antes: **la de la temperatura inicial de la
fase**, y se dice. q, la media de sus puntos.

### Las velocidades (D5)

Del resultado del flujo de la fase (`StageFlow.result.velocity`, una por triángulo del flujo, en m/s).
Para cada elemento activo del calor, sus puntos de la regla de la masa en coordenadas globales y, en
cada uno, el triángulo de los suyos (1 o 4, `FlowMesh.first`/`per`) con la mayor de las menores
coordenadas baricéntricas (lo que ya hace `point_pressures`). El motor recibe un arreglo (e, g, 2) por
clase de elemento; un elemento sin triángulo de flujo, con la advección activada, se niega (D7).

## Las comprobaciones (`comprobaciones/adveccion.py`, T1)

1. **La solución estacionaria** (Bredehoeft y Papadopulos por KMMV ecs. 21–28): residuo de la ecuación
   por diferencias 3.7·10⁻⁷; T(L/2) = 0.109779 °C con el flujo hacia arriba y 0.890221 °C hacia abajo (la
   ficha lee 0.11 y 0.89); N = 4.186000 (la ficha, 4.186). La columna de Galerkin lineal: el error en los
   nudos cae con h² (2.17·10⁻³, 5.41·10⁻⁴, 1.35·10⁻⁴ °C con 15, 30 y 60 elementos).
2. **El Péclet de celda**: monótona con P = 0.5 y 0.99; oscila con P = 1.01 y 3.
3. **Lunardini** (KMMV ec. 33) para VER-THM-08 (su caso 3): α = 5.745·10⁻⁷ m²/s, v_t = 4.1415·10⁻⁶
   m/s, S_T = 0.019168; **X = 0.110442, 0.165118, 0.211374 y 0.253599 m a los 5, 10, 15 y 20 días**,
   igual integrando su ec. (31). **Con el exp(+…) de la ficha, X(20 d) = 0.0608 m**: la errata.
4. **El prototipo**: (a) 088 en transitorio, 30 elementos y 150 pasos: |T(150 d) − estacionario exacto|
   ≤ 0.0006 °C; (b) 089: **el frente del calor latente** (el agua deshelada por unidad de área sobre θ,
   lo que da la parte latente del balance) **no depende de la malla ni del paso**: 0.25204 a 0.25209 m a
   los 20 días con 200 a 1600 elementos y 20 a 320 pasos, **−0.61 % de Lunardini (−1.55 mm); KMMV dan
   −1.6 mm (−0.6 %) para su numérico en este mismo caso** (§4.3.2): el prototipo coincide con lo
   publicado. **El frente de T = 0** (el de KMMV) queda pegado a los nudos: su error es media celda.

## Los módulos

- **`engine/reference/thermal.py`**: `ThermalSystem.velocity` (por elemento, (g, 2) en sus puntos, o
  None), `Assembly.advection()` (la matriz), los tres solvers con ella, el balance con «advection», el
  aviso del Péclet (`peclet`), y `ThermalResult.peclet` (el mayor y su centro). Sin velocidad, nada
  cambia (los mismos bits). `docs/motor/termico.md`, la sección de la advección.
- **`model/model.py`**: `ThermalSettings.advection`.
- **`model/thermal.py`**: la regla de D7, las velocidades del flujo por punto (`_velocities`), las
  notas (D11); `stages(m, flows)` recibe el flujo de cada fase.
- **`results/calculate.py`**: pasa al calor el flujo de cada fase.
- **`model/ogr_file.py`**: la versión 33 (D12); `model/fingerprint.py`, la huella.
- **`results/thermal.py`**, `report`: el balance con su advección y lo dicho con el resultado.
- **`api/ops/thermal.py`**: el ajuste nuevo.
- **`gui/dialogs/thermal.py`**: la casilla.

## Los casos (D15)

Sus tolerancias, de `comprobaciones/adveccion.txt` (el prototipo), con margen, **antes de medir**:

- **088 (VER-THM-07)**: la columna de 0.02 × 0.3 m, **T3 de la malla mapeada, 2 × 30** (h = 0.01 m, P =
  0.07); Ks = 10⁻⁶ m/s, k = 0.01 W/m °C, ρc = 2.5·10⁶ J/m³ °C, ρ_w = 1000, **c_w = 4186** (la ficha);
  0 °C abajo y 1 °C arriba. Tres modelos: cabezas 0.31 arriba y 0.30 abajo (hacia abajo), al revés
  (hacia arriba) y 0.300667 a la izquierda y 0.300 a la derecha con los lados de arriba y abajo
  impermeables (horizontal, q = 3.33·10⁻⁸ m/s). **Estacionario: |T − exacta| ≤ 0.002 °C en los
  nudos** (el prototipo, 5.4·10⁻⁴; el horizontal, la recta al redondeo); **transitorio a 150 días** desde
  0 °C, θ = 1, concentrada, 150 pasos: **≤ 0.003 °C** (el prototipo, 0.0006 °C con la exacta).
- **089 (VER-THM-08)**: la columna de 0.01 × 2 m, **T3, 1 × 400** (h = 5 mm); Ks = 3.17·10⁻⁶ m/s,
  cabezas 3 arriba y 1 abajo (gradiente 1, q = Ks); k = 1.839 W/m °C y ρc = 3.201·10⁶ J/m³ °C
  constantes (la zona helada está a T_f: su k y su C no cuentan, KMMV §2.3), θ = n = 0.5, la curva
  lineal T_f = 0, T_s = −0.0005 (KMMV tabla A1), r = 0, L = 334 000 J/kg, c_w = 4182 (KMMV); −0.001 °C
  al principio y en la base, 1 °C arriba; fases a 5, 10, 15 y 20 días, 20 pasos por fase. **El frente
  del calor latente a ≤ 1 % de Lunardini** (el prototipo, −0.4 a −0.61 %; KMMV, −0.6 %) **y a ≤ 0.2 mm
  del prototipo**; **el frente de T = 0 a ≤ 4 mm** de Lunardini (el prototipo con 400 elementos, 3.6 mm: ese
  frente se queda en los nudos, a 5 mm; la primera redacción de este plan decía 3 mm, que el propio
  prototipo ya pasaba: corregido antes de escribir el caso y de medir el programa en él).

## Orden

A (motor) → B (modelo, archivo, resultados, operaciones) → C (ventana) → D (casos, cierre), cada parte con
la suite entera en verde antes de su commit (AGENTS.md).
