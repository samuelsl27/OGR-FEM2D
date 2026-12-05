# 013 — Zapata en faja sobre un material sin rozamiento, con malla general y por el modelo (Prandtl)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-05` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Prandtl (1921), *ZAMM* 1(1), 15–20, y Hill (1950), *The Mathematical Theory of Plasticity*, a través de de Souza Neto, Perić y Owen (2008), *Computational Methods for Plasticity*, Wiley, §7.5.4, ec. (7.178), págs. 252–255, y §8.4.3, págs. 346–349 (la del caso 008) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb con φ = ψ = 0 (Tresca); asiento impuesto por fases en totales |
| Modelo | `modelo.ogrfem2d` (spec 004) |

El caso 008 (su variante a, la zapata rígida y lisa) con la **malla general** de la spec 003 y **por el
modelo** (spec 008, T21; spec 004, D4): el asiento y las condiciones se dan sobre la geometría, no sobre
nudos. El caso 008 no cambia (regla 9: cambiar la malla de un caso es cambiar el caso).

> **Estado (2026-12-05): la malla, fijada por su estudio (h = 0.5 m, 811 elementos); el caso, dentro de su
> tolerancia: P_lim a +1.884 %.** La tolerancia y el estudio se escribieron antes de medir (commit
> `b5656a6`) y no han cambiado.

## Geometría, material y condiciones

Las del caso 008: el medio modelo 0 ≤ x ≤ W, −D ≤ y ≤ 0, con **W = D = 30 m** (el dominio que fijó el
estudio del caso 008: con 60 m, P_lim cambia un 0.25 %), y el contorno externo con un vértice en (b, 0),
b = 3 m, el borde de la zapata. E = 250 MPa, ν = 0.2, c = 0.1 MPa, φ = ψ = 0; sin peso ni tensión inicial
(el modelo guarda en kPa: E = 250 000, c = 100).

- Tramo x = 0: restricción en x (simetría).
- Tramo x = W: restricción en x.
- Superficie (de (W, 0) a (0, 0)): libre.
- Fondo: el defecto del contorno externo, fijo en x e y.

## La zapata

Rígida y lisa: un **desplazamiento impuesto en y** sobre el tramo (b, 0) → (0, 0), libre en x. Una fase
por asiento, en totales: en la fase k el asiento es f_k δ, con δ = 0.0191 m y los catorce factores del
caso 008 (de 0.25 a 32). δ es una escala, no una comparación: el asiento elástico de la zapata rígida
bajo P = (2 + π) c que da el caso 008 con su malla (0.019141 m), con tres cifras.

La presión media de cada fase es menos la suma de las reacciones verticales de los nudos del tramo de
la zapata, dividida por b.

## Valor esperado y de dónde sale

El del caso 008: **P_lim = (2 + π) c = 0.51416 MPa**. Se compara la presión media de la última fase
(32 δ), con **tolerancia del 2 %**, la del caso 008; y la meseta: |P(32 δ) − P(24 δ)| / P(32 δ) ≤ 0.5 %.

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

| h (m) | Elementos | P(4 δ) / P_lim | P_lim (error) | Meseta | Llega a 32 δ |
|---|---|---|---|---|---|
| **0.5** | **811** | 1.018075 | **+1.884 %** | 0.002 % | sí |
| 0.25 | 2940 | 1.010542 | — (1.010941 en 16 δ) | — | no: no converge en 24 δ |
| 0.125 | 11488 | 1.004453 | — | — | no: no converge en 6 δ |

**La malla del caso es la de h = 0.5 m**: la primera que cumple el 2 % y la meseta, y la única de la
familia que llega a la última fase. Donde las más finas convergen, el error baja (1.81, 1.05 y 0.45 %
en 4 δ). Con la de 0.25 la curva está ya en su meseta (1.0109 P_lim de 6 a 16 δ) y el incremento de 24 δ
no converge; con la de 0.125 pasa en 6 δ, como le pasaba a la malla de 0.125 del caso 008: es la
robustez del solver sobre la meseta de colapso con mallas finas, hallazgo conocido que va a la spec
011. **Cumple con poco margen** (1.884 % frente al 2 %).

La malla general da menos error que la estructurada del caso 008 con el mismo tamaño (+2.71 % con
h0 = 0.5 m y +1.39 % con 0.25).

## Dónde se corre

**En el banco** (`validacion/banco.py`), por su `modelo.ogrfem2d`: lo abre, lo traduce a la entrada del
motor y lo resuelve, un minuto. En la suite queda lo barato (`tests/test_cases_013_015_v0025.py`):
que el modelo es el caso, que el archivo es el que escribe el programa y el que sale de construirlo
otra vez, y que en una malla gruesa Rust da lo de la referencia y el banco dice que no cumple.
