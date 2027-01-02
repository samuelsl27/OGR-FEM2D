# El flujo estacionario y transitorio y sus presiones en el análisis

Cómo calcula este programa la presión intersticial de un material que la toma del flujo (spec 017,
D1 y D3 a D9). El código está en `ogr_fem2d/model/flow.py` (el flujo de cada fase),
`model/water.py` (la presión y el peso de cada punto) y `model/translate.py`
(`to_engine_with_flow`). **El solver es el del núcleo** (`ogr_core.fem.seepage`); aquí no se copia
nada de él. El motor tensional no cambia: recibe una presión por punto de integración, como desde la
010 (`docs/motor/agua.md`).

## La ecuación y el solver

Darcy y continuidad, en régimen estacionario:

    div(K ∇h) = 0,   h = y + p/γw,   v = −K ∇h

K es el tensor de permeabilidad del material: K1 = Ks en la dirección que forma el ángulo θ con x
(antihorario) y K2 = (K2/K1) Ks en la perpendicular, por kr(ψ) del modelo k(ψ), con ψ la succión:

    Kxx = K1 cos²θ + K2 sin²θ,   Kyy = K1 sin²θ + K2 cos²θ,   Kxy = (K1 − K2) sin θ cos θ

El núcleo lo resuelve por Galerkin con triángulos lineales (Ke = A (∇N)ᵀ K ∇N, exacta con el
gradiente constante), las alturas impuestas por eliminación, la cara de rezume por conmutación nodal
(Neuman 1973; Bathe y Khoshgoftaar 1979) y k(ψ) por Picard con relajación y un rescate (Anderson y
continuación) si no converge. La superficie libre es la isolínea p = 0 (no se mueve la malla).
**Siempre se usa el solver no saturado**: con k(ψ) constante y sin cara de rezume da el lineal en
una pasada.

## La malla del flujo (D1)

El flujo de una fase se resuelve sobre **los elementos activos de la malla de la fase**, sin otra
malla ni interpolación entre mallas:

- un triángulo de tres nudos, tal cual;
- uno de seis nudos (el nudo 3 entre el 0 y el 1, el 4 entre el 1 y el 2, el 5 entre el 2 y el 0),
  en cuatro: (0, 3, 5), (3, 1, 4), (5, 4, 2) y (3, 4, 5), antihorarios si lo es el padre y de un
  cuarto de su área cada uno con los lados rectos. Es exactamente una malla de triángulos lineales de
  lado h/2, y la altura se calcula en todos los nudos del de seis;
- **las copias de un nudo que parte una junta son un solo nudo del flujo**: la junta no corta el agua
  (las juntas permeables o impermeables quedan fuera, spec 017, D17). Los nudos propios de un
  revestimiento y los elementos infinitos no tienen triángulo y no entran;
- `target_size` = la media de los lados de los triángulos (el núcleo lo usa en la banda de presión de
  la cara de rezume, 0.002 de él).

## Las condiciones (D3, D5)

Una condición va por tramo (los nudos de sus segmentos, esquinas e intermedios, y los lados del flujo
a lo largo de ellos) o por vértice (su nudo), con un valor por fase. En cada nudo:

- el vértice manda sobre el tramo;
- una altura (total; de presión, h = y + hp; nula, h = y) manda sobre la condición desconocida y sobre
  un caudal; dos alturas distintas en un nudo son un error que nombra las dos condiciones;
- la infiltración q (m/s, positiva hacia dentro) va por lado del flujo: q L/2 a cada nudo (exacto para
  q constante en un lado recto); el caudal Q (m³/s por metro), al nudo;
- la **casilla de cara de rezume** (desmarcada por defecto, D3) mete los nudos de un caudal o de una
  infiltración en la conmutación del núcleo: si su presión saldría positiva, el nudo se sujeta a
  P = 0 y su caudal deja de imponerse. Su altura no puede pasar de su cota;
- un contorno sin condición es **impermeable** (la condición natural de Galerkin, v·n = 0).

Una condición que cae donde no hay elementos activos en la fase se ignora en ella, y se dice.

## La presión en cada punto (D1, D6)

    p = γw (h − y)

lineal en el triángulo del flujo que contiene el punto: el sub-triángulo de su elemento con la mayor
de las menores coordenadas baricéntricas. Con la regla de tres puntos del triángulo de seis nudos los
puntos están en los nudos intermedios, así que p es la de esos nudos. Un material de método `fem`
toma **u = máx(p, 0)**: sin succión (la tensión efectiva no saturada es de la 018); los puntos cortados
se cuentan. Su peso saturado, si lo pide, donde p > 0.

