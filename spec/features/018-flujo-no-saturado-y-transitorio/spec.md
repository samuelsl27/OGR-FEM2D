# Spec 018 — No saturado y transitorio

> **Cerrada el 2026-12-09 por la propietaria**, que aprobó D1–D20 (D3, D4, D9 y D17 elegidas por
> ella), deja la gráfica de RF-1 y el balance integrado (D13) como están, y pide a OGR-Core la
> corrección del almacenamiento de los nudos entre materiales (`pedido_ogr_core_018.md`).
>
> **Hecha el 2026-12-09 (v0.0.69 a v0.0.72)**, pendiente de cerrar por la propietaria. Los casos
> 042 (GW-14, 0.0009 %), 043 (GW-17, 0.28 %), 044 (GW-18, 0.40 %), 045 (GW-23, 0.30 %) y 046 (CON-09,
> 0.098 %) en la suite, todos con tolerancia del 1 %; el 047 (SLP-67), una comparación medida fuera
> de la suite (`comprobaciones/ssr_047.txt`): 2.48 seca, 1.73 estacionaria, 1.80/2.01 a las 90 h y
> 2.23/2.61 a las 1500 h, frente a 2.43-2.50, 1.70-1.78, 1.92-2.08/2.03 y 2.38-2.42/2.80 de Huang y
> Jia (2009), con la hidráulica elegida aquí. Lo encontrado (CHANGELOG_v0.0.69 a v0.0.72): el
> almacenamiento de un nudo entre dos materiales en el núcleo (`_node_props`, el primer elemento; hasta
> 0.96 % en el 044 con una malla gruesa, dentro con la del caso; `pedido_ogr_core_018.md`); los tiempos
> de un transitorio se comprueban al calcular (como regla del modelo bloqueaban añadir una fase); la
> identidad sin χ, exacta solo con una línea de la malla en el nivel freático. **Lo que queda para su
> OK**: D1, D2, D5–D8, D10–D16, D18–D20; la gráfica de k(ψ) y θ(ψ) en el diálogo (RF-1, abajo), que
> no se hizo; el balance integrado en el tiempo (D13), que el núcleo no da; y si se pide a OGR-Core la
> corrección de `_node_props`.
>
> **Revisada el 2026-12-09.** Cuatro decisiones de fondo las eligió la propietaria ese mismo día
> entre las opciones propuestas: **los casos que la cierran** son GW-14, GW-17, GW-18, GW-23 y
> CON-09 (validaciones) y SLP-67 (comparación) (D17); **la curva de retención es la de van
> Genuchten (1980) sin valor por defecto**: el usuario da α, n, θs y θr (D3); **los métodos de χ
> son los cuatro de fórmula cerrada**: Bishop, Bolzon, Gudehus y Khalili (D9); **el almacenamiento
> se da como mv** (1/kPa), con Ss = γw·mv en un único sitio (D4). El resto (D1, D2, D5–D8, D10–D16,
> D18–D20) sale de ellas, del código y de las fuentes, y va con este documento para su OK. El cómo,
> en `plan.md`; las tareas, en `tasks.md`. Versiones (D20): **v0.0.69** (A, el modelo, el
> transitorio y la succión en el análisis), **v0.0.70** (B, resultados, operaciones, apertura de
> Slip2D e informe), **v0.0.71** (C, la ventana) y **v0.0.72** (D, los casos 042 a 047 y el
> cierre). Lo que sigue a la revisión es el borrador de alcance; donde no coincida, mandan las
> decisiones.

## Revisión del 2026-12-09

### Lo que hay hoy en el código (v0.0.68)

- **El flujo estacionario de la 017** (`model/flow.py`): sobre los elementos activos de la malla de
  cada fase (el T6 partido en cuatro T3), con el `UnsaturatedSeepageSolver` del núcleo, sus
  condiciones por tramo y vértice y por fase, la axisimetría (núcleo v0.2.24) y **k(ψ) del núcleo**
  (constante por defecto, Brooks y Corey, Fredlund y Xing, Gardner, van Genuchten y la tabla del
  usuario). **El flujo estacionario no saturado ya está hecho**: lo que la 017 llamó superficie
  libre es un flujo saturado y no saturado con k(ψ). Falta cerrarlo con un caso propio (GW-14).
- **La presión del flujo en el análisis** (`model/water.py`, 017 D6): u = máx(p, 0), los puntos con
  succión contados y cortados; σ = σ′ − p m con p por punto de integración (010). **La tensión
  efectiva no saturada cabe en ese mismo camino**: con Bishop, la presión que recibe el motor es
  χ·p donde p < 0 (D8). **No hace falta tocar el motor ni `rust/`.**
- **Las fases no tienen tiempo** (`Stage`: id y nombre). El `.h5` guarda el flujo de cada fase
  (grupo `flow`); el informe y la ventana dicen sus ajustes (regla 12). El archivo del modelo va
  por la **versión 12**.
- `Hydraulic` (por material) tiene Ks, K2/K1, ángulo, k(ψ) y sus parámetros; **no tiene retención
  ni almacenamiento**. `Material` no tiene χ.

### El núcleo (`ogr_core` v0.2.24, fijado) y OGR Slip2D

