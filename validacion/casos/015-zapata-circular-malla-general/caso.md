# 015 — Zapata circular con cohesión y rozamiento, con malla general y por el modelo (Cox, Eason y Hopkins)

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso es el ejemplo de §8.4.4 de de Souza Neto et al. 2008) |
| Fuente científica | Cox, A. D., Eason, G. y Hopkins, H. G. (1961), *Phil. Trans. R. Soc. Lond. A* 254, 1–45, a través de de Souza Neto, Perić y Owen (2008), §8.4.4, ecs. (8.152)–(8.153), págs. 350–351 (la del caso 010) |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimetría; Mohr-Coulomb asociado con φ = ψ = 20°; asiento impuesto por fases en totales |
| Modelo | `modelo.ogrfem2d` (spec 004) |

El caso 010 con la **malla general** de la spec 003 y **por el modelo** (spec 008, T21; spec 004, D4).
El caso 010 no cambia (regla 9).

> **Estado (2026-12-05): la malla, fijada por su estudio (h = 0.125 m, 11488 elementos); el caso, dentro
> de su tolerancia: P_lim a +1.287 %.** La tolerancia y el estudio se escribieron antes de medir (commit
> `b5656a6`) y no han cambiado.

## Geometría, material y condiciones

Las del caso 010: el semiplano meridiano 0 ≤ r ≤ W, −D ≤ z ≤ 0 (x el radio, y el eje), con
**W = D = 30 m** (el dominio del caso 010: con 60 m, P cambia un 0.71 %), y el contorno externo con un
vértice en (a, 0), a = 3 m, el borde de la zapata. E = 10⁴ MPa, ν = 0.48, c = 0.49 MPa, φ = ψ = 20°
(flujo asociado); sin peso ni tensión inicial (el modelo guarda en kPa: E = 10⁷, c = 490).

- Tramo r = 0: el eje, libre en el modelo (el motor sujeta u_r en el eje, spec 002, D1 bis).
- Tramo r = W: restricción en x.
- Superficie (de (W, 0) a (0, 0)): libre.
- Fondo: el defecto del contorno externo, fijo en x e y.

## La zapata

Circular, rígida y lisa: un **desplazamiento impuesto en y** sobre el tramo (a, 0) → (0, 0), libre en
x. Una fase por asiento, en totales: en la fase k el asiento es f_k δ, con δ = 0.00307 m y los dieciséis
factores del caso 010 (de 0.25 a 64). δ es una escala, no una comparación: el asiento elástico de la
zapata rígida bajo P = 20.1 c que da el caso 010 con su malla (0.0030688 m), con tres cifras.

La presión media de cada fase es menos la suma de las reacciones verticales de los nudos del tramo de
la zapata (en axisimetría, las fuerzas del anillo entero), dividida por π a².

## Valor esperado y de dónde sale

El del caso 010: **P_lim = 20.1 c = 9.849 MPa** (Cox, Eason y Hopkins 1961, en de Souza Neto et al.,
ec. 8.153). Se compara la presión media de la última fase (64 δ), con **tolerancia del 3 %**, la del caso
010; y la meseta: |P(64 δ) − P(48 δ)| / P(64 δ) ≤ 0.5 %.

Los ajustes del cálculo son los de los estudios del caso 008 (tolerancia 10⁻¹⁰, 25 iteraciones, 20
escalones, 8 particiones, búsqueda lineal), guardados en el modelo.

## La malla, y su estudio

La **malla general** de la spec 003, con el reparto de tamaños de la malla del caso hermano dicho con
las ventanas del mallador: tres ventanas anidadas desde el eje y la superficie, con cota h hasta 1.5 m
del borde de la zapata, 2 h hasta 6 m (4.5 m de profundidad) y 4 h hasta 15 m (9 m de profundidad), y
8 h después; el tramo de la zapata, en piezas de h. Con h igual al h0 del caso hermano es igual de fina
o más que aquella donde está el mecanismo, y con una vez y media sus elementos (solo la geometría,
contada antes de escribir esto: 811, 2940 y 11488 elementos con h = 0.5, 0.25 y 0.125 m; la malla del
caso 010 es la de h0 = 0.125 m).

**Estudio**, escrito antes de la primera medida: la familia h = 0.5, 0.25 y 0.125 m. El error de P_lim
tiene que bajar al refinar; la malla del caso es la primera que cumple la tolerancia y la meseta. Si
ninguna cumple, o el error no baja, o no hay meseta, es un hallazgo y no se afloja la tolerancia.

## Lo que dio el estudio (2026-12-05)

| h (m) | Elementos | P_lim (error) | Meseta | Llega a 64 δ |
|---|---|---|---|---|
| 0.5 | 811 | +7.377 % | 0.065 % | sí |
| 0.25 | 2940 | +3.247 % | 0.032 % | sí |
| **0.125** | **11488** | **+1.287 %** | 0.012 % | sí |

**La malla del caso es la de h = 0.125 m**, la primera que cumple el 3 % y la meseta; la de 0.25 se
queda fuera por un cuarto de punto. El error baja al refinar, y las tres mallas llegan a la última
fase. Es el mismo tamaño que pidió el caso 010 (h0 = 0.125 m, +2.07 %).

La malla general da menos error que la estructurada del caso 010 con el mismo tamaño (+4.7 % con
h0 = 0.25 m y +2.07 % con 0.125).

## Dónde se corre

**En el banco** (`validacion/banco.py`), por su `modelo.ogrfem2d`: lo abre, lo traduce a la entrada del
motor y lo resuelve, cincuenta minutos. En la suite queda lo barato (`tests/test_cases_013_015_v0025.py`): que el
modelo es el caso, que el archivo es el que escribe el programa y el que sale de construirlo otra vez,
y que en una malla gruesa Rust da lo de la referencia y el banco dice que no cumple.
