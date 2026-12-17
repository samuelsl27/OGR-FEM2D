# Spec 020 — Complementos del análisis de taludes por SSR

> **Cerrada el 2026-12-12 por la propietaria**, con D1–D22 en su segunda vuelta (adoptadas por
> encargo suyo, v0.0.82), el borde de 054 a aceptado (hasta 5.5 %, la tolerancia del caso en el
> 5 %) y los «RF, uno a uno».
>
> **Segunda vuelta de D1–D22 el 2026-12-11 (v0.0.82)**, a petición de la propietaria (abajo, en la
> revisión): D3 y D8 confirmadas; D2, D6, D12 y D19 con notas; D18 enmendada. **056** explicado: el
> 1.65 del árbitro es el de la grieta seca; frente al equilibrio límite del mismo modelo (1.584),
> −1.4 %. **054** explicado: los colapsos falsos venían de c = 0 en una superficie libre (spec 016);
> con c = 0.1 kPa en el terraplén, b, c y d dentro y a +5 % (+4.95 a +5.5 %), en el borde, una
> diferencia de método (el equilibrio límite del mismo modelo reproduce a Duncan y Wright). **La
> propietaria aceptó el borde de 054 a el 2026-12-12** (hasta 5.5 %, el campo «aceptado» de la
> variante; la tolerancia del caso no cambia); RS2 no hace falta.
>
> **Hecha el 2026-12-11 (v0.0.78 a v0.0.81)**, pendiente de cerrar por la propietaria. Los casos: 052
> (STR-25, Gibson: el asiento a −0.056 % de la serie de la capa, con E0 = 29.9 kPa), 053 (SLP-101,
> Loukidis et al. 2003: +0.4 % en seco y con ru), 055 (SLP-34/100 y 31/94, Baker 2003: los cuatro
> factores dentro del 5 % y los cocientes curva/Mohr-Coulomb a −1.8 y −3.0 %); **dos hallazgos**:
> 054 (SLP-46, Duncan y Wright 2005: cz = 0 a +5.2 %, y la búsqueda lineal y la malla fina dan
> colapsos falsos) y 056 (SLP-70, comparación: la franja llena de agua a −5.3 % del árbitro). Lo
> encontrado (CHANGELOG_v0.0.78 a v0.0.81): con el E0 de la ficha la capa de Gibson asienta 54.96 mm,
> no 50; el Newton de la curva no aceptaba un residuo en su redondeo (corregido). **Lo que queda
> para su OK**: D1–D22 (las de fondo, D2–D3, D5–D6, D8–D10 y D12), los dos hallazgos y los «RF,
> uno a uno».
>
> **Revisada el 2026-12-11.** Las dudas del borrador pasan a decisiones (D1–D22) tomadas con el
> código de la v0.0.77, el núcleo `ogr-core` v0.2.26 y las fuentes de `Referencias/Bibliografia`
> leídas para ello. La propietaria pidió el 2026-12-11 seguir con la spec hasta completarla; **las
> decisiones van con este documento para su OK**, y las de fondo se señalan como las primeras a
> revisar: la grieta como franja sin tracción con el agua de la grieta como presión intersticial
> (D2, D3), el convenio del sismo (D5, D6), la curva potencial como ley nueva de Mohr, solo en la
> referencia en Python (D8–D10) y las propiedades por punto de integración (D12). El cómo, en
> `plan.md`; las tareas, en `tasks.md`. Versiones (D22): **v0.0.78** (A, el motor), **v0.0.79**
> (B, el modelo, el archivo 15, la traducción, la apertura de Slip2D, las operaciones y el
> informe), **v0.0.80** (C, la ventana) y **v0.0.81** (D, los casos 052 a 056 y el cierre). Lo que
> sigue a la revisión es el borrador de alcance; donde no coincida, mandan las decisiones.

## Revisión del 2026-12-11

### Lo que hay hoy en el código (v0.0.77)

- **El motor** (`engine/`): T3 y T6, deformación plana y axisimetría; las leyes elástica,
  Mohr-Coulomb (con corte a tracción σt, spec 008, D4, y caída frágil), Drucker-Prager y Hoek-Brown
  generalizado, en Python (la referencia) y en Rust. **El material es uno por elemento**
  (`EngineModel.element_material`, y por fase, `Stage.element_material`), pero **la tabla de
  materiales que cruza la interfaz ya es una fila por punto de integración**
  (`interface.Geometry.materials`): lo que varía de un punto a otro llega a Rust sin tocar `rust/`.
- **El peso**: la fuerza de masa es (0, −γ) en `analysis.stage_load` (Python), con el γ del material
  o el de cada punto (`Stage.unit_weights`, spec 010). **No hay** otra fuerza de masa.
- **El SSR** (009): `reduction.reduced` divide c y tan φ (y tan ψ) por F en Mohr-Coulomb y
  Drucker-Prager; **Hoek-Brown no se reduce** (009, D9: sin Benz et al. 2008, y el ajuste de Hammah
  et al. 2005 depende de un rango de tensiones sin regla). Por eso **la conversión de la curva
  potencial a Hoek-Brown generalizado, que la 008 (D9) mandó aquí, no sirve para el SSR**.
- **El agua** (010, 017, 018): una presión por punto y fase, σ = σ′ − p m.
- **La apertura de un `.ogr` de Slip2D** (004, 008, 010): no trae el sismo, la grieta, la curva
  potencial ni las resistencias no drenadas (constantes o variables): lo dice al abrir.
- El archivo va por la **versión 14**.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

- `loads.SeismicLoad`: kh ≥ 0 como **magnitud en el sentido de la rotura**, kv positivo **hacia
  abajo**, sobre el peso del **suelo** de cada rebanada (ni cargas ni agua embalsada). El sentido de
  la rotura es un ajuste del proyecto (`Units.failure_direction`, R2L por defecto). En elementos
  finitos no hay sentido de la rotura: hace falta otro convenio (D5) y una regla de paso (D20).