- `ogr_core.fem.seepage.TransientSeepageSolver`: la ecuación de Richards en forma mixta con Euler
  implícito, el Picard modificado de Celia, Bouloutas y Zarba (1990) y la masa concentrada; el
  almacenamiento W(P) = θ(−P) con P < 0 y θs + Ss·P con P ≥ 0 (`storage_content`); la cara de
  rezume por conmutación en cada paso; **la axisimetría** desde la v0.2.24; `solve_transient(stages,
  initial_head)` con etapas `TransientStage(time, bcs)` en tiempos absolutos, el campo inicial dado
  o el estacionario de las condiciones de la primera etapa; pasos automáticos (`time_steps = 0`,
  entre 4 y 200 por etapa) o fijos; 30 iteraciones de Picard por paso; por etapa, los pasos, el
  `dt`, el agua almacenada y su cambio.
- `HydraulicProperties`: la retención de **van Genuchten (1980) para todos los modelos** con su α
  propio (`wc_alpha`, 0.036 1/m por defecto, **ajustado a dos transitorios publicados**: el núcleo
  lo declara convención de OGR), θs = 0.4 y θr = 0.05 por defecto, la n y la m de van Genuchten
  (`vg_n`, `vg_m`) también para la retención, y `specific_storage` (1e-5 1/m por defecto). Con el
  modelo k(ψ) de van Genuchten, el α de la retención es el de la permeabilidad (Mualem).
- **La exponencial de Gardner** (k = Ks e^(−αψ), la de GW-14) no está, pero **la tabla del
  usuario es log-lineal entre sus puntos** (`kr_user_defined`): ln k lineal en la succión es
  exactamente la exponencial. Dos puntos la dan sin aproximación (D7).
- **Hallazgo (regla 6, para OGR-Core)**: `TransientSeepageSolver._node_props` da a cada nudo las
  propiedades del **primer** elemento que lo contiene (su docstring dice «promediadas»): en un nudo
  entre dos materiales, el almacenamiento concentrado entero toma el Ss y la retención de uno solo.
  Es un error de una fila de nudos, que baja con la malla; GW-18 (dos capas con mv 1 y 10) lo
  medirá (T13). Se reporta antes de corregir nada (`pedido_ogr_core_018.md`).
- La resistencia no saturada de equilibrio límite (φb) está en `ogr_core.materials`; **no hay
  tensión efectiva no saturada** en el núcleo (ningún χ): es de este programa (D8, D9).
- **OGR Slip2D**: su transitorio guarda las condiciones por nudo de su malla (como en la 017, D14):
  no se pueden traer.

### Las fuentes

`Referencias/Bibliografia` sigue sin ninguna fuente del agua. Como en la 017, **las soluciones de
los casos se deducen aquí**, cada una en su script de `comprobaciones/` y comprobada de forma
independiente con diferencias finitas finas:

| Caso | Solución | Dónde |
|---|---|---|
| GW-14 | **Gardner** (la de la ficha, deducida de Darcy con k = Ks e^(−αψ)): ψ(z′) = −(1/α) ln[q/Ks + (1 − q/Ks) e^(−αz′)], z′ la altura sobre el nivel freático, q la infiltración (+) o la exfiltración (−) | `columna_gardner.py` |
| GW-17 | **Terzaghi** (1923), la serie de la ficha: ue/u0 = Σ (2/M) sin(MZ) e^(−M²T), M = π(2m+1)/2, T = cv t/H², cv = k/(mv γw) | `disipacion.py` |
| GW-18 | **Dos capas** (Pyrah 1996 no se ha conseguido): desarrollo en autofunciones de Sturm-Liouville deducido aquí. Con cv igual en las dos, las autofunciones son sin(λz) arriba y A cos(λ(L − z)) abajo; la continuidad de u y de k ∂u/∂z da tan(λh1) tan(λh2) = k1/k2, y la ortogonalidad con peso mv da los coeficientes | `disipacion.py` |
| GW-23 | **Ferris**, la de la ficha: h = h0 + ΔH erfc(x/√(4Dt)), D = k/(γw mv) (el semiespacio; con 100 ft y 600 h, erfc(100/(2√(D t))) < 1e-3: el borde derecho no se nota) | `acuifero.py` |
| CON-09 | **Bishop** (1959): σ′v = σv − χ p, p = γw (h − y) hidrostática, θ de van Genuchten (1980) y χ de cada método | `bishop.py` |

**El almacenamiento** (D4): la ec. 11 de T11 escribe el transitorio con m2w ρw g ∂h/∂t, y la
ecuación de Terzaghi con cv = k/(mv γw) es la de difusión de la altura con D = k/Ss: Ss = γw mv.
**Los χ** (D9) se citan por su autor original, como T11 §3 y la ficha de CON-09: Bishop (1959),
Bolzon, Schrefler y Zienkiewicz (1996), Gudehus (1995) y Khalili, Geiser y Blight (2004); no están
en `Bibliografia`. Aitchison (1961) y Kohgo et al. (1993), fuera (D9).

### Las fichas releídas

- **GW-14**: Ks = 1e-7 m/s, α = 1 1/m, q = ±1e-8 m/s, L = 1 m, el nivel freático en la base;
  la función de la referencia sin documentar. Valores de control: altura de presión −0.841 m
  (infiltración) y −1.189 m (exfiltración) en la cara superior.
