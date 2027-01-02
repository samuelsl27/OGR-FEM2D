# Las fases dinámicas

> Spec 028 (D1–D28). Código: `ogr_fem2d/engine/reference/dynamics.py` (la formulación),
> `ogr_fem2d/engine/dynamic.py` (la entrada, sus reglas, el sistema de una fase y lo que se guarda),
> `solver.solve_stage` (el paso de tiempo) y `analysis.py` (las fases y las frecuencias). Las
> deducciones, en `spec/completed/028-dinamico/plan.md`. Tests: `tests/test_dynamics_v0124.py` y
> `tests/test_dynamic_boundaries_v0125.py`.

## Qué se resuelve

M ü + C u̇ + f_int(u) = f(t) (Zienkiewicz y Taylor 2000, ec. 17.13), en deformación plana y en
axisimetría, con las leyes, las vigas, los bulones y las juntas de cualquier fase. Unidades del motor:
m, kN, kPa, s; la masa, en t.

| Término | Expresión | Fuente |
|---|---|---|
| Masa | M = ∫NᵀρN dV, ρ = γ/g | Z&T ec. 17.15 |
| Masa concentrada | la diagonal de M, escalada a la masa del elemento | Z&T ec. 17.20 y Fig. 17.1 (II) |
| Amortiguamiento | C = αM + βK + contornos + amortiguadores | Z&T ec. 17.16; K, la elástica del principio de la fase, del terreno y los revestimientos (D8) |
| Contorno absorbente | ∫Nᵀ Z N dS, Z = ρ[c_T I + (c_L − c_T) n nᵀ] | JCZ ecs. 11.22, 11.25, 11.55 y 11.57 |

**La masa** usa el peso de la fase (el de cada punto bajo un nivel freático) o, si el peso propio no
actúa, `Material.inertia`. Se integra exacta: 7 puntos en los triángulos, 3 × 3 en los
cuadriláteros. Los revestimientos llevan la suya, y la de su giro, repartidas en sus nudos; los
bulones y las juntas no tienen masa.

## El paso (D3, D4, D7)

Newmark implícito (Z&T ecs. 18.62–18.69): los `steps` de la fase son sus pasos de tiempo, iguales.
γ = ½ y β = ¼ por defecto; se niega lo que no sea incondicionalmente estable, 2β ≥ γ ≥ ½ (ec. 18.52).
La inercia y el amortiguamiento se suman a las fuerzas internas, y M/(βΔt²) + γC/(βΔt) a la tangente:
el Newton, el criterio, la búsqueda lineal y la caída frágil son los de siempre. **Un paso que no
converge se parte en dos** (`max_cuts`).

- **La escala del residuo**: la mayor, hasta ese paso, de la carga, las fuerzas internas, la inercia y
  el amortiguamiento.
- **La factorización** se repite solo si cambian los valores de la matriz: en elástico, una vez.
- **El error local** del paso, (β − 1/6) Δt² Δü, el mayor sobre el mayor desplazamiento, va con el
  resultado. No cambia el paso.

## El principio y el final (D11, D18)

Lo que la fase cambia **actúa de golpe** en t = 0⁺ (peso, cargas, excavación). **Un apoyo que se
suelta deja su reacción** como fuerza constante; si la fase es la primera, en los contornos
absorbentes y de campo libre, la que el estado inicial necesita. La aceleración inicial sale del
equilibrio. Una fase dinámica seguida de otra le deja velocidades, columnas y reacciones; una
estática después de una dinámica se niega. No hace falta ningún apoyo: la masa sujeta la pieza.

## Lo que se mueve (D9, D10)

`TimeFunction`: una tabla lineal a trozos o A sen(2πf(t − t₀) + φ) con su número de ciclos. Pasado
su final, la fuerza y el desplazamiento se quedan en su último valor; la velocidad y la aceleración
valen cero. Un movimiento impuesto es una **aceleración** (por Newmark), una **velocidad** (por
trapecios) o un **desplazamiento** (su velocidad y su aceleración, por diferencias: con la
recurrencia de Newmark un escalón oscilaría sin fin).