- `geometry.tension_crack.TensionCrackProperties`: el nivel del agua en la grieta (seca, llena, en
  porcentaje, bajo una cota, a una profundidad, o el nivel freático o una piezométrica), con
  `water_level_at(x, techo, fondo)`. La grieta de Slip2D es un contorno `TENSION_CRACK` (una
  polilínea bajo la superficie); la franja entre ella y el terreno es la zona de grietas. **Se usa
  `water_level_at` del núcleo** (RF-8).
- `materials.builtin_models.PowerCurve`: τ = c + a (σ′n + d)^b + σ′n tan W, un criterio de
  equilibrio límite sin regla de flujo. `UndrainedDepthFromLayerTop`, `UndrainedDepthFromDatum`
  y `UndrainedDistanceToSlope`: cu = c_ref + Δc · z con un corte opcional (máximo, o mínimo si Δc <
  0), `cohesion_at(z)`. **Se usa `cohesion_at` del núcleo** para la ley de la propiedad variable.
- **Nada que pedir a OGR-Core**: lo que falta (la franja, la fuerza de masa, la ley con regla de
  flujo, la evaluación por punto) es del motor o de este programa.

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| El criterio de Mohr: \|τ\| = f(σ) como envolvente de los círculos de rotura; la rotura cuando el círculo de σ1 y σ3 la toca; σ2 no influye; el plano de rotura | Jaeger, Cook y Zimmerman (2007), §4.6, ec. (4.25), fig. 4.11 | págs. 94–96 (PDF 107–109) |
| La cohesión y el rozamiento como la tangente a una envolvente de Mohr curva | Hoek (2023), cap. de Sau Mau Ping | PDF 214 |
| El método pseudoestático: una fuerza αW **hacia fuera del talud** sumada a las del bloque, α la aceleración en g; la fuerza del agua en la grieta, horizontal (V = ½ γw zw², figs. 6 y 7) | Hoek (2023), a partir de Hoek y Bray (1974) | PDF 211–214 |
| El corte a tracción en el SSR y la grieta en la coronación | Zhang, Lin, Zheng y Zhang (2022), §3–5 (leído por un agente en la 009; anomalía anotada allí: su tabla 1 da un factor mayor con el corte) | — |
| La reducción c/F y arctan(tan φ/F) = τ/F | Griffiths y Lane (1999), ecs. (4) y (5), como la 009 | pág. 390 |

**No están** Gibson (1967), Craig (1997), Perry (1993), Baker (2003), Miller (1988), Charles y
Soares (1984), Loukidis et al. (2003), Giam y Donald (1989) ni Duncan y Wright (2005). Como en la
017 a la 019, **lo que se puede deducir se deduce aquí**, en `comprobaciones/`:

| Qué | Deducción | Dónde |
|---|---|---|
| **Gibson** (STR-25) | En deformación plana, incompresible, G = m z: con la transformada de Fourier en x, el modo e^{−kz} cumple el equilibrio y la incompresibilidad para todo k, con P(0) = 2 m W(0): **el asiento de la superficie es p(x)/(2m) bajo la carga y nulo fuera**, para cualquier reparto p(x); σzz = −p̂ (1 + k z) e^{−kz}, la de un semiespacio homogéneo. Para la capa del caso (7 × 4 m, ν = 0.495, E = E0 + α z, laterales con rodillos y fondo fijo), la serie de Fourier con un problema de contorno en z por modo, resuelto con precisión controlada | `gibson.py` |
| **El círculo tangente** a τ = a (σn + d)^b | Con t = τ′(σn): centro s = σn + τ t, radio R = τ √(1 + t²), σ1 = s + R y σ3 = s − R (compresión positiva); s(σn) es creciente si b ≥ 1/2 (ds/dσn = 1 + a² b (2b − 1) (σn + d)^{2b−2}), así que la tangencia es única; d(R − D(s))/ds = −sen φi con tan φi = t | `curva_potencial.py` |

### Las fichas releídas (todas «PENDIENTE», sin seguimiento)

- **Grieta.** SLP-70 (ACADS 1(b), Giam 1.65; la franja de 4 m con agua, z = 2c′/(γ√Ka) según Craig;
  en la referencia, una región con tracción nula; cómo entró el agua, sin documentar). SLP-78 caso 2
  (tracción nula en la zona; solo Slide2: comparación). SLP-29 y SLP-33 (la referencia **quita la
  franja y la sustituye por su peso** como carga: otro modelo). SLP-90, 93, 96, 97, 98, 99 y 103:
  cómo se modela, sin documentar.
- **Sismo.** SLP-101 (Loukidis et al. 2003, ej. 1: H = 25 m, 3:1, c′ 25, φ′ 30, γ 20, geometría
  completa; FS = 1.000 por construcción con kc = 0.432 en seco y 0.132 con ru = 0.5) y SLP-68 (las
  mismas: **cotas del análisis límite**, kc entre 0.423 y 0.454 en seco y entre 0.126 y 0.145 con
  ru = 0.5). SLP-03 y SLP-72 (ACADS 1(d), Giam 1.00: comparación como el caso 020). SLP-102 y
  SLP-96: sentido sin documentar. SLP-64: valores de otro programa. Sentido: «hacia fuera del
  talud» (SLP-68), «hacia la cara» (SLP-64), la flecha hacia el pie (SLP-72).