- **GW-17**: mv = 0.01 1/kPa, k = 1e-5 m/s (cv = 1.019e-4 m²/s con γw = 9.81), u0 = 100 m de altura
  de presión; caso 1 drenado arriba y abajo, caso 2 solo arriba; perfiles a 100–2000 s.
- **GW-18**: k y mv 1 y 10 (cv = 1), γw = 1, u0 = 1000; drenado arriba; tres configuraciones;
  perfiles a 0.0005–1 s. Con γw = 1 el caso es adimensional; aquí, con las unidades del modelo.
- **GW-23**: k = 4 ft/h, mv = 0.1 (la unidad no se dice; con γw = 62.4 lb/ft³ y mv en ft²/lb,
  D = 0.641 ft²/h, y la altura a 600 h en x = 50 ft es 0.35 ft, la lectura de la figura, ≈ 0.4:
  así se interpreta). Caso 1, h0 = 0 y 5 ft en el borde; caso 2, h0 = 5 y 10 ft.
- **CON-09**: E = 1e4 kPa, ν = 0.2, van Genuchten α = 2.24 1/m y n = 2.286, el nivel freático a
  media altura de una columna de 2 m, se = 5 kPa (Khalili); el peso específico no se da (≈ 20). La
  porosidad 0.36 de la tabla 9.1 (θs).
- **SLP-67**: la presa de Huang y Jia (2009): c = 13.8 kPa, φ = 37°, γ = 18.2; **la permeabilidad,
  la retención y el almacenamiento no se documentan**: el caso es una comparación (D17).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | — | **Todo sobre el solver del núcleo y sobre el camino de presiones de la 010 y la 017.** El transitorio, con `TransientSeepageSolver` sobre la malla del flujo de la 017 (D1 de la 017); la tensión efectiva no saturada, como la presión χ·p que recibe el motor. **No se toca `rust/`** | Lo genérico del flujo es del núcleo; la succión en el análisis cabe en la presión por punto |