## Los contornos (D12–D16)

| Qué | Cómo | Límite |
|---|---|---|
| `AbsorbingSide` | El amortiguador de su elemento, o el de un `medium` (c_L, c_T, γ) | Exacto con incidencia normal; una onda esférica deja parte de lo estático |
| `WaveInput` | La tracción Z·v de una onda que sube, dada por su **afloramiento**, o 2Z·v por la onda **incidente** | Solo por un lado absorbente |
| `FreeField` | Un lateral vertical con su columna: los nudos del lado, en 1D, elásticos, con la base del modelo; al modelo le da su tensión y su velocidad | Con triángulos, la aproximación de su malla; con cuadriláteros, exacto. Elástica aunque el terreno sea plástico, y lo dice (`elastic_columns`) |
| `Stage.tied` | Pares de nudos que se mueven igual desde donde estaban | — |
| `NodeElement` | Muelle, amortiguador y masa en un nudo | El muelle parte sin fuerza |

## Con juntas y con juntas XFEM (spec 036)

Las juntas conformes entran como cualquier grupo del Newton, sin masa (D4, D6). Las XFEM, con la masa de
las partes de cada elemento cortado (`part_mass`, Wells 2001, ec. 5.23; `xfem.md`), la densidad media
por los pesos de sus puntos y el registrador en la parte del punto. El caso 093 lleva una junta de cada
clase. **Un contorno que absorbe, una entrada o una fuerza sobre el lado de un elemento cortado** se reparten
por tramos (`analysis.cut_side`), cada uno con los nudos de su parte (spec 042, D25): con la junta sin
instalar, lo mismo que sin ella. El campo libre sigue negado ahí: su columna es terreno sin juntas.

## Lo que no va en una fase dinámica (D19)

Consolidación o material no drenado, contorno infinito, el camino regularizado de la 011. Cada uno se
niega con su motivo (regla `dynamic`), menos el camino regularizado, que no se usa.

## Lo que da

`StageOutcome.dynamic` (`DynamicOutcome`): el tiempo, la velocidad y la aceleración de los nudos, los
mayores |u|, |v| y |a| de cada componente en la fase, las historias (`records`, 14 canales por punto
y paso: `CHANNELS`; si algún punto está sobre un revestimiento, 3 más, su N, V y M, entre los extremos de su viga y la media
de las dos en un nudo: spec 042, D21), el error, los pasos menor y mayor y las notas (masa, columnas, reacciones
soltadas). Las reacciones de la fase llevan la inercia y el amortiguamiento.

`analysis.natural_frequencies(m, i, n)`: las n primeras frecuencias, con su forma y la parte de la masa
que mueve cada una en x y en y (Z&T ecs. 17.22–17.27). Con la rigidez elástica del principio y los
apoyos de la fase; un contorno absorbente cuenta como libre.

## Las identidades de la suite

| Qué | Dónde |
|---|---|
| La masa total; las matrices de Z&T (17.18) y la Fig. 17.1 | `TestTheMass` |
| El oscilador, con orden 2; la energía constante; los tres movimientos (DYN-09); el paso partido | `TestTheStep` |
| La carga lenta = la estática, también con Mohr-Coulomb; la reacción del apoyo soltado; dos fases = una; la excavación; la razón de Rayleigh medida | `TestTheStage` |
| La carga lenta = la estática con tres clases de bulones, dos en su límite (spec 042, D20); N, V y M de un revestimiento, paso a paso | `test_dynamic_supports_v0215` |
| Las frecuencias de la columna y de la viga; la viga con carga súbita (DYN-03) | `TestTheFrequencies` |
| La onda que sale; (Z₁ − Z₂)/(Z₁ + Z₂) | `TestTheWaveThatLeaves` |
| El estrato sobre la roca con una onda armónica | `TestTheWaveThatComesIn` |
| El campo libre = los laterales atados, con dos terrenos, con amortiguamiento y con las bases | `TestTheFreeField` |

## Los casos

070 (DYN-01), 071 (DYN-02), 072 (DYN-08), 073 (DYN-10) y 074 (DYN-14).
