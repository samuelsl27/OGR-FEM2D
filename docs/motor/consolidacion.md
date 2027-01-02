# Consolidación y no drenado

> Spec 019 (D1–D20). Código: `ogr_fem2d/engine/reference/coupling.py`, `solver.solve_stage`
> (la estructura del acoplamiento y el paso de tiempo) y `analysis.py` (los grados de presión de
> cada fase y el exceso entre fases); entrada en `entrada.md`. Tests:
> `tests/test_coupling_engine_v0074.py`.

## Qué se resuelve

La consolidación de Biot con el agua y los granos incompresibles (α = 1) o el agua compresible
(1/M = n/Kw), y su límite sin tiempo, la respuesta no drenada (Zienkiewicz y Taylor 2000, §19.3,
ecs. 19.68–19.90; de Borst 2017, ecs. 30 y 33–36). Convenio de siempre (regla 10): tracción positiva,
la presión positiva en compresión, σ = σ′ − p m.

**La incógnita es el exceso** pₑ sobre la presión de la fase (la de la 010 o la del flujo de la
017): la presión total es pₛ + pₑ. La de la fase satisface por sí sola el flujo estacionario (Darcy
es lineal), así que la ecuación del exceso no lleva el término del peso (D2).

| Término | Expresión | Fuente |
|---|---|---|
| Equilibrio | ∫Bᵀσ′ dV − Q p = f | Z&T ecs. 19.72–19.73 |
| Continuidad | Qᵀ u̇ + S ṗ + H p = 0 | Z&T ec. 19.79 (sin caudal del exceso) |
| Acoplamiento | Q = ∫Bᵀ m Np dV | ec. 19.76 |
| Flujo | H = ∫∇Npᵀ (k/γw) ∇Np dV, k el tensor de conductividad del material | ec. 19.80 |
| Almacenamiento | S = ∫Np (1/M) Npᵀ dV, 1/M = n/Kw (0 con agua incompresible) | ec. 19.80; de Borst ec. 33 |

**El elemento** (D3): el T6 de desplazamiento con la presión lineal continua en sus esquinas
(T6/C3), que pasa la prueba de la parcela del conjunto y la condición de Babuška-Brezzi (Z&T §12.3,
pág. 311); el límite no drenado del acoplado pide lo mismo (§19.3.4). El T3 se niega. Las integrales,
con la regla del elemento (3 puntos; 7 en axisimetría, con 2π r), exactas con lados rectos.

## El paso de tiempo (D4)

Un escalón va de tₙ a tₙ₊₁ = tₙ + Δt desde el estado convergido de su inicio, con los incrementos Δu
y Δp:

- filas de u: f_int(σ′) − Q (pₙ + Δp) = f_ext(tₙ₊₁);
- filas de p: −[Qᵀ Δu + S Δp + Δt H (pₙ + θ Δp)] = 0;
- tangente: [[K_T, −Q], [−Qᵀ, −(S + θ Δt H)]], simétrica si K_T lo es (la continuidad multiplicada
  por −1, de Borst 2017, ec. 36).

θ entre 1/2 y 1 (estabilidad incondicional, Z&T ec. 19.89); **1 por defecto** (Euler implícito, sin
oscilación en el primer paso corto). Con Δt = 0 es el instante no drenado (ec. 19.90): un punto de
silla que SuperLU resuelve pivotando. Con agua incompresible y todos los desplazamientos del contorno
impuestos, la presión queda indeterminada en una constante (Z&T §12.3): la matriz es singular y el
solver lo dice.

## Las fases (D5–D8)