| D2 | Dudas 7 y 9: el tiempo | **Cada fase tiene un tiempo** (`Stage.time`, en segundos, el del final de la fase desde el comienzo del transitorio; las unidades del modelo son fijas, 004 D5, y k va en m/s). El flujo es **estacionario** (la 017, por defecto) o **transitorio** (`FlowSettings.transient`). En transitorio, **la fase k evoluciona de t(k−1) a t(k)** con sus condiciones, constantes dentro de la fase, desde el campo al final de la anterior (la primera, desde el inicial, D5); **las condiciones cambian solo por fase** (lo único que documenta la referencia para el agua, M24 §13). Euler implícito, el del núcleo (sin elección de esquema). Los pasos por fase, los automáticos del núcleo (`time_steps` = 0) o un número fijo; las iteraciones por paso, las del núcleo (30); la tolerancia y la relajación, las del estacionario. **Los tiempos crecen estrictamente**; solo la primera fase puede tener tiempo 0, y entonces es el estacionario inicial. **Los elementos activos del flujo son los mismos en todas las fases** (un dominio que cambia con el tiempo, a una spec posterior); los materiales pueden cambiar por fase (012), y cada fase se calcula con los suyos | El convenio del núcleo (etapas con tiempo absoluto), con las fases de la 012 |
| D3 | Duda 2: la retención | (Elegido por la propietaria.) **Van Genuchten (1980)**, θ(ψ) = θr + (θs − θr)[1 + (αψ)ⁿ]^(−m), m = 1 − 1/n (Mualem), con **α, n, θs y θr dados por el usuario, sin valor por defecto**. Con el modelo k(ψ) de van Genuchten, α, n y m son los suyos (uno solo, como el núcleo); con otro, `wc_alpha` y `wc_n` propios. **Todo material de un flujo transitorio, y todo material con χ, necesita su retención**: si falta, el cálculo se niega y nombra el material y el parámetro | El α ajustado del núcleo no puede validar ni defenderse (reglas 1 y 12) |
| D4 | RF-10: el almacenamiento | (Elegido por la propietaria.) **mv** (1/kPa) por material, **sin defecto**; **Ss = γw mv** en un único sitio (`model/flow.py`), con γw el del modelo. Todo material de un flujo transitorio lo necesita | Lo que dan las fichas y la referencia; la ec. 11 de T11 y cv = k/(mv γw) |
| D5 | Duda 5: el campo inicial | **El estacionario de las condiciones de la primera fase** (por defecto, el del núcleo) o **una altura de presión uniforme** en todo el flujo (`initial_pressure_head`, m: GW-17 y GW-18). Por material, la rejilla o Ru, fuera (ningún caso). Una presión inicial incompatible con las condiciones de la primera fase la corrige el primer paso (las alturas dadas mandan), como en la solución de Terzaghi | Lo que piden los casos, sin inventar reglas de mezcla entre materiales |
| D6 | Duda 4 | El modelo k(ψ) por defecto sigue siendo el constante; el *Simple*, fuera (017, D4) | Sin cambio |
| D7 | Duda 3: Gardner exponencial | **La tabla del usuario con dos puntos** (0, Ks) y (s1, Ks e^(−α s1/γw)), s1 en kPa por encima de la mayor succión: ln k es lineal en la succión, **la exponencial exacta**. No se pide nada a OGR-Core. GW-14 se cierra así | Exacta, sin función nueva |
| D8 | Duda 8, RF-8, RF-9: la succión en el análisis | **Tensión efectiva única de Bishop** (1959): σ′ = σ − χ u (compresión positiva, aire a presión atmosférica). En el convenio del motor (tracción positiva, σ = σ′ − p m), **el motor recibe χ·p donde p < 0 y p donde p ≥ 0**: la conversión, en un único sitio (`model/water.py`, regla 10). **Solo en los materiales del método `fem`**: la succión la da el flujo; en los demás métodos u ≥ 0 (010, D10). Sr = θ/θs y Se = (θ − θr)/(θs − θr), con la retención del material (D3) en ψ = −p/γw. La resistencia con φb de Fredlund y la de Vanapalli, **fuera**: cambiarían la ley del motor (Rust). El tope de succión de Slip2D es de la φb: no aplica | Una sola tensión efectiva, sin contar dos veces la succión (T11 §3.3) |
| D9 | Duda 8: los χ | (Elegido por la propietaria.) **Ninguno** (por defecto: la succión se corta, la 017), **Bishop** χ = Sr, **Bolzon** χ = Se, **Gudehus** χ = Sr(2 − Sr) y **Khalili** χ = (s/se)^(−0.55) si s > se, 1 si no (se en kPa, sin defecto). Aitchison (expresión ilegible), Kohgo (su χ impreso es la derivada de ueq) y las tablas, fuera. Cada χ, probado en un punto contra su fórmula (regla 8) | Lo de fórmula cerrada y fuente citable |
| D10 | Duda 6 | El almacenamiento derivado de la elasticidad (las variantes de T11 §1), **a la 019** | Es consolidación |
| D11 | Duda 10, RF-7: el SSR en un transitorio | **Un instante es una fase**: el SSR de la 009 se hace en la fase de sus ajustes, con las presiones del final de esa fase fijas (009, RF-7). El resultado dice el tiempo de la fase | Sin mecanismo nuevo |
| D12 | Duda 11 | Las tolerancias del núcleo, como la 017 (D9), con el resultado | Sin cambio |
| D13 | RF-5: lo que se dice del transitorio | Por fase: su tiempo, los pasos, el `dt`, las iteraciones, si convergió, **el agua almacenada y su cambio en la fase** (del núcleo) y el caudal de los contornos al final de la fase (en transitorio no se anula su suma: es el agua que se almacena). El campo inicial y su convergencia. El balance integrado en el tiempo, fuera (el núcleo da solo el último paso); se comprueba como identidad en los tests (un paso por fase: el cambio del agua = el caudal por el `dt`) | Lo que el núcleo da, sin rodearlo |
| D14 | RF-1, RF-2: los resultados | En el `.h5`, el grupo `flow` de cada fase añade el tiempo, los pasos, el `dt`, el agua almacenada y su cambio. El catálogo añade, por triángulo del flujo, **el contenido de agua θ y el grado de saturación Sr** (con la retención de su material en la presión de su centro; sin retención, no se dan). La presión que toma el análisis, χ·p, es la `pore_pressure` de cada punto (010). La historia por fases da el tiempo de cada fase | Lo que piden H1 a H4 |
| D15 | Archivo, interfaz y operaciones | El `.ogrfem2d` pasa a la **versión 13** (lee la 12): el tiempo de las fases; el transitorio, el campo inicial, los pasos y las iteraciones por paso; la retención y mv de cada material; su χ y se. La ventana: el tiempo en el diálogo de las fases; el transitorio en los ajustes del flujo; la retención y mv en el diálogo de la propiedad hidráulica; χ en el del agua del material; θ y Sr en la interpretación. Las operaciones de siempre, con los argumentos nuevos | Reglas 2, 3 y 12 |
| D16 | La apertura de Slip2D | Trae la retención (θs, θr, α y n de su `HydraulicProperties`, que son los del archivo, no defectos de aquí) y mv = Ss/γw. **No trae** sus etapas transitorias (condiciones por nudo de su malla), y lo dice | Lo que se puede llevar sin inventar |
| D17 | Duda 1: validación | (Elegido por la propietaria.) **042, GW-14** (Gardner, las dos variantes); **043, GW-17** (Terzaghi, los dos casos); **044, GW-18** (dos capas, la solución de aquí, las tres configuraciones); **045, GW-23** (Ferris, los dos casos); **046, CON-09** (Bishop con los cuatro χ y sin χ); **047, SLP-67** (comparación: el SSR en los cuatro estados frente a Huang y Jia 2009, con la permeabilidad y la retención elegidas aquí y dichas). **Identidades** en la suite: el transitorio largo tiende al estacionario; mv = 0 da el estacionario en cada fase; el balance de un paso; un modelo sin transitorio ni χ da los mismos bits; χ = 1 (saturado) no cambia nada. **Regla 7**: cada opción nueva mueve el número. Tolerancias escritas antes de medir (T0b) | Cada pieza contra algo externo |
| D18 | Fuera de alcance | Lo del borrador y además: la φb y Vanapalli (D8); Aitchison, Kohgo y las tablas de χ (D9); el campo inicial por material (D5); condiciones que cambian dentro de una fase (D2); el dominio que cambia con el tiempo (D2); el peso que depende de la saturación (CON-11, modelo 3); Crank-Nicolson | Ningún caso de esta spec las pide, o no tienen fuente |
| D19 | Casos límite | Una fase de duración nula que no es la primera estacionaria: se niega. Un material de un transitorio sin mv o sin retención: se niega, con su nombre. θr ≥ θs, n ≤ 1 o α ≤ 0: regla del modelo. χ fuera de [0, 1]: imposible con estos cuatro (Sr y Se en [0, 1]; la potencia con s > se). Toda la columna saturada: Ss solo; toda seca: la capacidad del núcleo | Lo que ya dicen 004, 010 y 017 |
| D20 | Partes y versiones | **Cuatro partes, todas en `main`**: **A, v0.0.69**, el modelo (tiempo, transitorio, retención, mv, χ), el archivo (13), la huella, el transitorio en `model/flow.py` y χ en `model/water.py`, con sus identidades y la regla 7; **B, v0.0.70**, el `.h5`, el catálogo, las operaciones, la apertura de Slip2D y el informe; **C, v0.0.71**, la ventana; **D, v0.0.72**, los casos 042 a 047 y el cierre | Como la 017 |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fase 4 suma GW-14, GW-17, GW-18, GW-23 y CON-09 a sus casos.
- **La 019** recibe el almacenamiento derivado de la elasticidad (D10) y la condición inicial por
  material si la consolidación la pide.
