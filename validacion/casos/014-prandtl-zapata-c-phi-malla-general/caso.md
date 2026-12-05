# 014 — Zapata en faja con cohesión y rozamiento, con malla general y por el modelo (Prandtl, φ = 20°)

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso es el ejemplo de §8.4.3 de de Souza Neto et al. 2008) |
| Fuente científica | Prandtl (1921), a través de Davis, R. O. y Selvadurai, A. P. S. (2002), *Plasticity and Geomechanics*, Cambridge University Press, ecs. (5.32)–(5.35), págs. 134–135, y pág. 177; el montaje, de Souza Neto, Perić y Owen (2008), §8.4.3, ecs. (8.148)–(8.151), págs. 347–350 (la del caso 009) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado con φ = ψ = 20°; asiento impuesto por fases en totales |
| Modelo | `modelo.ogrfem2d` (spec 004) |

El caso 009 (su variante de Mohr-Coulomb asociado) con la **malla general** de la spec 003 y **por el
modelo** (spec 008, T21; spec 004, D4). El caso 009 no cambia (regla 9). Drucker-Prager no se repite
aquí: es del caso 009.

> **Estado (2026-12-05): la malla, fijada por su estudio (h = 0.25 m, 2940 elementos); el caso, dentro de
> su tolerancia: P_lim a +1.182 %.** La tolerancia y el estudio se escribieron antes de medir (commit
> `b5656a6`) y no han cambiado.

## Geometría, material y condiciones

Las del caso 009: el medio modelo 0 ≤ x ≤ W, −D ≤ y ≤ 0, con **W = D = 30 m** (el dominio que fijó el
estudio del caso 009: con 60 m, P cambia un 0.42 %), y el contorno externo con un vértice en (b, 0),
b = 3 m. E = 10⁴ MPa, ν = 0.48, c = 0.49 MPa, φ = ψ = 20° (flujo asociado); sin peso ni tensión inicial
(el modelo guarda en kPa: E = 10⁷, c = 490).

- Tramo x = 0: restricción en x (simetría).
- Tramo x = W: restricción en x.
- Superficie (de (W, 0) a (0, 0)): libre.
- Fondo: el defecto del contorno externo, fijo en x e y.

## La zapata

Rígida y lisa: un **desplazamiento impuesto en y** sobre el tramo (b, 0) → (0, 0), libre en x. Una fase
por asiento, en totales: en la fase k el asiento es f_k δ, con δ = 0.00402 m y los dieciséis factores del
caso 009 (de 0.25 a 64). δ es una escala, no una comparación: el asiento elástico de la zapata rígida
bajo P = N_c c que da el caso 009 con su malla (0.0040195 m), con tres cifras.

La presión media de cada fase es menos la suma de las reacciones verticales de los nudos del tramo de
la zapata, dividida por b.

## Valor esperado y de dónde sale

El del caso 009: **P_lim = N_c c**, con N_c = (N_q − 1) cot φ, N_q = N e^{π tan φ} y
N = (1 + sin φ)/(1 − sin φ) (Davis y Selvadurai 2002, ec. 5.33): con φ = 20°, N_c = 14.8347 y
**P_lim = 7.2690 MPa**. Se compara la presión media de la última fase (64 δ), con **tolerancia del 2 %**,
la del caso 009; y la meseta: |P(64 δ) − P(48 δ)| / P(64 δ) ≤ 0.5 %.

Los ajustes del cálculo son los de los estudios del caso 008 (tolerancia 10⁻¹⁰, 25 iteraciones, 20
escalones, 8 particiones, búsqueda lineal), guardados en el modelo.

## La malla, y su estudio

La **malla general** de la spec 003, con el reparto de tamaños de la malla del caso hermano dicho con
las ventanas del mallador: tres ventanas anidadas desde el eje y la superficie, con cota h hasta 1.5 m
del borde de la zapata, 2 h hasta 6 m (4.5 m de profundidad) y 4 h hasta 15 m (9 m de profundidad), y
8 h después; el tramo de la zapata, en piezas de h. Con h igual al h0 del caso hermano es igual de fina
o más que aquella donde está el mecanismo, y con una vez y media sus elementos (solo la geometría,
contada antes de escribir esto: 811, 2940 y 11488 elementos con h = 0.5, 0.25 y 0.125 m).

**Estudio**, escrito antes de la primera medida: la familia h = 0.5, 0.25 y 0.125 m. El error de P_lim
tiene que bajar al refinar; la malla del caso es la primera que cumple la tolerancia y la meseta. Si
ninguna cumple, o el error no baja, o no hay meseta, es un hallazgo y no se afloja la tolerancia.

## Lo que dio el estudio (2026-12-05)

| h (m) | Elementos | P(4 δ) / P_lim | P_lim (error) | Meseta | Llega a 64 δ |
|---|---|---|---|---|---|
| 0.5 | 811 | 1.022322 | +2.279 % | 0.002 % | sí |
| **0.25** | **2940** | 1.011726 | **+1.182 %** | 0.000 % | sí |
| 0.125 | 11488 | 1.004222 | — | — | no: no converge en 6 δ |

**La malla del caso es la de h = 0.25 m**, la primera que cumple el 2 % y la meseta. El error baja al
refinar (2.28, 1.18 y, en 4 δ, 0.42 %). Con la de 0.125 el incremento de 6 δ no converge, como le pasaba
a la malla de 0.125 del caso 009: la robustez del solver sobre la meseta de colapso con mallas finas,
hallazgo conocido que va a la spec 011.

La malla general da menos error que la estructurada del caso 009 con el mismo tamaño (+2.90 % con
h0 = 0.5 m y +1.47 % con 0.25).

## Dónde se corre

**En el banco** (`validacion/banco.py`), por su `modelo.ogrfem2d`: lo abre, lo traduce a la entrada del
motor y lo resuelve, ocho minutos. En la suite queda lo barato (`tests/test_cases_013_015_v0025.py`):
que el modelo es el caso, que el archivo es el que escribe el programa y el que sale de construirlo
otra vez, y que en una malla gruesa Rust da lo de la referencia y el banco dice que no cumple.
