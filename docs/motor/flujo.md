# El flujo estacionario y sus presiones en el análisis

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