- **OGR-Core**: el hallazgo de `_node_props` (D1, revisión), con su medida en GW-18.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-09: lo encontrado, en «Revisión del 2026-12-09».)*

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - `ogr_core/fem/seepage.py`: `UnsaturatedSeepageSolver` (k(ψ) por Picard con subrelajación;
        si no converge, aceleración de Anderson y continuación con Newton); `TransientSeepageSolver`
        (ecuación de Richards en forma mixta, Euler implícito, Picard modificado de Celia, Bouloutas
        y Zarba 1990, almacenamiento concentrado, almacenamiento específico bajo el nivel freático;
        etapas `TransientStage` con su tiempo y sus condiciones; campo inicial dado,
        `initial_head`, o estacionario; número de pasos automático, `_auto_time_steps`; balance de
        masa por etapa, `stored_water`).
      - `ogr_core/hydraulic/permeability_models.py`: constante, *Simple* (convención de OGR sin
        fuente, D190), Brooks y Corey (1964), Fredlund y Xing (1994), Gardner en forma racional,
        van Genuchten (1980) y tabla; cada uno en su unidad de succión (altura o kPa, v0.1.200).
        **No tiene la forma exponencial** de la conductividad que usa la solución de GW-14.
      - `ogr_core/hydraulic/hydraulic_properties.py`: **una sola curva de retención, la de van
        Genuchten, para todos los modelos** (convención de OGR, D191); su α por defecto,
        0.036 1/m, se eligió porque reproducía mejor los transitorios publicados de los problemas
        17 y 18 del banco de filtración de Slip2D (`retention_alpha`); θs, θr y almacenamiento
        específico con defecto propio. `water_content`, `specific_moisture_capacity`,
        `storage_content`.
      - Resistencia no saturada **de equilibrio límite** (φb de Fredlund, con el tope de succión de
        la spec 005 de Slip2D) en `ogr_core/materials/` y `hydraulic/pore_pressure.py`. **No hay**
        tensión efectiva no saturada para elementos finitos (ningún método de χ).
      - **Lo que no tiene, visto**: axisimetría y T6 (como en la 017); funciones del tiempo
        continuas (solo etapas); condición inicial por material (la referencia ofrece seco,
        presión, Ru, rejilla o interpolada, M24 §9); el coeficiente mv de las fichas como dato (el
        núcleo pide almacenamiento específico).
      - Evidencia del solver: en OGR-Core, `tests/test_transient_celia_v1268.py` (Celia et al.
        1990: posición del frente y balance de masa), `test_transient_face_rule_v1274.py`,
        `test_transient_carried_state_v1282.py`, `test_picard_steep_curve_v1266.py`,
        `test_unsaturated_v127.py` (formas y límites de cada k(ψ)); en Slip2D,
        `tests/test_transient_v130.py`, `test_transient_coupling_v1125.py` y su spec
        `005-filtracion-transitoria-acoplada` (problema 102, aquí VER-SLP-120: cuatro factores
        permanentes publicados como criterio; los 22 intermedios, como medición, porque no se
        publican ks, θ(ψ) ni Ss).
      - Aquí: lo que deje la 017.
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 017: flujo estacionario, condiciones de contorno, presiones en el análisis tensional y la
  malla del flujo (su duda 1). La frontera entre las dos se discute en su duda 4.
- Spec `004-modelo-y-proyecto`: el **tiempo** de cada fase (hoy una fase no tiene tiempo).
- Specs 008, 009 y `010-presiones-hidrostaticas`: tensión efectiva, SSR por instante, convenio.
- Spec `005-resultados`: magnitudes por instante (`POST-HIST`, `POST-LINEA`) y su `.h5`.

## Contexto y objetivo

