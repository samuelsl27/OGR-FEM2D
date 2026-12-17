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

En `esperado.json`, escritos antes de la primera medida (spec 008, T7). Lo que dieron los estudios
(T8 y T12, 2026-12-04; `spec/completed/008-leyes-plasticas/comprobaciones/estudios_2026-12-04/`), con
los criterios como estaban:

- **Dominio**: W = D = 30 m. Con 60 m, P(32 δe) cambia un 0.42 %, menos del 0.5 % del criterio (la de
  60 m no pasa de 32 δe: en 48 no converge, hallazgo de robustez).
- **Malla**: h0 = 0.25 m, g = 1.5^(1/4), 1924 T6: **P_lim a +1.471 %** de N_c c, meseta 0.003 %. Con
  h0 = 0.5 m, +2.901 %; con 0.125 m el error sigue bajando (+0.69 % en 8 δe) pero no converge en 12 δe
  (robustez, spec 011). La de 0.25 es la primera que cumple.
- **Drucker-Prager**, con esa malla: el ajuste en deformación plana, **+1.470 %** y meseta 0.003 %, la
  carga del Mohr-Coulomb; el cono exterior da 2.4227 N_c c y el interior 1.1724 N_c c, los dos por
  encima (35.9 c y 17.4 c; de Souza Neto et al. dan 35.7 y 17.3 con su malla, que no son valor
  esperado).
- **No asociado** (ψ = 10°, sin criterio): no converge en 1 δe (llega a 0.375 de esa fase,
  `LineSearchError`); anotado para la spec 011.

## Dónde se corre

**En el banco** (`validacion/banco.py`, `validacion/README.md`), no en la suite: con su malla, las dos
variantes y los tres ajustes son unos 20 minutos. En la suite queda lo barato del caso
(`tests/test_cases_009_010_v0018.py`, `tests/test_bench_v0020.py`): lo que dice su `esperado.json`,
que Rust da lo de la referencia en la malla gruesa, y que en ella Drucker-Prager ajustado en
deformación plana da la carga del Mohr-Coulomb y los conos más.