- **Curva potencial.** SLP-34 y SLP-100 (Baker 2003, ej. 3: a 3.39344, b 0.6, c 0, d 0.1520; 1.48
  con la curva y 1.35 con Mohr-Coulomb c′ 6, φ′ 32, γ 18), SLP-31 y SLP-94 (ej. 1: a 1.107, b 0.86;
  0.97 y 1.50), SLP-32 y SLP-95 (ej. 2: 2.64 y 2.66). **La coronación, en (6.434, 6) en la Parte 1
  y en (6, 6) en la Parte 4**: se resuelve en la fuente de la ficha antes de medir (T0b). SLP-30,
  91 y 92: la forma de la ley y las unidades de A, sin documentar. En todas, c = 0 y W sin usar.
- **Propiedad variable.** STR-25 (Gibson, analítica: s = 50 mm; la referencia da 46.8). SLP-46 (D&W
  2005, fig. 15.9: cu = 300 + cz·z, cz = 0, 5, 10 y 15 psf/ft, FS 0.75, 0.90, 1.03 y 1.13; geometría
  completa, el origen de z presumiblemente la cima de la arcilla). SLP-119 y SLP-45 (D&W, perfil
  leído de una gráfica o explícito; rangos). SLP-23 (caso de campo).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — | **Cuatro funciones, sin pedir nada a OGR-Core**: la franja de grietas, la fuerza de masa sísmica, la ley de la curva potencial y la evaluación por punto de integración son del motor o de este programa; del núcleo se usan `water_level_at` (el agua de la grieta), `cohesion_at` (la ley lineal con su corte) y sus modelos al abrir un `.ogr` | RF-8, regla 11 |
