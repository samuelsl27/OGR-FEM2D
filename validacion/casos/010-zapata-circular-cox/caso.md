# 010 — Zapata circular sobre un material con cohesión y rozamiento (Cox et al., φ = 20°)

| Campo | Valor |
|---|---|
| Ficha de trabajo | — (no hay ficha: el caso es el ejemplo de §8.4.4 de de Souza Neto et al. 2008) |
| Fuente científica | Cox, A. D., Eason, G. y Hopkins, H. G. (1961), «Axially symmetric plastic deformations in soils», *Phil. Trans. R. Soc. Lond. A* 254(1036), 1–45 (no está en la bibliografía), a través de de Souza Neto, Perić y Owen (2008), §8.4.4, ecs. (8.152)–(8.153), págs. 350–351, que dan la carga límite para φ = 20° («tabulated in Chen, 1975») |
| Tipo de referencia | analítica (solución de líneas de deslizamiento, obtenida por diferencias finitas, «to any desired accuracy») |
| Tipo de análisis | axisimetría; Mohr-Coulomb asociado con φ = ψ = 20°; asiento impuesto por fases en totales |

## Geometría

El análogo axisimétrico de la zapata del caso 009 (de Souza Neto et al.: «the mesh, loading and
boundary conditions are the same as in the previous example»): zapata circular rígida y lisa de radio
a = 3 m en la superficie de un medio sin peso; el semiplano meridiano 0 ≤ r ≤ W, −D ≤ z ≤ 0, con el
eje en r = 0. El dominio lo fija un estudio, empezando por el del caso 009.

## Materiales y parámetros

Los del caso 009: E = 10⁴ MPa, ν = 0.48, c = 0.49 MPa, φ = ψ = 20° (asociado: el de la solución de
Cox et al., que suponen flujo asociado). Sin peso ni tensión inicial.

## Carga

v impuesto en los nudos de la superficie con 0 ≤ r ≤ a, u libre (lisa), una fase por asiento en
totales. **La presión media** es la suma de las reacciones verticales de esos nudos dividida por π a²:
en axisimetría las fuerzas del motor son las del anillo entero (spec 002, D2).

## Condiciones de contorno

r = 0: u = 0, que el motor impone en el eje (spec 002, D1 bis); r = W: u = 0; z = −D: u = v = 0.

## Valor esperado y de dónde sale

**P_lim = 20.1 c = 9.849 MPa** (de Souza Neto et al. 2008, ec. 8.153, que la toman de Cox et al. 1961
y de las tablas de Chen 1975 para φ = 20°). Lo que da su malla (20.5, ec. 8.152, «the relative error
is less than 2 %») no es valor esperado.

## Tolerancia y estudios

En `esperado.json`, escritos antes de la primera medida (spec 008, T7). Lo que dieron los estudios
(T8, 2026-12-04; `spec/completed/008-leyes-plasticas/comprobaciones/estudios_2026-12-04/`), con los
criterios como estaban:

- **Dominio**: W = D = 30 m, el del caso 009. Con 60 m, P_lim cambia un 0.71 %, menos del 0.75 % del
  criterio (y sube: con 60 m la malla del caso quedaría algo más arriba, dentro del 3 %).
- **Malla**: h0 = 0.125 m, g = 1.5^(1/8), 7696 T6: **P_lim a +2.074 %** de 20.1 c, meseta 0.017 %. Con
  h0 = 0.5 m, +10.157 %; con 0.25 m, +4.717 %. La de 0.125 es la primera que cumple el 3 %.

## Dónde se corre

**En el banco** (`validacion/banco.py`, `validacion/README.md`), no en la suite: con su malla la curva
son unos 45 minutos. En la suite queda lo barato del caso (`tests/test_cases_009_010_v0018.py`,
`tests/test_bench_v0020.py`): lo que dice su `esperado.json` y que Rust da lo de la referencia en la
malla gruesa.
