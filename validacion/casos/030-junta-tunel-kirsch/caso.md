# 030 — Junta radial desde la pared de un túnel en medio elástico (Kirsch)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-28` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), *Fundamentals of Rock Mechanics*, 4.ª ed., §8.5, ecs. (8.103)–(8.106), proyectada sobre la junta: `spec/completed/015-juntas/comprobaciones/kirsch_junta.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; roca elástica; junta elástica; una fase de excavación |

## Qué comprueba

El elemento junta dentro de un campo no uniforme: **las tracciones de la junta** (σn, τ) a lo largo
de ella frente a las del medio continuo, que son las de Kirsch si la junta no lo perturba. Con la
junta de la ficha (kn = ks = 100 GPa/m) la perturbación existe y se estima antes de medir; con una
casi rígida (10⁸ MPa/m) desaparece, y el caso es la identidad «junta muy rígida = medio continuo»
de la spec y la prueba de que la integración en los nudos no oscila (spec 015, D2).

## Geometría, materiales, contorno y fase

- Hueco de radio a = 4 m; un cuarto de corona a ≤ r ≤ b, 0 ≤ θ ≤ 90°, con **b = 100 a = 400 m**
  (el contorno fijo lejano del caso 001, que allí apartaba la solución un 0.03 %); la ficha usa un
  cuadrado de 122 m con rodillos, a 15 a.
- Roca E = 5000 MPa, ν = 0.3.
- Junta **radial a β = 32°** desde la pared hasta el contorno exterior (la ficha la dibuja así; P09
  la montó desde el centro), extremos abiertos. Con los rodillos de los ejes (u = 0 en θ = 90°,
  v = 0 en θ = 0), el modelo es el de **cuatro juntas simétricas** (±32°, 180° ± 32°): la solución
  de Kirsch no cambia, y la perturbación de cada una es local.
- Tensión inicial σh = 4 MPa (x) y σv = 8 MPa (y) de compresión; el contorno exterior fijo.
- Una fase: la excavación del hueco (el hueco no se malla: la carga es el término de tensión
  inicial). La junta, instalada en esa fase: entra en equilibrio con el campo (spec 015, D5).

## Valor esperado y de dónde sale

Con tracción positiva, s según e_r y n = e_θ (spec 015, D2): σn = σθθ y τ = σrθ de Kirsch en
θ = 32° (`kirsch_junta.py`, que comprueba también las ecuaciones de la ficha). En la pared
σn = −15.51 MPa y τ = 0; |τ/σn| llega a 0.28276 en r/a = 2.542 (15.79°) y tiende a 0.2614 lejos.

## Tolerancias, escritas antes de medir

Se comparan **todos los pares de nudos de la junta con r ≤ 10 a**.

- **Junta de la ficha** (10⁵ MPa/m): σn al **3 %** de su valor de Kirsch en cada par; τ al **3 %**
  del mayor |τ| de Kirsch (2.40 MPa; el borrador decía 2.36, su valor en r/a = 2). Por qué: la flexibilidad de la junta frente a la de la roca a
  la escala del hueco, E/(kn a) = 5000/(10⁵ · 4) = 1.25 %, ablanda la roca en la dirección θ junto a
  la junta y baja la concentración de σθθ en la pared; se estima del doble como mucho (P09 vio de
  −0.6 % a −2 % en la referencia, que no es valor esperado).
- **Junta casi rígida** (10⁸ MPa/m, E/(kn a) = 1.25·10⁻⁵): σn al **1 %** en cada par; τ al **1 %**
  del mayor |τ|. Por qué: la malla; el caso 001 daba σθ en la pared al 0.2 % en sus puntos de
  integración con su malla, y la junta lee la tracción en los nudos, donde las tensiones del T6 son
  un orden menos precisas.

## Malla y resultado

`quarter_annulus` de T6 con una línea de nudos en θ = 32° (n_θ múltiplo de 45), partida por
`mesh.joints.split`: **60 × 90, crecimiento 1.08**. El estudio (el error mayor en r ≤ 10a; σn
relativo en cada par, τ del mayor |τ|):

| Malla | Ficha: σn | Ficha: τ | Rígida: σn | Rígida: τ |
|---|---|---|---|---|
| 30 × 45, 1.1675 | 0.70 % | 4.54 % | 0.68 % | 1.66 % |
| 40 × 45, 1.12 | 0.66 % | 3.60 % | 0.49 % | 0.46 % |
| **60 × 90, 1.08** | **0.64 %** | **3.44 %** | **0.175 %** | **0.347 %** |
| 80 × 45, 1.10 | 0.81 % | 4.19 % | 0.051 % | 0.763 % |
| 100 × 90, 1.08 | 0.81 % | 3.47 % | 0.034 % | 0.206 % |

- **Junta casi rígida**: dentro de su 1 % (la identidad «junta muy rígida = medio continuo», sin
  oscilación en los nudos, D2).
- **Junta de la ficha**: σn dentro de su 3 %; **τ, fuera en el par de la pared** (hallazgo, regla 6):
  Kirsch da 0 y el modelo −0.083 MPa, el 3.44 % del mayor |τ|. No es la malla (3.47 % con
  100 × 90); el desvío cae a −1.7 % en r = 1.01a y a −0.7 % en 1.04a, y sigue a la flexibilidad
  (kn = 10⁶: 0.73 %; 10⁷: 0.38 %): es la perturbación de la junta flexible junto a la pared libre,
  que la estimación previa (hecha para σn) no cubría. **Decisión de la propietaria del 2026-12-08**:
  la tolerancia no cambia; τ al 3 % en todos los pares salvo el de la pared, y en él al 4 %.