| D2 | La grieta en elementos finitos | **(a), una franja sin resistencia a tracción**: un contorno nuevo, `tension_crack`, una polilínea abierta con x estrictamente monótona que parte las regiones como un contorno de material (la malla se adapta a él); la **zona de grietas** son los elementos activos por encima de ella (por su centroide) dentro de su tramo de x. En la zona, el corte a tracción de Mohr-Coulomb es **σt = 0** (y el residual, 0), punto a punto (D12); en la curva potencial, **d = 0**. Otra ley en la zona se niega (elástica, Drucker-Prager y Hoek-Brown no tienen ese corte). (b), un corte en la malla, y (c), juntas, fuera: las juntas existen (015) y quien quiera una grieta discreta la dibuja como junta | Lo que hace la referencia según SLP-70 y SLP-78; el corte a tracción en el SSR, Zhang et al. (2022); sin un elemento nuevo |
| D3 | El agua de la grieta | **Una presión intersticial hidrostática en la zona**, p = γw (yw(x) − y) donde y < yw(x), con yw el nivel de la grieta en la vertical de x entre su fondo (la polilínea) y su techo (el terreno de la fase), por `TensionCrackProperties.water_level_at` del núcleo con los modos **seca** (el defecto, con el resultado), **llena**, **en porcentaje**, **bajo una cota** y **a una profundidad**; el nivel freático y la piezométrica del núcleo, fuera (D21). Donde la zona tiene ya presión (010, 017), **la mayor de las dos**. **Por qué es la fuerza de la grieta**: en la zona σ′1 ≤ 0 (tracción positiva), así que la tensión total normal a cualquier plano es ≤ −p: el agua empuja con p las caras de las grietas que se abran, la V = ½ γw zw² de Hoek (2023) integrada en la vertical | Sin una carga nueva ni un objeto nuevo en el motor; el agua llega como en la 010 |
| D4 | — | La grieta **en todas las fases** en que la zona está activa, con el mismo agua. Una zona de grietas sin ningún elemento: un aviso con el resultado, no un error | Ningún caso pide más |
| D5 | Convenio del sismo (duda 14 de S06) | **kh y kv por fase, en los ejes del modelo: kh positivo hacia +x (la derecha), kv positivo hacia +y (arriba)**; la fuerza de masa de un punto es γ (kh, kv), sumada a (0, −γ): b = γ (kh, kv − 1). **Totales por fase** como las cargas (spec 001, D2): una fase sin sismo lo quita. Se dibuja con su flecha y se escribe con el resultado. Al abrir un `.ogr` de Slip2D, kh pasa con el signo de su sentido de la rotura (R2L, hacia −x) y kv cambia de signo (D20) | En elementos finitos no hay sentido de la rotura; los ejes son el único convenio sin ambigüedad (el del programa de referencia también) |
| D6 | Sismo sobre el agua y las cargas (RF-4) | **Sobre el peso de los puntos del terreno de la fase**: el γ de su material, o el de la fase (`Stage.unit_weights`, el saturado bajo el nivel freático, que es el peso total con el agua de los poros, como el peso de la rebanada del núcleo). **No** sobre las cargas, el agua embalsada (sus cargas de contorno), el peso propio de los revestimientos, los bulones ni las juntas. La presión intersticial no cambia con el sismo (sin presión hidrodinámica). Un material sin peso (su carga inicial sin peso propio, D11 de la 004) no recibe sismo, como el peso | El núcleo (W del suelo) y Hoek (2023) (αW del bloque) |
| D7 | — | En el SSR (009), el sismo de la fase reducida **se queda entero**: se reduce la resistencia, no la carga. En la fuerza de excavación (012), el sismo de la fase de los datos, como su peso | La definición del factor de la 009 |
| D8 | Curva potencial: conversión | **Una ley nueva, la envolvente de Mohr τ = a (σ′n + d)^b** (compresión positiva), con a > 0, **1/2 < b ≤ 1** y d ≥ 0, como un criterio en σ1 y σ3 (Mohr 1900, por JCZ §4.6): F = R − D(s) con R el radio y s el centro del círculo de σ1 y σ3 y D la distancia del centro a la envolvente por su punto de tangencia (`comprobaciones/curva_potencial.py`); el plano y las aristas σ1 = σ2 y σ2 = σ3 con la regla de Koiter y el vértice (σn = −d, la tracción triaxial d), como el Hoek-Brown de la 008 (Clausen 2007, cap. 6) con F en lugar de su función. **No se convierte a Hoek-Brown** (no se reduciría en el SSR, 009 D9) **ni a un Mohr-Coulomb ajustado** (el rango del ajuste cambia el número, como el de Hammah et al. 2005). Con b = 1 es Mohr-Coulomb con tan φ = a y c = a d (sin corte a tracción): una identidad | La única forma con regla de flujo, reducible exactamente y sin parámetros inventados |
| D9 | La regla de flujo de la curva | **Mohr-Coulomb instantáneo en el potencial**: la dirección del flujo es la de un Mohr-Coulomb con **ψi = r · φi**, φi el ángulo de la tangente en el punto (tan φi = τ′), **r en [0, 1] la razón de dilatancia**, 0 por defecto (sin dilatancia), con el resultado (regla 12); r = 1, asociada. Con r = 0 el vértice no tiene retorno (como Mohr-Coulomb con ψ = 0, de Souza Neto et al. 2008, pág. 300) y se dice | Lo que describe la referencia sin definirlo; la razón es un dato del usuario, no una constante oculta |
| D10 | La curva en el motor | **Solo en la referencia en Python** (`engine/reference/power_curve.py`, KIND 4), el oráculo y la única implementación: **no se toca `rust/`**. La variante de Rust, ante una tabla con filas de la curva, **integra el modelo con la referencia** y lo dice con el resultado. Llevarla a Rust, en una rama corta `dev/…` si la propietaria lo elige | AGENTS.md: un cambio en `rust/` lo elige ella |
| D11 | La curva en el SSR | **τ/F exacto**: a/F, b y d iguales (el vértice no se mueve, como el de Mohr-Coulomb en la 009, D5), r igual. c y W del núcleo, **fuera**: c ≠ 0 o W ≠ 0 dejan la envolvente sin vértice en el eje y ningún caso los usa; al abrir un `.ogr` con ellos, el material llega elástico y se dice | Griffiths y Lane (1999): la resistencia dividida por F |
| D12 | Propiedades variables: dónde se evalúan | **En cada punto de integración**: `Material.point_values` del motor, para los parámetros que varían, **un valor por punto de integración del modelo** (como `Stage.pore_pressures`); la ley del punto g es la del material con esos valores. Llega a las tres variantes por la tabla de materiales por punto (sin tocar `rust/`), y el SSR reduce la ley de cada punto. Los varían: **E** (cualquier ley), **c** (Mohr-Coulomb y Drucker-Prager), y, por la grieta, **σt** (Mohr-Coulomb) y **d** (la curva) | La regla 11 (el motor recibe propiedades, no estratos); STR-25 pide E en cada punto |
| D13 | Propiedades variables: la ley | Por material, una **variación** por parámetro (E o c): el valor del material es el de la referencia, crece **Δ por metro de profundidad** z con un **corte** opcional (un máximo si Δ > 0, un mínimo si Δ < 0), con `cohesion_at` del núcleo. Referencias de z: **una cota** (z = y_ref − y, con signo: por encima de la cota el valor baja) y **la cima del estrato** (z = y_cima(x) − y, la cima de la región del punto en su vertical). La distancia al talud, fuera (D21). **Un valor negativo o nulo de E, o negativo de c, en un punto del modelo es un error** con el punto, no un recorte (el borrador: «error, no un recorte») | Las formas de los casos (STR-25 y SLP-46 desde una cota; SLP-45 y 119 desde la cima) y del núcleo |
| D14 | — | La variación y la consolidación (019) no van juntas si varía E (el acoplamiento lee E por elemento): se niega. Con la grieta o la variación, el camino regularizado (011) toma la viscosidad de la ley de cada punto | Sin un camino que no se ha probado |
| D15 | — : los resultados | Nada nuevo en el `.h5`: las tensiones, la plasticidad y el modo de cada punto ya dicen dónde se abren las grietas (`TENSION`, 008). Con el resultado (regla 12): kh y kv de cada fase; la zona de grietas (sus elementos), el modo de su agua y su γw; la ley de la curva (a, b, d, r, y si se integró con la referencia); las variaciones (parámetro, referencia, Δ, corte) | Reglas 7 y 12 sin un formato nuevo |
| D16 | — : archivo y operaciones | El `.ogrfem2d` pasa a la **versión 15** (lee la 14): `Stage.kh`, `kv`; la ley `power_curve` con `pc_a`, `pc_b`, `pc_d`, `pc_dilation`; `Material.variations`; el contorno `tension_crack` y `Model.tension_cracks` (el agua de cada uno). La huella, las ediciones y las operaciones de siempre con los campos nuevos | Reglas 2, 3 y 12 |
| D17 | — : la ventana | kh y kv en el diálogo de las fases (con «desde esta fase» como atajo); la flecha del sismo en el lienzo; la curva potencial en el diálogo del material, con su tabla de parámetros y su envolvente; las variaciones en el mismo diálogo; el contorno de grieta en el menú de contornos y su agua en un diálogo propio; todo en el informe. Acciones en los menús de siempre | Reglas 2 y 3 |
| D18 | Validación | **052, STR-25** (Gibson: el asiento contra la serie de la capa, con **E0 = 29.9 kPa**: con los 0.0001 de la ficha la capa asienta 54.96 mm, no 50, por un término en ln(1/E0) que ninguna malla resuelve; hallazgo de T0b); **053, SLP-101** (Loukidis et al. 2003, ej. 1: F = 1.000 en seco con kh = 0.432 y con ru = 0.5 y kh = 0.132, hacia fuera del talud; las cotas de SLP-68); **054, SLP-46** (Duncan y Wright 2005, fig. 15.9: cz = 0, 5, 10 y 15); **055, SLP-34 y SLP-100** (Baker 2003, ej. 3: la curva y Mohr-Coulomb, la diferencia entre las dos); **056, SLP-70** (ACADS 1(b), la franja de 4 m llena de agua: **comparación**, como el caso 020, porque el valor del árbitro es de programas). Identidades en la suite: el sismo con una gravedad girada y escalada; la variación con Δ = 0 da los mismos bits; la curva con b = 1 = Mohr-Coulomb; la grieta seca = un material con σt = 0 en la franja; la grieta llena = la presión dada a mano; Rust = referencia con variación y grieta. Regla 8: la curva en un punto de Gauss contra el criterio de Mohr (el círculo devuelto, tangente a la envolvente, y el estado en su plano de rotura). Regla 7: kh, kv, cada modo del agua, Δ, el corte, cada referencia, a, b, d y r mueven el número. Tolerancias escritas antes de medir (T0b) | Una referencia externa por función (STR-25 analítica; Loukidis, D&W y Baker publicadas); la grieta, sin referencia que no sea de programas |
| D19 | Casos límite | Grieta que corta todo el talud: válida (la zona es lo que quede por encima). Grieta que no corta la superficie: la zona puede quedar vacía (D4). Grieta con agua por encima del freático: la mayor (D3). Sismo que solo hace F < 1: el SSR baja de 1 (009). Curva con σn + d ≤ 0: el vértice (D8). b ≤ 1/2 o b > 1: se niega (la tangencia deja de ser única o la superficie de ser convexa). Variación negativa: error (D13) | Lo que dicen D3, D8 y D13 |
| D20 | Apertura de Slip2D (RNF) | **Viene**: el sismo (activado) en la única fase, kh con el signo de `failure_direction` (R2L: −kh; L2R: +kh) y kv con el signo cambiado; los contornos `TENSION_CRACK` como `tension_crack`, con el agua de `tension_crack_properties` en los modos de D3, y las regiones que separan, con el material de donde salen; la curva potencial con c = 0 y W = 0; los no drenados (constante, desde la cima y desde una cota) como Mohr-Coulomb con φ = 0 y su variación de c. **No viene, y se dice**: el sismo que crea exceso, los acelerogramas, el agua de la grieta por nivel freático o piezométrica, la curva con c o W, la distancia al talud y los demás criterios | RNF del borrador |
| D21 | Fuera de alcance | Lo del borrador y además: la grieta discreta (juntas, 015, ya existe) y la que quita la franja y la sustituye por su peso (SLP-29, 33: otro modelo); el agua de la grieta por superficies del núcleo; el sismo sobre cargas, revestimientos, bulones, juntas o el agua embalsada; el exceso sísmico; c y W de la curva; la curva en Rust; las propiedades variables de otros parámetros (φ, la residual, Hoek-Brown) y con la distancia al talud o por puntos (`DiscreteFunction`); SHANSEP y la razón de tensión vertical; SLP-03/72, 64, 96, 102 (comparaciones o datos incompletos); SLP-30, 91, 92 (la ley sin documentar) | Ningún caso de la spec los pide o no tienen referencia |
| D22 | Partes y versiones | **Cuatro partes en `main`** (no se toca `rust/`): **A, v0.0.78**, el motor (el sismo, los valores por punto, la ley de la curva, el SSR, la variante de Rust); **B, v0.0.79**, el modelo, el archivo 15, la traducción (la zona, su agua, las variaciones, el sismo), la apertura de Slip2D, las operaciones y el informe; **C, v0.0.80**, la ventana; **D, v0.0.81**, los casos 052 a 056 y el cierre | Como la 017 a la 019 |

