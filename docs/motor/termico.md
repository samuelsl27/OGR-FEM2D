# La conducción de calor

> Spec 029 (D1–D26). Código: `ogr_fem2d/engine/reference/thermal.py` (la formulación, el estacionario,
> el transitorio y los campos de cada elemento). Las deducciones, en
> `spec/completed/029-termico-conduccion/plan.md`. Tests: `tests/test_thermal_v0130.py`.

## Qué se resuelve

ρc ∂T/∂t = ∇ᵀ(k∇T) + Q (Zienkiewicz y Taylor 2000, ecs. 7.6 y 17.1; Jaeger, Cook y Zimmerman 2007, ec.
7.138), estacionario o transitorio, en deformación plana y en axisimetría, con T3, T6, Q4 y Q8. El
calor no depende de la mecánica (Jaeger, Cook y Zimmerman 2007, §7.8); la mecánica sí del calor desde la
spec 030: la deformación térmica, al final de este documento.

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

## La deformación térmica en el análisis tensional (spec 030)

> Spec 030 (D1–D22). Código: `ogr_fem2d/engine/reference/thermal_strain.py` (D de cada ley, el
> desplazamiento y las leyes negadas), `solve_stage` en `solver.py`, `beam.update` y los totales de las
> fases en `analysis.py`. Las deducciones, en `spec/completed/030-termico-acoplado/plan.md`. Tests:
> `tests/test_thermal_strain_v0134.py`.

**Qué recibe el motor** (regla 11, D8): por fase, `Stage.thermal_strains`, **la deformación térmica libre
de cada punto de integración en totales** (ε, con ε₀ = ε·m, m = (1, 1, 1, 0) en el orden de la tensión;
tracción positiva: un calentamiento es positivo), y `Stage.beam_thermal_strains`, la de cada punto de
cada viga. El motor no sabe de temperaturas. En la fase k toma ε(k) − ε(k − 1) en los puntos activos en
las dos fases, y ε(k) en los que entran (el modelo se la da nula: nacen sin deformación térmica).

**La ley** (Zienkiewicz y Taylor 2000, ec. 2.5, 4.26, 4.28 y 5.8; Jaeger, Cook y Zimmerman 2007, ecs.
7.125–7.132): σ = D(ε − ε₀) + σ₀, con la componente **fuera del plano** en deformación plana (con
ε_zz = 0 total aparece σ_zz; una columna libre se alarga (1 + ν)αΔT) y la circunferencial en
axisimetría.

**Cómo entra** (D3): en el incremento de λₙ a λₙ₊₁ de la fase, la tensión de partida de cada punto se da
a la variante como σₙ − Δλ·S, con S = D·ε₀ de la fase entera (4 componentes): el predictor elástico queda
σₙ + D(Δε − Δλ ε₀). Ninguna variante cambia (Rust incluido). La fuerza ∫BᵀS dV es parte de la carga de la
fase en la escala del residuo; si cae entera en grados de libertad impedidos (un bloque coaccionado), es
la escala. Las vigas restan (1 + ν_i)·Δλ·ε₀ᵥ de la deformación axial de cada componente (la tira en
deformación plana, como el E/(1 − ν²) de la 013) y su iteración 0 se actualiza para ver esa carga.

**Las leyes** (D4): exacto para toda ley que solo dependa de la tensión de prueba y de su estado, y se
comprueba ley a ley (el mismo predictor): las elásticas isótropa y anisótropa, Mohr-Coulomb,
Drucker-Prager, Hoek-Brown, la curva potencial, el endurecimiento y ablandamiento (con su estado ya
iniciado: si no, inicia su parámetro con la tensión de partida, 024 D8) y la roca diaclasada. **Negadas**:
Duncan-Chang, Cam-Clay y Hardening Soil (rigidez que depende de la tensión). También una fase dinámica o
acoplada con el agua con deformación térmica (D11).

**Una fase sin ningún grado de libertad libre** (un bloque con todos sus nudos coaccionados que se
calienta): la referencia no la resolvía (`factorise_tangent` reducía una matriz vacía), y Rust sí.
Reportado en la spec 030 y corregido en la v0.0.138 con el OK de la propietaria: las dos la resuelven.