| Qué | Cómo |
|---|---|
| Duración | `Stage.duration`: 0, un instante; más, una consolidación. Los escalones de la fase son sus pasos de tiempo (iguales, factores como fracciones del tiempo o automáticos); una partición parte el paso |
| Exceso inicial | `Stage.initial_excess` (spec 041, D6): una presión uniforme que se suma al exceso con que empieza una fase que dura. Es parte del estado, como las tensiones: con la carga q = p₀ en la misma fase, está en equilibrio desde el principio y da lo mismo que tras el instante no drenado. Lo que no esté en equilibrio entra a lo largo de la fase, como las cargas |
| La presión de la fase cambia | S ∂pₛ/∂t (spec 041, D8): la continuidad es de la presión total (Z&T ec. 19.77), y con agua compresible la que gana o pierde pₛ de una fase a otra almacena agua, ∫Np S (pₛ,ₖ − pₛ,ₖ₋₁) dV, lineal en el tiempo de la fase (`_stored_by_stage`). Con agua incompresible no hay término y los bits son los de antes |
| Cargas | Totales al final de la fase y lineales en el tiempo dentro de ella (spec 001, D2): una rampa es una fase que dura |
| Elementos acoplados | En una fase que dura, los activos de un material poroso (`Material.permeability`) o no drenado; en un instante, los de un material no drenado (`Material.undrained`). Los demás no tienen exceso propio |
| Grados de presión | Uno por esquina de un elemento acoplado (la raíz de las copias de una junta no instalada), después de los de los bulones |
| Contornos | `Stage.drained`: los nudos donde el exceso es nulo. Un nudo que empieza a drenar con exceso lo pierde **en el primer escalón** de la fase (`imposed_at_start`), y se queda en cero. El resto, impermeable |
| El exceso entre fases | Por nudo y por punto. Un elemento acoplado toma el de sus nudos; uno activo que no se acopla conserva el de sus puntos (congelado), y su fuerza ∫Bᵀ m pₑ es carga de la fase; uno que entra (un relleno), sin exceso, y un nudo que entra, con exceso nulo |
| El solver | Sin búsqueda lineal ni camino regularizado en una fase acoplada (D12); la escala del residuo, la carga de la fase o, si solo disipa, ‖Q p₀‖; una fase que dura nunca se salta por tener los datos de la anterior |
| La factorización | SuperLU (pivota). En una fase acoplada se guarda la última: una matriz igual, valor a valor (una fase elástica con pasos iguales), no se factoriza otra vez; la elástica de la fase se monta con la tangente de la variante y se factoriza solo si un escalón sin tiempo la pide (v0.0.77: los mismos bits, el caso 048 de 97 s a 32 s) |
| Juntas | Una junta entre elementos acoplados es impermeable (cada cara su presión); con resistencia, lleva dentro la media del exceso de sus dos caras y su ley actúa sobre la tracción efectiva (spec 042, D26; `juntas.md`). Una elástica sigue en totales (spec 036, D4; el cierre del caso 094) |

## Con juntas XFEM (spec 036, D4)

Un elemento cortado se acopla parte a parte: sus seis nudos y sus tres esquinas son las copias de la
parte, y Q, H y S se integran con los puntos de la parte (`coupling.SystemCoupling.parts`,
`part_matrices`). La presión queda partida por la junta: impermeable, como la conforme (D13). El exceso
de un nudo intermedio y de un punto sale de las esquinas de su parte. El caso 094.

## Lo que da

`StageOutcome.excess_nodes` (por nudo; el de un nudo intermedio, la media de sus dos esquinas),
`excess_points` (por punto), `coupled`, `duration` y `theta`. Con exceso, `pore_pressures` es la
presión **total** (la de la fase más el exceso), y las tensiones totales salen de ella.

**El grado de consolidación** (spec 041, D7), U = 1 − ∫pₑ(t) dV/∫pₑ(t₀) dV, por disipación: `excess_volume` da la
integral al principio y al final de cada fase, y `Results.consolidation` la U. t₀ es el comienzo de la primera
consolidación de la serie; una fase que no es de consolidación la corta. No hay U en un instante ni sin exceso al
empezar. En una dimensión coincide con la de los asientos.

## Las identidades de la suite

| Qué | Dónde |
|---|---|
| Q, H y S de un elemento contra campos lineales | `TestTheElement` |
| La columna edométrica: p = q con agua incompresible, p = q/(1 + n Eoed/Kw) con Kw, en deformación plana y en axisimetría | `TestTheOedometricInstant` |
| Terzaghi: el error baja al refinar malla y paso | `TestTerzaghi` |
| El largo plazo = el drenado; k = 0 = el instante; el exceso congelado; el drenaje al empezar | `TestTheLimits` |
| Rust = la referencia | `TestRustIsTheReference` |
| S ∂pₛ/∂t: sellada la columna, la presión total no cambia (pₑ = −Δ); drenada, la serie de Terzaghi integrada; con agua incompresible, los mismos bits | `test_consolidation_v0210.py` |
| El exceso inicial = el estado tras el instante; la U de una columna = la de Terzaghi | `test_consolidation_v0210.py` |
| Regla 7: θ, 1/M, k, la duración, los nudos drenantes, el no drenado; la tangente exacta (una iteración por escalón elástico) | `TestRuleSeven` |

## Los casos

048 (CON-01, Terzaghi), 049 (CON-02, Mandel), 050 (CON-04, el cilindro grueso de Hill, no drenado y
drenado, y las rampas de la ficha como identidades de los dos límites) y 051 (CON-05, la zapata no
drenada: el colapso de Prandtl con cu = c′ cos φ′): `tests/test_cases_048_051_v0077.py`.