## La acción del agua sobre el esqueleto (D6)

La de la 010, sin cambios: el peso total y la fuerza de la presión f_int(p m) (Zienkiewicz y Taylor
2000, ecs. 4.44–4.46). **La fuerza de filtración ya está dentro**: es la parte del gradiente de p que
no es hidrostática. Se comprueba con **la columna con flujo vertical**: con la altura en la cara
superior igual a su cota (p = 0 allí) y el gradiente i = (h_sup − h_inf)/Hc, el equilibrio vertical da
σv = γ z y

    σ′v = (γ − γw) z + i γw z

a la profundidad z (i > 0 con flujo hacia abajo). Con seis nudos el motor lo da exacto a redondeo
(`tests/test_flow_coupling_v0063.py`), hacia abajo, hacia arriba y sin flujo.

## Las fases (D7)

El flujo se resuelve en cada fase en que algún elemento activo es de un material `fem`, sobre su malla
activa, con sus condiciones y los materiales de la fase (spec 012, D3). Una fase con los mismos datos
que la anterior (los elementos, los materiales y las condiciones en los nudos) toma su resultado sin
resolverlo otra vez. Cada fase es un estado estacionario independiente. En el SSR las presiones quedan
fijas: forman parte de la fase (010, D13).

## Axisimetría (D2)

Desde OGR Core 0.2.24 el solver resuelve en axisimetría (`SeepageSolver(axisymmetric=True)`): r = x,
la conductividad de un T3 por r del centroide (exacta con el gradiente constante), la infiltración
repartida con r (q L (2rₐ + r_b)/6 y q L (rₐ + 2r_b)/6), todo **por radián**. Este programa habla del
**anillo entero**, como sus cargas puntuales (spec 002, D2), y convierte en un solo sitio: un caudal
en un vértice va al núcleo dividido por 2π (`model/flow.py`, `ring`); las reacciones, los caudales
aplicados y el caudal por una sección salen multiplicados por 2π (`results/flow.py`; la sección
integra (v·n) 2π r ds, exacta con r lineal en cada tramo). Una infiltración es una velocidad: va tal
cual. Con un núcleo anterior, el flujo en axisimetría se niega con su motivo. Caso 039 (GW-15).

## Lo que se niega

- Ninguna altura en la fase: el problema es singular (RF-3; `seepage.no_dirichlet` del núcleo).
- Un elemento activo cuyo material no da propiedad hidráulica (D8): sin defecto a escondidas.
- Dos alturas distintas en un nudo.
- **La axisimetría**, con un núcleo anterior a la 0.2.24 (D2).
- El campo gravitatorio con la superficie real con un material de flujo que pesa saturado: la columna
  no se parte en la superficie libre del flujo.

## El flujo transitorio (spec 018, D2, D4, D5, D13)

**La ecuación** es la de Richards en forma mixta, la del núcleo (`TransientSeepageSolver`):
∂W(P)/∂t = div(K kr(ψ) ∇h), h = y + P, con el agua almacenada W = θ(−P) donde P < 0 (la retención,
abajo) y W = θs + Ss P donde P ≥ 0. Euler implícito, la masa concentrada y el Picard modificado de
Celia, Bouloutas y Zarba (1990), que lleva la diferencia de θ explícita y conserva la masa; la cara
de rezume conmuta en cada paso, como en el estacionario.

**El almacenamiento** (D4): Ss = γw mv, con mv (1/kPa) del material y γw del modelo, en un único
sitio (`model/flow.core_properties`). **El mv se da o sale de la elasticidad** (spec 041, D5; `mv_source`):
mv = (1 + ν)(1 − 2ν)/(E(1 − ν)) + n/Kw, es decir, 1/Eoed más la compresibilidad del agua si el material da Kw
(`storage_mv`). En una dimensión, con la tensión total constante, el flujo es entonces la consolidación de Terzaghi
(el caso 099). Se niega en una ley sin E y ν constantes y con E variable con la profundidad (`no_elastic_mv`). Por qué: la ec. 11 de T11 escribe el transitorio con
m2w ρw g ∂h/∂t, y la consolidación de Terzaghi, ∂u/∂t = cv ∂²u/∂z² con cv = k/(mv γw), es la difusión
de la altura con D = k/Ss en un suelo saturado (a cota fija ∂h/∂t = ∂u/∂t/γw): Ss = γw mv.