## El agua que se hiela: el cambio de fase (spec 033)

> Spec 033 (D1–D24). Código: `ogr_fem2d/engine/reference/freezing.py` (las curvas, la capacidad, la
> entalpía y las conductividades, en un punto) y, en `thermal.py`, `_Enthalpy`, `_ncz`,
> `_enthalpy_transient` y `water_fields`. Las deducciones, en
> `spec/completed/033-termico-cambio-de-fase/plan.md`; las comprobaciones, en su `comprobaciones/`.
> Tests: `tests/test_freezing_v0156.py`. Fuentes: `Bibliografia/13_Termico_y_cambio_de_fase/`.

**El agua de un material** (`Water`): la porosidad n, el contenido de agua θ (agua y hielo, como agua) y
la densidad seca ρ_d; **la curva** de la fracción no helada f(T) (lineal, exponencial o tabla: McKenzie
et al. 2007, ecs. 6–10); el calor latente activado o no; la capacidad **constante** (la ρc de la 029) o
**por componentes**, C_T = ρ_d c_s + ρ_w θ[c_w f + c_i(1 − f)] (TM 5-852-6, ecs. 2-1 y 2-2); y la
conductividad de la 029 o una **ley**: Johansen o Côté y Konrad, k = k_dry + K_e(k_sat − k_dry), con
k_sat la media geométrica (helado, con el agua no congelada: Boulanger-Martel et al. 2018, ec. 4),
evaluada en cada punto de integración. **Helado es f < 1.** Las constantes del agua y del hielo
(`Constants`), con su fuente.

**La entalpía** (Tubini et al. 2021, ec. 8): h = C_T(T − T_ref) + ρ_w L θ f, T_ref = 0 °C. **Por nudo**,
Hᵢ(T) = Σ_e m_ie h_e(T), con m_ie la capacidad concentrada de la 028 con densidad 1: diagonal, positiva
y exacta con temperatura uniforme.

**El paso** (Tubini ec. 12): H(T¹) − H(T⁰) + Δt[K(T¹)T¹ − f¹] = 0, Euler implícito; **conserva la energía
sea cual sea Δt** (la condición de Roe, su ec. 9), que es lo que hace el frente independiente del paso.
Por eso un transitorio con agua pide θ = 1 y la capacidad concentrada (D14). Sin agua, el código de la
029 sin cambios (los mismos bits).