Sobre el flujo estacionario saturado de la 017 faltan tres cosas. La **zona no saturada**: la
permeabilidad cae con la succión y el agua retenida depende de ella (`FLU-NOSAT`, 30 casos). El
**tiempo**: almacenamiento, condiciones que cambian por etapa, lluvia, un estado inicial impuesto
(`FLU-TRANS`, 20; `CC-Q`, 10; condición inicial impuesta, en `OTRO`: GW-17 y GW-18). Y la
**succión en la resistencia**: la tensión efectiva no saturada (`UNSAT-MEC`, 7). El núcleo tiene las
dos primeras, validadas en Slip2D; la tercera no existe en elementos finitos. El plan no da casos de
cierre propios para esta spec: los de la fase son de la 017 y de la 019.

## Usuarios / actores

- **Ingeniero de taludes con lluvia, presas con llenado o desembalse y columnas de laboratorio.**
- **El SSR de la 009**, que se calcula en instantes elegidos de un transitorio.
- **OGR Slip2D**, que comparte el solver y sus convenciones a través del núcleo.

## Historias de usuario

- H1: Como ingeniero quiero elegir la función de permeabilidad y la curva de retención de cada
  material, con su gráfica, para representar un suelo no saturado.
- H2: Como ingeniero quiero definir etapas con su tiempo y sus condiciones (lluvia, subida o bajada
  del embalse) y ver cómo evolucionan las presiones.
- H3: Como ingeniero quiero imponer un campo de presiones inicial, para estudiar su disipación.
- H4: Como ingeniero quiero que la succión aumente la resistencia solo con el método que elija, y
  ver ese método con el resultado.

## Requisitos funcionales (EARS)

**No saturado**

- RF-1: EL SISTEMA ofrece las funciones de permeabilidad del núcleo, cada una con su fuente, y la
  curva de retención que se decida (duda 2), con sus parámetros, unidades y gráfica.
- RF-2: EL SISTEMA muestra con el resultado el modelo, la curva de retención y cada parámetro
  tomado por defecto (regla 12), y el defecto ajustado del núcleo se dice como tal (duda 2).
- RF-3: SI la iteración no lineal no converge, ENTONCES EL SISTEMA lo dice con su historia, como en
  la 017, RF-6.

**Transitorio**

- RF-4: EL SISTEMA resuelve el flujo transitorio con el solver del núcleo, por etapas con su tiempo
  y sus condiciones, desde un campo inicial estacionario, dado o impuesto por material (duda 5).
- RF-5: EL SISTEMA da los pasos de tiempo usados en cada etapa y el error del balance de masa con el
  resultado; el paso, como la malla, lo fija cada caso (reglas 9 y 12).
- RF-6: EL SISTEMA admite caudal e infiltración por etapa (`CC-Q`) y las condiciones de la 017 en
  cada etapa; SI una condición cambia dentro de una etapa, ENTONCES según la duda 7.
- RF-7: CUANDO se pide, EL SISTEMA calcula el análisis tensional o el SSR en los instantes elegidos,
  con las presiones de ese instante fijas durante el SSR (009, RF-7).

**Tensión efectiva no saturada**

- RF-8: EL SISTEMA calcula la tensión efectiva con succión por el método que elija el usuario (los
  que pida un caso, cada uno con su fuente original) o, aparte, la resistencia no saturada de
  Mohr-Coulomb; nunca los dos sumados sin que el usuario lo vea (duda 8).
- RF-9: El convenio de la succión y de la presión negativa es el de la 010 y la 017, en un único
  sitio (regla 10).

**Reglas transversales**

- RF-10: Cada parámetro y opción nuevos (α, n y m de la retención, θs, θr, almacenamiento, esquema y
  número de pasos, método de χ, tope de succión) llevan su test que mueve el número (regla 7); los
  textos pasan por `tr()` y las acciones están en el menú *Agua* (reglas 2 y 3).
