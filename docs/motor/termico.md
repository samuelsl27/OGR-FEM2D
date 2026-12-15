# La conducción de calor

> Spec 029 (D1–D26). Código: `ogr_fem2d/engine/reference/thermal.py` (la formulación, el estacionario,
> el transitorio y los campos de cada elemento). Las deducciones, en
> `spec/features/029-termico-conduccion/plan.md`. Tests: `tests/test_thermal_v0130.py`.

## Qué se resuelve

ρc ∂T/∂t = ∇ᵀ(k∇T) + Q (Zienkiewicz y Taylor 2000, ecs. 7.6 y 17.1; Jaeger, Cook y Zimmerman 2007, ec.
7.138), estacionario o transitorio, en deformación plana y en axisimetría, con T3, T6, Q4 y Q8. El
térmico de la spec 029 **no toca la mecánica**: no hay deformación térmica ni acoplamiento (spec 030).

Unidades SI y fijas (D12), sin conversión en el motor: m, s, °C, W, J. Conductividad W/(m·°C),
capacidad volumétrica J/(m³·°C), coeficiente de convección W/(m²·°C), flujo en un lado W/m², flujo en
un nudo W/m (el anillo entero en axisimetría, W), fuente W/m³.

| Término | Expresión | Fuente |
|---|---|---|
| Conducción | K = ∫∇Nᵀ k ∇N dV | Z&T ecs. 7.16–7.17 |
| Tensor | k₁ a β de x, k₂ = (k₂/k₁)k₁ en la perpendicular | Z&T ec. 7.8 y Fig. 7.1 |
| Convección | ∫h NᵀN dS en K y ∫h T_m N dS en f | Z&T ec. 7.7b (q_n = q̄ + αφ) |
| Flujo que entra | ∫N q_in dS, y el de los nudos | Z&T ec. 7.16 con q̄ = −q_in |
| Fuente | ∫N Q dV | Z&T ec. 7.16 |
| Capacidad | C = ∫ρc NᵀN dV (la masa de la 028 con ρc); concentrada, la diagonal escalada | Z&T ec. 17.10 |
| Flujo de un elemento | q = −k∇N a, en su centro | Z&T ec. 7.18 |

Todas las integrales, exactas en elementos de lados rectos (7 puntos en los triángulos, 3 × 3 en los
cuadriláteros; 10 puntos de Gauss en los lados), y en axisimetría con 2πr: el anillo entero.

## El convenio (D13, regla 10)

**Un flujo impuesto es positivo si entra en el cuerpo**, en un lado o en un nudo; el balance, positivo
lo que entra. Z&T escriben el saliente, q_n = q̄ + αφ; con q̄ = −q_in − hT_m y α = h es lo mismo. **La
conversión está en `thermal.py` y en ningún otro sitio.** El vector q de un elemento va en los ejes
globales.

## El estacionario (`steady`)

K a = f en el instante t (las funciones del tiempo se leen allí). **Un dominio que ninguna temperatura
impuesta ni convección con h > 0 fija no se calcula** (D18): su temperatura no es única.

## El transitorio (`transient`)

El método θ (Z&T ecs. 18.13 y 18.15), con f lineal en el paso:

    (C/Δt + θK) a₊ = (C/Δt − (1 − θ)K) a + θ f₊ + (1 − θ) f

θ = 1 por defecto (Euler implícito, orden 1); θ = ½ es Crank-Nicolson (orden 2), que oscila ante una
temperatura inicial que salta (Z&T págs. 500–504); fuera de [½, 1] se niega. Las temperaturas
impuestas, en a₊. **Los pasos** (D11): n que suman la duración de la fase, cada uno r ≥ 1 veces el
anterior: Δt₁ = T(r − 1)/(rⁿ − 1). Con k constante y Δt repetido, la matriz se factoriza una vez.

**La cota de la capacidad consistente** (deducida en el plan; T12 ec. 1.17): Δt ≥ ρc e²/(6kθ) para
que, en una dimensión con elementos lineales, el paso no cree extremos. Si el primer paso de la fase
queda por debajo en algún elemento (e, su lado más corto; k, su menor conductividad), se avisa; no se
cambia el paso. La concentrada no tiene cota.

## k(T): Picard (D15)

Con una tabla (T, k₁), k₁ se lee en la temperatura de cada punto de integración (lineal entre puntos y
constante fuera) y se itera: el estacionario desde la media de las temperaturas dadas; el transitorio,
con K en a_θ = θa₊ + (1 − θ)a. Para cuando el mayor cambio baja de la tolerancia (10⁻⁴ °C) o se agotan
las iteraciones (50): entonces la fase se para y `converged` es falso, con su historia de cambios.

## El balance (D19)

Sumando todas las filas: la parte de conducción de K suma cero por columnas, así que el calor
almacenado, 1ᵀC(a_fin − a_inicio), es **la suma** de lo que entra por las temperaturas impuestas (sus
reacciones), por la convección (∫h(T_m − T)), por los flujos y por las fuentes, cada uno integrado en
los pasos con su θ. Es una identidad a redondeo en cualquier esquema; en el estacionario lo almacenado
es cero. `ThermalResult.balance` (J por metro, o W en el estacionario) y `reactions` (por nudo).

## La entrada (`ThermalSystem`)

Nudos de la malla; elementos del dominio (de uno o varios tipos); por elemento k₁, k₂/k₁, el ángulo, la
tabla (índice en `tables`, −1 ninguna), ρc y Q; `Fixed`, `NodalFlux`, `SideFlux` y `Convection`, cada
uno con su función del tiempo de la 028 (el valor por la función en t; en la convección, la temperatura
del medio). Los lados, con sus nudos en el orden de `loads.side_nodes`. El motor no sabe de contornos
dibujados, materiales ni menús (regla 11): eso lo traduce `model/thermal.py`.

## La salida (`ThermalResult`)

La temperatura de cada nudo de la malla (NaN fuera del dominio); si es estacionario, θ y la capacidad;
los instantes (el comienzo y el final de cada paso), los pasos, las pasadas de Picard; el balance, las
reacciones y los avisos; con `probes` (nudos y pesos de un punto, `probe_of`), su temperatura en cada
instante. `element_fields`: el gradiente y el flujo de cada elemento en su centro.