### Segunda vuelta de D1–D22 (2026-12-11, a petición de la propietaria)

La propietaria pidió evaluar cada decisión con la documentación, la bibliografía y una búsqueda en la
red, razonarla y adoptar lo que resultara. Lo nuevo que se usó: el equilibrio límite de OGR Slip2D
0.1.549 en los mismos modelos de 054 y 056 (una referencia independiente del SSR); las ayudas del
programa de referencia sobre el sismo y la grieta; Kontoe, Pelecanos y Potts (2013), «An important
pitfall of pseudo-static finite element analysis» (*Computers and Geotechnics* 48, 41–50, por su
resumen); Fu y Liao (2010) y un artículo de 2021 del *Int. J. Geomech.* (vol. 21, n.º 1) sobre el SSR
con la envolvente potencial por la tangente (por su resumen). La investigación de 054 y 056, con sus
números, en `Referencias/Analisis_spec020/` (fuera del repositorio).

| # | Veredicto | Razón |
|---|---|---|
| D1 | Se mantiene | Nada genérico que pedir al núcleo; lo que se usa de él (`water_level_at`, `cohesion_at`, los modelos) funciona |
| D2 | Se mantiene, con una nota de uso | La franja seca da lo mismo que el equilibrio límite del mismo modelo (056: 1.645 frente a 1.650–1.669). La franja actúa donde se dibuja: en el pie también reduce la resistencia de la zona pasiva (con agua, −2 % frente a la franja solo tras la coronación). Se dibuja donde se esperan las grietas; dicho en la ayuda del diálogo |
| D3 | **Confirmada** | Con la grieta llena, el SSR queda a −1.4 % del Spencer de OGR Slip2D en el mismo modelo (1.584) y a −1.9 % del comercial publicado (1.592); la presión intersticial en la franja reproduce el empuje del agua de la grieta (la tensión total normal ≤ −p donde σ′ ≤ 0) |
| D4 | Se mantiene | Ningún caso pide agua distinta por fase |
| D5 | Se mantiene | Los ejes del modelo son el convenio del programa de referencia (horizontal positivo a la derecha, vertical positivo arriba) y de las otras ayudas leídas; el caso 053 lo valida (+0.4 %) |
| D6 | Se mantiene, ampliada | El peso total, el saturado donde se usa, es el W de Loukidis et al. (2003) con ru y del núcleo. **Añadido**: el resultado pseudoestático por elementos finitos depende de la extensión del dominio, más cuanto mayor es kc (Kontoe et al. 2013): la fuerza de masa actúa también en el terreno lejano y la reaccionan los contornos. El 053 usa el dominio de su fuente; un caso nuevo con sismo mide su dominio (como el 018) |
| D7 | Se mantiene | La definición del factor de la 009 |
| D8 | **Confirmada** | La literatura del SSR con envolventes no lineales usa el Mohr-Coulomb de la tangente en el estado actual (Fu y Liao 2010; el artículo de 2021) y reduce τ/F; aquí la superficie es la envolvente exacta y su gradiente es el de esa tangente, sin la iteración que esos trabajos hacen fuera del retorno. Los cuatro factores de Baker, dentro del 5 % |
| D9 | Se mantiene | La razón r es lo que el programa de referencia describe; r = 0 por defecto, como ψ = 0 en Mohr-Coulomb |
| D10 | Se mantiene | Llevarla a Rust es una rama que elige la propietaria; el caso 055 tarda una hora por búsqueda |
| D11 | Se mantiene | a/F es τ/F exacto |
| D12 | Se mantiene, con una nota | Por punto es lo correcto (052, a −0.056 %). Con E → 0 en la superficie y la regla de los puntos en el centro de los lados, los puntos de la superficie ven E ≈ 0 y la malla no converge (052 con la ficha): dicho en la ayuda de la variación |
| D13 | Se mantiene | La ley del núcleo; el equilibrio límite reproduce D&W con ella (054: 0.755, 0.903, 1.033, 1.134) |
| D14 | Se mantiene | — |
| D15–D17 | Se mantienen | — |
| D18 | **Enmendada en 054 y 056** | **056**: la comparación pasa al equilibrio límite del mismo modelo (OGR Slip2D, Spencer circular, 1.584, el criterio de los casos 020 a 023), con el 5 %: −1.4 %; el 1.65 del árbitro es el de la grieta seca y queda anotado. **054**: el terraplén de c = 0 tiene el fallo conocido del motor con c = 0 en una superficie libre (spec 016: sin rigidez en el vértice del cono), que hace fallar pruebas por debajo del colapso; se le da **c = 0.1 kPa** (2 psf, dicho con el resultado), la práctica habitual con suelos sin cohesión, y vuelve la búsqueda lineal |
| D19 | Ampliada | Caso límite añadido: Mohr-Coulomb con c = 0 en una superficie libre (spec 016; el motor no tiene rigidez en el vértice), y con ψ = 0 el retorno al vértice se niega |
| D20–D22 | Se mantienen | — |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila y la sección de la 020 (fase 2), con estos casos.
- **La 008** (su D9): la conversión de la curva a Hoek-Brown no se hace (D8).
- **OGR-Core**: nada.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-11: lo encontrado, en «Revisión del 2026-12-11».)*

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador:
      grieta: `ogr_core/geometry/tension_crack.py` (nivel del agua en la grieta: seca, llena, en
      porcentaje o bajo una cota), `ogr_core/geometry/boundary_type.py` (`TENSION_CRACK`), y en
      Slip2D `ogr_slip2d/slicer.py` (`tension_crack_boundary`, `apply_tension_crack_truncation`);
      sismo: `ogr_core/loads/loads.py` (`SeismicLoad`: coeficientes horizontal y vertical, solo
      sobre el peso del suelo) y `ogr_slip2d/external_forces.py` (`seismic_soil_weight` y
      siguientes); curva potencial: `ogr_core/materials/builtin_models.py` (`PowerCurve`, criterio
      de equilibrio límite sin regla de flujo); propiedades variables: el mismo archivo
      (`UndrainedDepthFromLayerTop`, `UndrainedDepthFromDatum`, `UndrainedDistanceToSlope`,
      `DiscreteFunction`) y `ogr_core/interpolation.py`; en este programa,
      `ogr_fem2d/engine/initial_stress.py` (`integration_point_coordinates`).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 008: la resistencia a tracción de Mohr-Coulomb (la grieta) y la conversión a Hoek-Brown
  generalizado (la curva potencial).