**Las fases** (D2): cada fase tiene su tiempo (`Stage.time`, segundos desde el comienzo, el final de
la fase; las unidades del modelo son fijas y k va en m/s). La fase k evoluciona de t(k−1) a t(k)
(t(−1) = 0) con sus condiciones, constantes en la fase, y los materiales de la fase, desde la altura
al final de la anterior: una etapa del núcleo de duración t(k) − t(k−1) con esa altura como campo
inicial. Los tiempos crecen estrictamente; solo la primera fase puede tener tiempo 0, y entonces es el
estacionario inicial. Los elementos activos del flujo son los mismos en todas las fases. Pasos: los
automáticos del núcleo (`time_steps` = 0, de 4 a 200 por fase) o un número fijo; pasadas de Picard por
paso, `step_iterations` (30, el del núcleo); la tolerancia y la relajación, las del estacionario.

**El campo inicial** (D5): el estacionario de las condiciones de la primera fase (por defecto, el
del núcleo), una altura de presión uniforme P0 (h = y + P0 en todos los nudos) o **la altura de un nivel freático** del
modelo (spec 041, D18; `initial_surface`): h = y_nf(x) en cada nudo, hidrostática debajo del nivel y con su succión
encima. Un nivel que no cubre la x de algún nudo se niega.

**Lo que se dice de cada fase** (D13): su tiempo, la duración, los pasos y el `dt`, si convergió, el
agua almacenada al final y su cambio en la fase (`stored_water` del núcleo con la masa concentrada) y
el caudal de los contornos al final (en un transitorio su suma no se anula: es lo que se almacena en
ese instante). **Identidades** (en la suite): una fase larga llega al estacionario; mv = 0 da el
estacionario en cada fase; con un solo paso, el cambio del agua es la duración por el caudal neto del
final (Euler implícito con la masa concentrada), exacto en un acuífero saturado.

## La retención (spec 018, D3)

Van Genuchten (1980), la del núcleo (`HydraulicProperties.water_content`):

θ(ψ) = θr + (θs − θr) [1 + (αψ)ⁿ]^(−m),   m = 1 − 1/n (Mualem; `vg_m` si se da),

con ψ la altura de succión (m). **Sin valor por defecto**: el usuario da θs, θr, α y n; con la función
k(ψ) de van Genuchten, α, n y m son los suyos (uno solo); con otra, `wc_alpha` y `wc_n` propios (que el
núcleo lee como `wc_alpha` y `vg_n`). El α por defecto del núcleo (0.036 1/m) está ajustado a dos
transitorios publicados y no se usa (reglas 1 y 12). Sr = θ/θs y Se = (θ − θr)/(θs − θr).

**Sin retención** (spec 041, D17) un material puede entrar en un transitorio mientras siga saturado: el agua de sus
poros es constante, solo cuenta Ss, y se dice con el resultado. Si al empezar, o al final de una fase, un nudo suyo
tiene succión (más que la tolerancia del flujo), el cálculo se niega y pide la retención. Dentro de la fase no se
mira. Un χ la pide siempre, y una retención dada a medias se niega (θs sola vale: es el agua de los poros saturados).

## La succión en el análisis (spec 018, D8, D9)

La tensión efectiva única de Bishop (1959), con el aire a presión atmosférica y compresión positiva:
σ′ = σ − χ u. En el convenio del motor (tracción positiva, σ = σ′ − p m, la 010) **el motor recibe χ p
donde p < 0 y p donde p ≥ 0** (`model/suction.engine_pressure`, el único sitio de la conversión,
regla 10). Solo en los materiales del método `fem`: la succión la da el flujo; en los demás métodos
u ≥ 0 (010, D10). Los χ, en la succión s = −p (kPa):

| Método | χ | Fuente |
|---|---|---|
| `none` (por defecto) | 0: la succión se corta, u = máx(p, 0) | spec 017, D6 |
| `bishop` | Sr | Bishop (1959) |
| `bolzon` | Se | Bolzon, Schrefler y Zienkiewicz (1996) |
| `gudehus` | Sr (2 − Sr) | Gudehus (1995) |
| `khalili` | (s/se)^(−0.55) si s > se; 1 si no | Khalili, Geiser y Blight (2004) |

Todos en [0, 1] y 1 sin succión. La resistencia aumenta por sí sola: las leyes trabajan en tensiones
efectivas. La φb de Fredlund y la de Vanapalli cambiarían la ley del motor y quedan fuera; Aitchison y
Kohgo, también (sus expresiones no se pueden leer sin la fuente). **Identidad**: una columna con el
nivel freático y sin flujo da σ′v = γ(1 − y) − χ p con cada χ.