**El solver: NCZ** (Tubini §3.2): T* de cada nudo, el máximo de su capacidad aparente entre los
candidatos de sus curvas; la descomposición de Jordan h = h₁ − h₂; la iteración exterior linealiza h₂ y
resuelve **h₁(T) + (A − Q)T = b + h₂(T') − QT'** (sus ecs. 22 y 24–26 escriben A + Q: errata, su punto
fijo no es la solución); la interior, Newton sobre h₁; el arranque, min(Tⁿ, T*). El criterio, |rᵢ|/(Pᵢ −
Qᵢ + Aᵢᵢ) < tolerancia (°C). **Picard sobre k** alrededor (Tubini ap. C): si no se asienta (una ley cuya
k salta al helarse, en un suelo no saturado, puede ciclar), el paso se queda con la k de su última pasada
y se dice: cada pasada conserva la energía. **Si el NCZ no converge, la fase se para y se dice** (su
prueba de convergencia es para volúmenes finitos).

**El balance**: almacenado = Σᵢ[Hᵢ(T_fin) − Hᵢ(T_ini)], igual a lo que entra a la tolerancia; su
**parte latente**, aparte (`balance["latent"]`). **El estacionario** no tiene almacenamiento: Picard con
las leyes. **Los campos** (`water_fields`): f, θ_u y θ_i de cada elemento en su centro.

**La ampliación** (spec 033, D25–D29; Côté y Konrad 2005, el original): en la ley de Côté y Konrad, **el
suelo helado lleva el 9 % del agua que se hiela**: la porosidad helada n_f y la saturación helada S_rf
(ecs. 19 y 22) en k_sat(f) y en K_e; Johansen sigue con n y S_r. **La k de las partículas, dada o desde
el cuarzo** (ec. 27: 7.7^q 2.0^(1−q), o 3.0 con q ≤ 0.2). **La curva de Anderson y Tice** (ecs. 23–24),
de la superficie específica, con la líquidus en 0 °C: f = min(1, θ_u/θ), y T* en el codo donde el agua
empieza a helarse.

**La curva desde la retención** (spec 041, D10; Dall'Amico et al. 2011, ecs. 17, 19, 21 y 23). El agua de un suelo con
succión h₀ (m) empieza a helarse en T* = T_m − g T_m h₀/L, y por debajo su succión crece, h = h₀ + L(T* − T)/(g T*),
con las temperaturas en kelvin. El agua no helada es la de la retención de van Genuchten a esa succión, y f =
θ(h)/θ. h₀ sale de invertir la retención en el θ del material; saturado, h₀ = 0 y T* = 0 °C. g = γw/ρ_w
(`Retention`, la única conversión a kelvin). El máximo de la capacidad aparente está donde la retención tiene su mayor
pendiente, o en T* si ya la ha pasado.

**El θ del flujo** (spec 041, D10): `ThermalSystem.content` da el contenido de agua de cada elemento en lugar del de su
material. Lo llena `model/thermal._contents` con la media en volumen de θ(ψ) en los triángulos del flujo del elemento,
que conserva el agua. En la entalpía, cada nudo lleva el θ medio que le dan los pesos m_ie: sigue habiendo una clase
por material, y Σ mᵢ θᵢ es el agua de la malla. **El contenido es el de la fase, igual en toda ella**: si cambia de una
fase a la siguiente, ese cambio no es un flujo de calor, y se dice con el resultado. Un θ igual en todos los
elementos da los mismos bits que dado al material. Tests: `tests/test_thermal_inputs_v0211.py`.

## El calor que lleva el agua: la advección (spec 034)

**La ecuación** (McKenzie, Voss y Siegel 2007, ec. 14 sin dispersión; Kurylyk et al. 2014, ec. 16):
C ∂T/∂t + ρ_w c_w q·∇T = ∇·(k∇T) + Q, con **q la velocidad de Darcy** (m/s; el flujo advectivo es
proporcional a ella, no a la del poro) y ρ_w c_w las constantes de la 033. **Galerkin** (Zienkiewicz y
Taylor 2000, ecs. 3.36–3.38a): K_adv,ij = ∫ N_i ρ_w c_w q·∇N_j dV, que se suma a la conducción y **no es
simétrica**. Z&T escriben +u·∇φ en A(φ) = 0: su u es −ρ_w c_w q; **este es el único sitio que
convierte**. La matriz se integra con la regla de la masa, con q en cada punto.

**La entrada**: `ThermalSystem.velocity`, una (g, 2) por elemento en los puntos de
`integration_points` (los de su regla exacta); None, sin advección (**los mismos bits**: ni la matriz,
ni la partida del balance, ni el aviso). La velocidad es constante en la fase: la matriz se monta una vez.

**Los tres solvers** llevan K + K_adv: el estacionario (Picard con tabla o ley), el método θ y el NCZ
con hielo (A = Δt (K + K_adv), no simétrica: la prueba del NCZ no la cubre; si no converge, la fase
para y se dice).

**El balance**: una partida más, **`balance["advection"]` = −Δt 1ᵀK_adv T** (con θ, en T^θ): el calor que
trae el agua (con ∇·q = 0, el que entra con ella por el contorno, ∮ρ_w c_w T q·n con el signo de
entrada). La identidad de las filas sigue.

**El Péclet de celda** (`peclet`; spec 034, D9): P = ρ_w c_w |q| h/(2k), q la media de los puntos del
elemento, h la extensión de sus esquinas a lo largo de q, k la menor (k₁ mín(1, k₂/k₁); de su tabla; de
su ley en su intervalo de congelación). **Deducido**: en una dimensión con elementos lineales, la fila de
un nudo es (−1 − P)T_{i−1} + 2T_i + (−1 + P)T_{i+1} = 0, de raíz r = (1 + P)/(1 − P), negativa con
P > 1: los nudos oscilan. Si algún elemento pasa de 1 se avisa con el mayor y su centro; el mayor va en
`ThermalResult.peclet` (P, su centro, cuántos pasan). **Sin estabilización** (Z&T remiten a su vol. 3,
que no está).

## Los contornos especiales (spec 035)

> Spec 035 (D1–D30). Código: `ogr_fem2d/engine/reference/thermal.py` (`Contact`, `Fixed.n_*`,
> `Convection.h_function` y `device`, `Thermosyphon`, `SurfaceSide`) y
> `ogr_fem2d/engine/reference/climate.py` (el balance en un punto y el FAO-56). Las deducciones, en
> `spec/completed/035-termico-contornos-especiales/plan.md`; las comprobaciones, en su `comprobaciones/`.
> Tests: `tests/test_boundaries_v0166.py`.

**La junta que aísla** (D3–D5): un `Contact` entre las dos caras de un elemento de junta, q = h_j (T⁻ −
T⁺) (la convección de Zienkiewicz y Taylor 2000, ec. 7.7b, con la otra cara como medio): **K_j = h_j
[[M, −M], [−M, M]]**, M = ∫NᵀN dS, dentro de la conducción. Sus columnas suman cero: el balance no cambia.
Con h_j = 0, las caras quedan apartadas; sin contactos, nada cambia.

**El factor n** (D9; TM 5-852-6, §2-4): en una temperatura impuesta, el valor por su función es la del
aire, T_a, y el nudo toma n_t T_a si T_a > 0 °C, n_f T_a si no. El índice de cada estación es n veces el
del aire. Con los dos a 1, el mismo número.

**h variable** (D12): h(t) = h × su función. **El método θ con K(t)**: (C/Δt + θK₁)a₁ = (C/Δt − (1 −
θ)K₀)a₀ + θf₁ + (1 − θ)f₀, K₀ y K₁ con la convección del principio y del final del paso; el balance, con
las dos. Sin nada que cambie, el código de antes (los mismos bits).

**El termosifón** (D13): los lados de un aparato (`device`) son convecciones que **solo trabajan** en un
paso si, al principio del paso, el aire está a T_máx o más frío y el terreno (la media de sus lados con
∫N dS) está más caliente que el aire en ΔT o más; si no, h = 0 en todo el paso. `ThermalResult.devices`:
los pasos en que trabajó y el calor por sus lados. En un estacionario se niega.

**El balance energético superficial** (D15–D22; Saito y Šimůnek 2009, ecs. 1, 8, 15, 30, 39–41, 49;
Saito et al. 2006 para L_w): el calor que entra en el terreno,

    G = (1 − α)S + ε_s ε_a σT_a,K⁴ − ε_s σT_s,K⁴ − C_a(T_s − T_a)/r_a − ρ_w L_w(T_s) E

con r_a = r_aa ψ, r_aa la neutra de la ec. 30 (k = 0.41) y ψ de Koivusalo por el número de Richardson
(1/(1 − 10Ri) con Ri < 0, 1 + 10Ri con Ri > 0), o 1 («neutral»); sin viento, sin calor sensible. **El
kelvin, solo aquí** (`climate.KELVIN`). **S** medida o calculada (FAO-56, ecs. 21–25, 34–35: R_a de la
latitud y del día J = J₀ + t/86 400, R_s = (a_s + b_s n/N)R_a, la media del día en W/m²). **Picard**
(D20): cada lado es, en cada pasada, una convección h = ε_s σT̄_K³ + C_a/r_a(T̄) con su flujo q₀
(`climate.linear`, exacta en T̄), T̄ la media del lado en la pasada anterior; en el estacionario, en el
método θ (el final del paso iterado) y en la entalpía (dentro de su Picard). **El balance**: la partida
«surface»; la identidad de las filas sigue.