- Spec 009: el SSR, que reduce también las resistencias variables y las de la curva potencial.
- Spec 010: el agua dentro de la grieta y el nivel freático de los casos que los combinan.
- Spec `004-modelo-y-proyecto`: la zona de grieta como geometría, el sismo por fase, las propiedades
  que dependen de la posición.
- Spec `005-resultados` y `006-interfaz-y-calculo`: lo que se ve y los diálogos.

## Contexto y objetivo

El orden de desbloqueo del índice de casos (pasos 4, 5, 6 y 9) pone, justo después del SSR y del
agua, cuatro funciones de taludes que el plan no asigna: **grieta de tracción** (`GRIETA`, 11
casos), **coeficiente sísmico pseudoestático** (`SISMO-PS`, 7), **criterio de curva potencial**
(`PC`, 9) y **propiedades que varían con la profundidad o la posición** (`PROP-VAR`, 6). Todas
existen ya en OGR Slip2D como equilibrio límite; en elementos finitos cambian de naturaleza: la
grieta no es una superficie de rotura dada sino una zona del continuo, el sismo es una fuerza de
masa, la curva potencial necesita una regla de flujo, y la propiedad variable se evalúa en cada
punto de integración.

Se comprobó en el índice qué otras funciones de taludes quedan sin spec: los demás criterios de
resistencia del catálogo (Barton-Bandis, hiperbólico, función por puntos, razón de tensión vertical,
SHANSEP…) **no los pide ningún caso** (`CRIT-OTROS`, cero casos); los clavos (`CLAVO`, SLP-99) son
soporte de la fase 3; los que piden flujo, la fase 4; el probabilístico (SLP-91), la fase 6. El
área de búsqueda y la curva del SSR (`POST-HIST`) son de la 009, y el peso saturado, de la 010.

