# 009 — Zapata en faja sobre un material con cohesión y rozamiento (Prandtl, φ = 20°)

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso es el ejemplo de §8.4.3 de de Souza Neto et al. 2008) |
| Fuente científica | Prandtl (1921), a través de Davis, R. O. y Selvadurai, A. P. S. (2002), *Plasticity and Geomechanics*, Cambridge University Press, ecs. (5.32)–(5.35), págs. 134–135, y pág. 177 («the first two terms represent the exact solution to the strip load problem without gravity»); el montaje, de Souza Neto, Perić y Owen (2008), *Computational Methods for Plasticity*, Wiley, §8.4.3, ecs. (8.148)–(8.151), págs. 347–350 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado con φ = ψ = 20° (y Drucker-Prager con el ajuste en deformación plana, spec 008, parte B); asiento impuesto por fases en totales |

## Geometría

La del caso 008: zapata rígida y lisa de semianchura b = 3 m en la superficie de un medio sin peso;
medio modelo por simetría, 0 ≤ x ≤ W, −D ≤ y ≤ 0, con y hacia arriba. El dominio lo fija un estudio
(el mecanismo con rozamiento es mayor que el de Tresca), empezando por el del caso 008 (W = D = 30 m).

## Materiales y parámetros

Los de de Souza Neto et al. (§8.4.3): E = 10⁴ MPa (10⁷ kPa), ν = 0.48, c = 0.49 MPa (490 kPa),
φ = 20°. **Flujo asociado** (ψ = 20°), el que da el valor de la solución y el que evita la pérdida de
elipticidad del flujo no asociado (spec 007, RF-8; spec 008, D13); el de ψ = 10° de de Souza Neto et
al. se mide y se anota, sin criterio. Sin peso ni tensión inicial.

## Carga

Como la variante (a) del caso 008: v impuesto en los nudos de la superficie con 0 ≤ x ≤ b, u libre
(lisa), una fase por asiento en totales. La presión media de cada fase es la suma de las reacciones
verticales de esos nudos dividida por b.

## Condiciones de contorno

Las del caso 008: x = 0, u = 0 (simetría); x = W, u = 0; y = −D, u = v = 0.

## Valor esperado y de dónde sale

**P_lim = N_c c**, con N_c = (N_q − 1) cot φ, N_q = N e^{π tan φ} y N = (1 + sin φ)/(1 − sin φ)
(Davis y Selvadurai 2002, ec. 5.33, la solución exacta del medio sin peso, pág. 177): con φ = 20°,
**N_c = 14.8347** (su ec. 5.35 imprime 14.84, un 0.04 % más: el redondeo de su cuenta; «Prandtl's solution, P_lim/c ≈ 14.8» en de Souza Neto et al.,
ec. 8.150), **P_lim = 7.2690 MPa**.

Lo que dan las mallas de de Souza Neto et al. (15.0 con Mohr-Coulomb; 35.7, 17.3 y 15.0 con los tres
conos de Drucker-Prager) **no** es valor esperado: es su discretización. Se anotan para comparar.

## Tolerancia y estudios

En `esperado.json`, escritos antes de la primera medida (spec 008, T7).