- RF-11: Cada ley nueva (retención, χ) se prueba en un punto contra su fuente antes de usarse en un
  modelo (regla 8), con su oráculo en Python si va al motor (ADR-0001).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-GW-14`, columna no saturada estacionaria | Gardner (1958; la ficha da 1958 y 1959) | Altura de presión en la columna, infiltración y exfiltración (duda 3) |
| `VER-GW-23`, acuífero confinado transitorio | Ferris, en Tao y Xi (2006) | Altura frente a x en los instantes de la ficha (unidades imperiales) |
| `VER-GW-17`, disipación de un exceso uniforme | Terzaghi, en Lambe y Whitman (1979) | Isócronas de presión; necesita la condición inicial impuesta |
| `VER-GW-18`, disipación en suelo estratificado | Pyrah (1996) | Isócronas con dos materiales del mismo cv |
| Infiltración en columna (test del núcleo) | Celia, Bouloutas y Zarba (1990) | Frente de humedad y balance de masa (evidencia del solver) |
| `VER-GW-10`, flujo libre con van Genuchten | Clement et al. (1996); Dupuit como aproximación | Caudal y freática para cuatro niveles aguas abajo |
| `VER-GW-06`, `-07`, `-20`, `-21`, `-22` | Lam y Fredlund (1984) y Fredlund y Rahardjo (1993), resultados numéricos | Alturas en líneas y caudales |
| `VER-GW-08`, zanja con lluvia | Gureghian (1981), numérica | Caudales |
| `VER-CON-09`, tensión efectiva no saturada | Bishop (1959) y el χ de cada método (Gudehus 1995, Khalili et al. 2004, Bolzon et al. 1996, Aitchison, Kohgo et al. 1993) | Perfil de tensión efectiva vertical |
| `VER-CON-11`, pesos según el estado | Bishop (1959) | Tensiones vertical total y efectiva |
| `VER-SLP-67`, presa en transitorio | Huang y Jia (2009), equilibrio límite y SSR publicados | Factor por instante |
| `VER-SLP-120`, desembalse rápido | Factores de equilibrio límite publicados en estado permanente (los que usó la spec 005 de Slip2D) | Factor en los estados permanentes, no en los intermedios |
| Transitorio largo frente a estacionario | Identidad | Con condiciones fijas, el transitorio tiende al estacionario de la 017 |
| Almacenamiento nulo en saturado | Identidad (por comprobar en la fuente) | Mismo campo que el estacionario en cada etapa |
| Regla 7 | — | Cada opción de RF-10 mueve el número |

Se proponen como los que la cierran **GW-14**, **GW-23** y **GW-17** (analíticas) y **CON-09** para
la tensión efectiva no saturada. GW-05, GW-09, GW-11 y GW-19 solo tienen otro programa como
referencia: serían comparaciones.

## Fuentes por conseguir

- Ninguna de agua en `Referencias/Bibliografia`.
- Funciones hidráulicas: van Genuchten (1980), Fredlund y Xing (1994), Brooks y Corey (1964),
  Gardner (1958), que cita el núcleo y no T11 (el manual de flujo no define las funciones, T11
  §1.3). El núcleo fecha a Gardner en 1958 y en 1956 en el mismo módulo; la ficha de GW-11, en
  1956. Mualem, si la permeabilidad de van Genuchten se deriva de él (por comprobar).
- Transitorio: Fredlund y Rahardjo (1993); Celia, Bouloutas y Zarba (1990); Lewis y Schrefler,
  citado incompleto en T11 §1.
- Tensión efectiva no saturada: Bishop (1959), Khalili et al. (2004), Gudehus (1995), Bolzon et
  al. (1996), Kohgo et al. (1993), Aitchison (T11 §3 lo fecha en 1961; la ficha de CON-09, en
  1960; T11 dice que su expresión impresa no se puede interpretar sin la fuente); resistencia:
  Fredlund, Morgenstern y Widger (1978) y Vanapalli et al. (1996).
- Las de los casos: Ferris (en Tao y Xi 2006), Lambe y Whitman (1979), Pyrah (1996), Clement et
  al. (1996), Gureghian (1981), Lam y Fredlund (1984), Huang y Jia (2009).
- La relación entre el mv de las fichas y el almacenamiento específico del núcleo, con su fuente.

## Requisitos no funcionales

- Un transitorio largo (EJ-UNS-01: cinco años y doce días de lluvia horaria) termina en un tiempo
  razonable y se puede cancelar (006).
- Unidades de tiempo del proyecto (s, h, días; GW-23 en pies y horas), convertidas en un sitio.
- Slip2D sigue bit a bit con lo que se pida al núcleo.

## Casos límite

- Succión enorme en una capa seca; k(ψ) muy pendiente (arenas); kr mínimo alcanzado.
- Etapa de duración nula; etapa con un solo paso; frente de humedad más fino que la malla.
- Toda la columna saturada (el almacenamiento solo es el específico); toda seca.
- Una presión inicial impuesta incompatible con las condiciones de la primera etapa.
- χ fuera de [0, 1] por datos de tabla; saturación residual igual a la saturada.

## Fuera de alcance

- Consolidación acoplada y no drenado (019); el almacenamiento derivado de la elasticidad, según
  la duda 6.
- Histéresis de la retención, aire como fase propia y modelos con succión (Barcelona, sin fuente en
  T11 §3); hielo y acoplamiento térmico (fase 7).
- Condición inicial impuesta de velocidad o de temperatura (`OTRO` en DYN-02, THM-02, THM-10).
- Lluvia con datos climáticos y balance superficial (`TER-SEB`).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D3, D4, D9 y D17, elegidas por
      ella; el resto, aprobadas el 2026-12-09)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva (salvo la gráfica de RF-1;
      «Los RF, uno a uno», abajo)
- [x] Cada función hidráulica y cada χ, probados en un punto contra su fuente (regla 8)
- [x] Los casos que la cierran dentro de tolerancia, con su malla y su paso de tiempo fijados
- [x] Lo pedido a OGR-Core, en una versión etiquetada y fijada aquí: nada pedido (el hallazgo de
      `_node_props`, reportado y medido, no bloquea)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»

## Los RF, uno a uno (2026-12-09)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho, **sin la gráfica**: las funciones del núcleo y la retención de van Genuchten con sus parámetros y unidades en el diálogo de la propiedad hidráulica; la gráfica de k(ψ) y θ(ψ) no se hizo (para el OK de la propietaria: la 017 tampoco la tiene) | `gui/dialogs/flow.py`; `test_gui_transient_v0071` |
| RF-2 | Hecho: el modelo, la retención, mv, χ y los ajustes del transitorio con el resultado (regla 12); sin defectos ajustados (D3) | `translate.flow_values`; `test_transient_results_v0070` |
| RF-3 | Hecho: un paso que no converge lo dice el núcleo en las notas de la fase (su aviso, en el informe), como el estacionario | `report/info.py` |
| RF-4 | Hecho: el transitorio por fases con su tiempo, desde el estacionario o una altura de presión | `model/flow.py`; `test_transient_flow_v0069`; casos 043 a 045 |
| RF-5 | Hecho como D13: los pasos y el `dt`, el agua almacenada y su cambio; el balance integrado, no (el núcleo da el último paso; la identidad de un paso, en los tests) | `test_transient_flow_v0069` |
| RF-6 | Hecho: caudal e infiltración por fase (las condiciones de la 017); dentro de una fase, constantes (D2) | `model/flow.py` |
| RF-7 | Hecho: el SSR en la fase de sus ajustes, con las presiones del final de esa fase (D11) | caso 047 |
| RF-8 | Hecho: Bishop con cuatro χ; la φb y Vanapalli, fuera (D8) | `model/suction.py`; caso 046 |
| RF-9 | Hecho: χ p en un único sitio, en el convenio de la 010 | `suction.engine_pressure` |
| RF-10 | Hecho: la regla 7 de cada opción (tiempo, transitorio, campo inicial, P0, pasos, pasadas, θs, θr, α, n, mv, χ, se); textos traducidos; acciones en el menú *Agua* | `test_transient_flow_v0069`, `test_suction_v0069`, `test_gui_transient_v0071` |
| RF-11 | Hecho: cada χ en un punto contra su fórmula; la retención (la del núcleo) en un punto contra van Genuchten escrita en el test | `test_suction_v0069`, `test_transient_results_v0070` |

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. Casos de cierre.** El plan no da ninguno a esta spec. Los propuestos
  arriba (GW-14, GW-23, GW-17, CON-09) son analíticos; ¿se aprueban, u otros?
- [NECESITA ACLARACIÓN] **2. La curva de retención y su defecto.** El núcleo usa la de van Genuchten
  para todos los modelos y un α elegido por ajuste a unos transitorios publicados. Un defecto
  ajustado a un caso no puede validar ese caso (regla 1) y cambia el resultado (regla 12). Opciones:
  (a) adoptar la convención del núcleo, a la vista; (b) una retención por modelo con su fuente,
  pedida a OGR-Core; (c) que el usuario dé siempre la curva. Antes, comprobar si los problemas 17 y
  18 de Slip2D son los VER-GW-17 y -18 de aquí (aquí son disipaciones saturadas).
- [NECESITA ACLARACIÓN] **3. La forma exponencial de Gardner** que pide GW-14: (a) pedirla a
  OGR-Core con su fuente; (b) aproximarla con una tabla, y el caso sería otro; (c) dejar GW-14.
- [NECESITA ACLARACIÓN] **4. Modelo de permeabilidad por defecto**: el núcleo, constante; la
  referencia, *Simple* (P08), que el núcleo imita con números propios sin fuente. ¿Cuál, o ninguno?
- [NECESITA ACLARACIÓN] **5. Condición inicial** (`OTRO`, GW-17 y GW-18): campo dado, estacionario
  de la 017 o por material como la referencia (seco, presión, Ru, rejilla, interpolada); ¿y cuál por
  defecto?
- [NECESITA ACLARACIÓN] **6. Almacenamiento derivado de la elasticidad** (consolidación desacoplada:
  CON-07, CON-08, el modelo desacoplado de CON-10 y los enfoques 2a y 3a de STR-32). T11 §1 da tres
  variantes, una con un factor sin derivar. ¿Aquí o en la 019?
- [NECESITA ACLARACIÓN] **7. Condiciones en el tiempo**: solo por etapas, como el núcleo y lo único
  que documenta la referencia para el agua (M24 §13), o funciones del tiempo dentro de una etapa.
- [NECESITA ACLARACIÓN] **8. Succión en la resistencia**: tensión efectiva única con χ (nueve
  métodos en T11 §3, ¿todos?) o resistencia no saturada (φb, Vanapalli), o las dos excluyentes; la
  referencia advierte de no contar dos veces la succión (T11 §3.3). ¿Y el tope de succión que Slip2D
  añadió en su spec 005?
- [NECESITA ACLARACIÓN] **9. Esquema y pasos de tiempo**: el núcleo usa Euler implícito y pasos
  automáticos; la referencia nombra diferencias centradas y regresivas sin decir su defecto (T11
  §1.4). ¿Se expone el esquema? ¿Pasos fijos por caso?
- [NECESITA ACLARACIÓN] **10. SSR en un transitorio** (SLP-67, SLP-120, EJ-SEE-03): ¿en qué
  instantes, y cómo se marcan en la interfaz?
- [NECESITA ACLARACIÓN] **11. Tolerancias del no lineal** (núcleo 1e-4, referencia 1e-6, P08), como
  la duda 9 de la 017.

La referencia P08 es de la carpeta A del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`, `reproducciones/`); M24, de la
carpeta B (`modelo/M24_agua_subterranea.md`).