## Usuarios / actores

- **Ingeniero de taludes**, que pasa a elementos finitos un modelo que ya calculaba en equilibrio
  límite con grieta, sismo o resistencias no lineales.
- **OGR Slip2D**, a través del núcleo y del formato `.ogr`: un modelo con estas entidades debe pasar
  de un programa al otro.

## Historias de usuario

- H1: Como ingeniero quiero definir una zona de grietas de tracción, seca o con agua, para estudiar
  su efecto en el factor crítico como en equilibrio límite.
- H2: Como ingeniero quiero aplicar un coeficiente sísmico horizontal y vertical en una fase, para el
  análisis pseudoestático de un talud.
- H3: Como ingeniero quiero usar la curva potencial ajustada a mis ensayos, sabiendo cómo la ha
  convertido el programa en un criterio con regla de flujo.
- H4: Como ingeniero quiero una resistencia no drenada o un módulo que crece con la profundidad,
  para modelar una arcilla normalmente consolidada o un suelo de Gibson.

## Requisitos funcionales (EARS)

**Grieta de tracción**

- RF-1: CUANDO el usuario define una zona de grietas, EL SISTEMA la modela como se decida (duda
  abierta) y la muestra con el resultado; la opción vista en las fichas (SLP-78) es anular la
  resistencia a tracción en la zona.
- RF-2: CUANDO la grieta lleva agua, EL SISTEMA aplica su presión hidrostática según el nivel dado
  (los modos del núcleo), con la superficie de agua de la 010.

**Sismo pseudoestático**

- RF-3: EL SISTEMA aplica, en la fase indicada, una fuerza de masa proporcional al peso con un
  coeficiente horizontal y otro vertical, con su convenio de signos documentado y dibujado.
- RF-4: EL SISTEMA dice sobre qué actúa la fuerza sísmica (suelo, agua, cargas exteriores), con la
  regla que se decida y su fuente.

**Curva potencial**

- RF-5: EL SISTEMA admite la curva potencial en un análisis elastoplástico y en el SSR, con la
  conversión que se decida (a Hoek-Brown generalizado por la 008, o como Mohr-Coulomb instantáneo,
  T07c §4), y guarda la curva original y los parámetros que resultan.

**Propiedades variables**

- RF-6: EL SISTEMA admite parámetros de resistencia y de rigidez que varían linealmente con la
  profundidad (desde la cima del estrato o desde una cota) o con la distancia al talud, evaluados en
  cada punto de integración, y el SSR reduce el valor de cada punto.

**Reglas transversales**

- RF-7: Cada opción tiene su test que mueve el número (regla 7) y su valor por defecto a la vista
  con el resultado (regla 12); las leyes que resulten se prueban en un punto de Gauss (regla 8).
- RF-8: Lo que el núcleo ya sabe hacer (geometría de la grieta, coeficientes sísmicos, parámetros de
  la curva, perfiles con la profundidad) se usa desde el núcleo; lo que falte se pide a OGR-Core.

*Con las decisiones*: RF-1 como D2 (la franja con σt = 0); RF-2 como D3 (presión intersticial en la zona, modos del núcleo salvo las superficies); RF-3 como D5 (ejes del modelo, por fase); RF-4 como D6 (el peso del terreno, no las cargas ni el agua embalsada); RF-5 como D8–D11 (ley de Mohr nueva, no Hoek-Brown); RF-6 como D12–D13 (por punto; E y c; cota y cima del estrato); RF-8 como D1.

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-STR-25`, carga en faja sobre suelo de Gibson | Gibson (1967), **analítica** | Asiento bajo la carga con el módulo lineal con la profundidad |
| `VER-SLP-03` (y su par `VER-SLP-72`), ACADS 1(d) con sismo | Giam y Donald (1989) | Factor crítico frente a FS de equilibrio límite publicado |
| `VER-SLP-70`, ACADS 1(b) con grietas llenas de agua | Giam y Donald (1989); profundidad según Craig (1997) | Ídem |
| `VER-SLP-30`, curva potencial | Perry (1993) | Factor crítico frente a la superficie publicada |
| `VER-SLP-94` y `VER-SLP-31`, curva potencial y Mohr-Coulomb | Baker (2003): FS y tensión normal máxima | Factor crítico de cada criterio |
| `VER-SLP-45`, `46` y `119`, resistencia no drenada variable | Duncan y Wright (2005), rangos de referencia | Factor crítico y mecanismo somero o profundo |
| Identidades | — | Sismo horizontal en un modelo sin peso de agua frente a la gravedad girada y escalada; propiedad variable con pendiente nula frente a la constante; curva potencial en su caso lineal frente a Mohr-Coulomb, si la fuente lo permite |

Se proponen como los que la cierran **STR-25** (analítica), **SLP-03**, **SLP-70**, **SLP-30** y
**SLP-45**. Salvo STR-25, las referencias son factores de equilibrio límite publicados: se compara
con tolerancia justificada, y el factor de OGR Slip2D en el mismo modelo es una comparación
independiente. En SLP-78 la zona de grietas del caso 2 es una variante del programa de referencia:
**comparación**. Cálculo propio sobre la tabla maestra: con la fase 1 y las specs 007 a 010, esta
spec añade unos 28 casos (sin los geosintéticos de la 010).

## Fuentes por conseguir

- Craig (1997), para la profundidad de la grieta (la cita la ficha de SLP-70).
- Una fuente de la grieta de tracción en un análisis continuo por elementos finitos: por localizar.
- Una fuente del método pseudoestático: el análisis no la trae; por localizar.
- Perry (1993), Baker (2003) y Miller (1988), para la curva potencial; Balmer (1952), para la
  conversión (008).
- Gibson (1967), para STR-25; Duncan y Wright (2005), para SLP-45, 46 y 119.

## Requisitos no funcionales

- Un `.ogr` de Slip2D con grieta, sismo, curva potencial o perfiles variables se importa sin perder
  datos (`tech-stack.md`: formato compartido), y lo que no tiene sentido en elementos finitos se
  dice al importar.

## Casos límite

- Zona de grieta que corta todo el talud, o que no corta la superficie.
- Grieta con agua por encima del nivel freático.
- Coeficiente sísmico que, solo, ya hace inestable el talud (factor menor que 1).
- Curva potencial con tensión normal nula o de tracción (el exponente no está definido).
- Propiedad variable que se hace negativa en el dominio (gradiente negativo): error, no un recorte.

## Fuera de alcance

- Sismo dinámico, acelerogramas y Newmark (fase 7; Slip2D tiene Newmark para equilibrio límite).
- Los criterios de equilibrio límite que ningún caso pide (Barton-Bandis, hiperbólico, SHANSEP…).
- Clavos de suelo (fase 3) y análisis probabilístico (fase 6).
- Juntas reales para la grieta (fase 3), salvo que se decida modelarla así.

## Criterios de finalización

- [x] La spec añadida al plan de desarrollo (ya estaba en su tabla; la sección, el 2026-12-11)
- [x] Todos los RF con su test en verde («Los RF, uno a uno»)
- [x] Los casos que la cierran dentro de la tolerancia fijada antes de medir, con su malla: 052, 053, 055 y 056 (frente al equilibrio límite del mismo modelo, D18); 054 b, c y d, y 054 a aceptado por la propietaria hasta 5.5 % (2026-12-12)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog registrando qué se encontró (v0.0.78 a v0.0.82); fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-11)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho como D2: el contorno `tension_crack`; la zona por encima, σt = 0 de Mohr-Coulomb (y d = 0 de la curva) por punto; otra ley, negada | `model/cracks.py`; `test_ssr_complements_model_v0079`; caso 056 |
| RF-2 | Hecho como D3: el agua de la grieta como presión intersticial hidrostática con `water_level_at` del núcleo (seca, llena, porcentaje, bajo una cota, a una profundidad), la mayor con la de un nivel freático | `cracks.stage_pressures` |
| RF-3 | Hecho como D5: kh y kv por fase, x a la derecha e y arriba, γ (kh, kv − 1); dibujado con su flecha y dicho con el resultado | `engine/analysis.stage_load`; `Stage.kh`, `kv`; caso 053 |
| RF-4 | Hecho como D6: sobre el peso de los puntos del terreno (el saturado donde se usa), no sobre cargas, agua embalsada ni soportes | `loads.weight_force` |
| RF-5 | Hecho como D8–D11: una ley de Mohr nueva (no Hoek-Brown, que el SSR no reduce), ψ = r φ, a/F en el SSR; la curva original queda en el material | `engine/reference/power_curve.py`; caso 055 |
| RF-6 | Hecho como D12, D13: E y c por punto de integración, desde una cota o desde la cima del estrato, con el corte del núcleo; el SSR reduce cada punto | `model/variations.py`, `Material.point_values`; casos 052 y 054 |
| RF-7 | Hecho: la regla 7 de kh, kv, cada modo del agua, el gradiente, el corte, cada referencia, a, b, d y r; los valores con el resultado; la curva en un punto de Gauss contra el criterio de Mohr | `test_ssr_complements_engine_v0078`, `test_ssr_complements_model_v0079` |
| RF-8 | Hecho como D1: `water_level_at`, `cohesion_at` y los modelos del núcleo al abrir un `.ogr`; nada pedido a OGR-Core | — |

## Dudas abiertas

*(Convertidas en D1–D22 el 2026-12-11; se dejan como estaban.)*

- [NECESITA ACLARACIÓN] **Cómo es la grieta en elementos finitos**: (a) zona de material sin
  resistencia a tracción (lo visto en SLP-78); (b) un corte en la malla con la presión del agua en
  sus caras; (c) elementos junta (fase 3). Las fichas dicen que su tratamiento en el programa de
  referencia no está documentado.
- [NECESITA ACLARACIÓN] **Convenio del sismo**: el núcleo da el coeficiente horizontal como magnitud
  en el sentido de la rotura y el vertical positivo hacia abajo; el programa de referencia usa x a la
  derecha e y hacia arriba (P10 usó un coeficiente negativo). En elementos finitos no hay un sentido
  de rotura dado. Liga con la **duda 14 de S06**: un convenio, documentado, en un único sitio.
- [NECESITA ACLARACIÓN] **Sismo sobre el agua**: el núcleo no lo aplica a las cargas ni al agua
  embalsada; ¿y a la masa del agua intersticial (peso saturado)?
- [NECESITA ACLARACIÓN] **Curva potencial**: conversión a GHB (T07a §8, rango por fijar), Mohr-Coulomb
  instantáneo (T07c §4, con la iteración por la dependencia de la tensión sin documentar), o una ley
  propia. SLP-31 muestra que el programa de referencia usa un material de Hoek-Brown generalizado.
- [NECESITA ACLARACIÓN] **Propiedades variables**: ¿desde qué referencia se mide la profundidad
  (cima del estrato, cota, superficie del terreno)? ¿También para la rigidez? STR-25 es elástico y
  podría adelantarse a la fase 1: ¿se queda aquí?
- [NECESITA ACLARACIÓN] **Geosintéticos** (duda 13 de S06): varios casos de grieta los llevan
  (SLP-90); si salen de la 010, ¿vienen aquí o a la fase 3?
