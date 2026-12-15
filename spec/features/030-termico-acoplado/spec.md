# Spec 030 — Térmico acoplado con la mecánica: la deformación térmica

> **Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D22 aprobadas, con la
> partición de D1 (los borradores 033, 034 y 035); hecha en v0.0.134 a v0.0.137, los casos 078 a 080
> dentro de tolerancia. La anomalía previa de la referencia, que no resolvía una fase sin ningún grado
> de libertad libre (Rust sí), corregida después del cierre con su OK (v0.0.138). Queda anotado, sin
> hacer: los diálogos de la dilatación, no revisados a mano, solo con los tests sin pantalla.
>
> **Hecha el 2026-12-15** (v0.0.134 a v0.0.137), **a falta del OK de la propietaria a D1–D22**: los
> casos 078 a 080 cumplen con los números que se predijeron antes de medir (el 080, los errores del
> prototipo de una dimensión a sus cuatro cifras). Lo encontrado: THM-15 y THM-16 dan αΔT porque la
> referencia no pone la deformación térmica fuera del plano (con ν = 0.3, (1 + ν)αΔT); el factor del SSR
> no cambia con la dilatación (el análisis límite: D13); el endurecimiento y ablandamiento sin su estado
> iniciado se niega (D4); y, de antes y sin corregir, la referencia no resuelve una fase sin ningún
> grado de libertad libre (Rust sí).
>
> **Revisada el 2026-12-15 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 030, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las quince dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D22) tomadas con el código de la v0.0.133 y las fuentes que ya están en
> `Referencias/Bibliografia`. **Las decisiones van con este documento para su OK**; las de fondo, las
> primeras a revisar: **la spec se parte (D1)**: esta es la del acoplamiento termomecánico, el único
> bloque del borrador con todas sus fuentes en la carpeta; el cambio de fase, el agua con el calor y
> los contornos especiales pasan a tres borradores nuevos (033, 034 y 035); **las fuentes (D2)**:
> Zienkiewicz y Taylor (2000) para la deformación inicial, Jaeger, Cook y Zimmerman (2007) para la
> termoelasticidad y Timoshenko y Goodier para el cilindro hueco; **cómo entra en el motor (D3)**:
> desplazando la tensión de partida de cada incremento, sin tocar `rust/` ni el núcleo; **la
> deformación plana con su componente fuera del plano (D5)**, que es lo que dicen las fuentes y no lo
> que hace la referencia (hallazgo de THM-15); **la referencia de temperatura, la de la primera fase
> (D7)**; y **los casos 078 a 080 (D19)**, escritos antes de medir. El cómo, en `plan.md`; las
> tareas, en `tasks.md`. Versiones (D21): **v0.0.134** (A, el motor), **v0.0.135** (B, el modelo, el
> archivo 27, los resultados y las operaciones), **v0.0.136** (C, la ventana) y **v0.0.137** (D, los
> casos y el cierre).

## Revisión del 2026-12-15

### Lo que hay hoy en el código (v0.0.133)

- **El calor de la 029** (`engine/reference/thermal.py`, `model/thermal.py`, `results/thermal.py`):
  la temperatura de cada nudo al final de cada fase, en la malla de la fase (T3, T6, Q4, Q8,
  axisimetría), con la junta que no aísla (las copias de un nudo toman la temperatura del original) y
  los nudos propios de un revestimiento sin temperatura (NaN). Se calcula **fase a fase junto a las
  tensionales** (`results/calculate.py`), pero hoy no les pasa nada: los dos cálculos no se tocan
  (029, D17).
- **El motor tensional** (`engine/reference/solver.py`, `solve_stage`) no tiene deformación inicial.
  Cada iteración pide a la variante (referencia, NumPy o Rust) «la tensión de cada punto desde la del
  comienzo del paso con este incremento de desplazamiento»; la deformación en deformación plana cruza
  con tres componentes (xx, yy, xy), sin la fuera del plano, y la tensión con cuatro
  (xx, yy, zz, xy; en axisimetría, r, z, θ, rz).
- **Las leyes** con elasticidad lineal integran desde la tensión de prueba σ + DΔε (el predictor
  elástico de de Souza Neto et al. 2008, Box 4.2 y §7.2) y, con ella y las variables de estado,
  devuelven a su superficie: Mohr-Coulomb, Drucker-Prager y Hoek-Brown (también en Rust), la curva
  potencial (020), el endurecimiento y ablandamiento (024), la roca diaclasada (025) y las elásticas
  isótropa y anisótropa (022). **Duncan-Chang (022), Cam-Clay (023) y Hardening Soil (026) tienen una
  rigidez que cambia con la tensión**: para ellas la deformación térmica no es un desplazamiento del
  predictor.
- **Las vigas de los revestimientos** (`engine/reference/beam.py`, 013) integran la sección con la
  deformación axial y la curvatura del paso, el módulo E/(1 − ν²) de la tira en deformación plana
  (013, D5), y no existen en axisimetría (013, D12).
- **El SSR** (009) resuelve sus pruebas con `analysis.stage_from`, el mismo código que las fases: lo
  que lleve la fase lo lleva la prueba.
- **El archivo** va por la versión 26; `ThermalProperty` no tiene coeficiente de dilatación, ni
  `LinerProperty`.
- **El núcleo `ogr_core` v0.2.26 y OGR Slip2D** no tienen nada térmico. Nada que pedirles.

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| La ley con deformación y tensión iniciales, σ = D(ε − ε₀) + σ₀, y la fuerza de la deformación inicial, −∫BᵀDε₀ dV | Zienkiewicz y Taylor (2000), vol. 1, §2.2 | ec. (2.5), pág. 22 (PDF 38); ec. (2.13b) |
| **La deformación térmica isótropa**, ε₀ = αθ(1, 1, 1, 0, 0, 0), sin cortante | Ídem, §4.2.4 | ec. (4.26), pág. 94 (PDF 110) |
| **En deformación plana**, la tensión fuera del plano que aparece, y la deformación inicial equivalente en el plano, (1 + ν)αθ(1, 1, 0) | Ídem, §4.2.4 | ecs. (4.27)–(4.28), pág. 94 |
| En axisimetría, ε₀ = αθ(1, 1, 1, 0) en (r, z, θ, rz) | Ídem, §5.2.3 | ec. (5.8), pág. 115 (PDF 131) |
| La termoelasticidad lineal, ε = (1/2G)τ − ν/(2G(1 + ν)) tr(τ) I − βϑ I y su inversa, con la «tensión térmica» 3βKϑ (convenio de compresión positiva) | Jaeger, Cook y Zimmerman (2007), §7.8 | ecs. (7.125)–(7.132), págs. 198–199 |
| **El cilindro largo en deformación plana** (w = 0) con temperatura radial: (239), la σ_z de (a), las ecuaciones de deformación plana (b) y la solución (c)–(f) | Timoshenko y Goodier, *Theory of Elasticity*, 2.ª ed., §135 | págs. 408–409 (PDF 214) |
| **El cilindro hueco con flujo estacionario**, T = T_i ln(b/r)/ln(b/a): σ_r, σ_θ y σ_z | Ídem | ecs. (244)–(247), págs. 412–413 (PDF 216) |
| El predictor elástico y la vuelta a la superficie, que solo dependen de la tensión de prueba y del estado del comienzo del paso | de Souza Neto, Perić y Owen (2008) | Box 4.2; §7.2.3, Box 7.1 |

**Lo que se deduce de esas en el plan, con su comprobación independiente** (`comprobaciones/`):

- **el bloque coaccionado** (ε = 0): σ_xx = σ_yy = σ_zz = −3KαΔT = −EαΔT/(1 − 2ν), en deformación plana
  y en axisimetría (JCZ 7.128 con ε = 0, en el convenio de tracción positiva);
- **la columna libre** en deformación plana (σ_xx = 0, ε_zz = 0, sin carga vertical): ε_yy = (1 + ν)αΔT,
  y σ_zz = −EαΔT; en axisimetría con los laterales libres, ε = αΔT en todas las direcciones y ninguna
  tensión (ZT 4.28 y 5.8; T&G (b));
- **las constantes del cilindro hueco en deformación plana** (w = 0, sin la C₃ de los extremos libres):
  C₁ y C₂ de la pág. 412, y u de (c); σ_r y σ_θ son las de (247), que no dependen de C₃, y σ_z la de (f);
- **la viga coaccionada**: N = −E′A(1 + ν)αΔT en cada componente, E′ = E/(1 − ν²), y la viga libre se
  alarga (1 + ν)αΔT (ZT 4.28 aplicada a la tira en deformación plana: es la misma hipótesis que da su
  E′ a la 013);
- **los vértices de las leyes**: un bloque coaccionado que se enfría hasta el vértice de Mohr-Coulomb
  queda en σ = c cot φ en las tres normales; el de Hoek-Brown, en s σ_ci/m_b.

**Ninguna de las que pedía el borrador para este bloque falta.** Las del cambio de fase, el agua y los
contornos especiales (Carslaw y Jaeger, Johansen, Côté y Konrad, Jame, Newman, Lunardini, Kurylyk,
Bredehoeft y Papadopulos, Frivik y Comini, Frind, Hwang, Haynes y Zarling) **no están en la carpeta y
no se han buscado en la red**: por eso van a sus borradores (D1).

**Hallazgos en la documentación** (regla 6):

- **THM-15: la deformación αΔT de la ficha no es la de la deformación plana.** Con la columna libre y la
  deformación fuera del plano nula, las fuentes dan (1 + ν)αΔT (ZT 4.28; T&G §135, (b): «(1 + ν)α for
  α»). La teoría de la referencia escribe la deformación térmica «solo en las componentes normales
  i = 1 o 3» (T12 §1.2.E, ecs. 1.40–1.42): sin la componente fuera del plano, y por eso le sale αΔT.
  Las dos coinciden solo con ν = 0. La ficha ya lo sospechaba.
- **THM-16: lo mismo en la viga.** La 013 da a la viga el módulo de la tira en deformación plana,
  E/(1 − ν²); su deformación térmica coherente es (1 + ν)αΔT. Con ν = 0 coinciden.
- **M25, «Expansion Coefficient» en 1/longitud** (la errata que ya anotó M25): es 1/temperatura
  (ZT 4.26, JCZ 7.125: «dimension [1/°K]»).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1. Partir la spec | **Se parte en cuatro** (la opción (a) del borrador, en el orden de la (b)). **Esta, la 030, es el acoplamiento termomecánico**: la deformación térmica en el análisis tensional, en sólidos y en vigas (THM-15, THM-16 y el cilindro hueco de Timoshenko y Goodier). **Tres borradores nuevos**, con el texto del borrador que les toca: **033**, cambio de fase y leyes de propiedades térmicas (calor latente, agua no congelada, Jame-Newman, Johansen, Côté y Konrad, de Vries; THM-05, -06, -11, -12); **034**, agua y calor (advección, convección natural, bloqueo de poros por hielo; THM-07, -08, -09); **035**, contornos térmicos especiales (balance energético superficial, termosifones, aislamiento de juntas, temperatura estática sin transferencia; THM-10, -13, -14) | Es el único bloque con todas sus fuentes en la carpeta y sin nada que pedir al núcleo; el borrador ya decía que podía ir primero. Los otros tres no tienen ninguna de sus fuentes |
| D2 | Las fuentes | **Las de la tabla**; lo demás, deducido en el plan y comprobado por separado | «No inventes» |
| D3 | — : cómo entra en el motor | **Como deformación inicial en `solve_stage`** (ZT 2.5 en incrementos: Δσ = D(Δε − Δε₀) en el predictor). En cada incremento, de la fracción Δλ de la carga de la fase a la siguiente, **la tensión de partida de cada punto se desplaza en −Δλ·D·Δε₀** antes de pedir la actualización a la variante: la tensión de prueba queda σ + D(Δε − Δλ Δε₀), **con la componente fuera del plano**, que la deformación de tres componentes no puede llevar. Las vigas restan la suya de su deformación axial. **Sin tocar `rust/`**: la variante Rust recibe la tensión desplazada, como la de la referencia | Exacto para toda ley que solo dependa de la tensión de prueba y del estado del comienzo del paso (dSN Box 4.2), y se comprueba ley a ley (D4); deja las tres variantes como están |
| D4 | — : las leyes | **Admitidas**: las elásticas isótropa y anisótropa (lineales), Mohr-Coulomb, Drucker-Prager, Hoek-Brown, la curva potencial, el endurecimiento y ablandamiento (con su estado ya iniciado: sin él inicia su parámetro con la tensión de partida, 024 D8, y se niega) y la roca diaclasada, **cada una con el test del mismo predictor** (dos tensiones de partida y dos deformaciones con la misma tensión de prueba dan la misma tensión y el mismo estado). **Negadas**, con el material y el porqué: Duncan-Chang, Cam-Clay y Hardening Soil (su rigidez depende de la tensión: la deformación térmica no es un desplazamiento de su predictor, y no hay fuente para ellas aquí). D de cada ley, la suya: E y ν; la anisótropa, la inversa de su flexibilidad 4 × 4 | El test es la condición de D3 |
| D5 | 9. La componente fuera del plano | **La de las fuentes**: Δε₀ = αΔT (1, 1, 1, 0) en (xx, yy, zz, xy) en deformación plana (con ε_zz = 0 total: aparece σ_zz, ZT 4.28 y T&G (a)) y en (r, z, θ, rz) en axisimetría (ZT 5.8). **No se ofrece** la variante «solo en el plano» de la referencia (T12, i = 1 o 3): no tiene fuente y no es deformación plana. **α isótropo y por material** (1/°C, D12); el anisótropo de ZT (4.29)–(4.31), fuera (ningún caso) | Hallazgo de THM-15; regla 1 |
| D6 | — : la temperatura de un punto | **La interpolada con las funciones de forma de su elemento** desde la de sus nudos al final de la fase (029, D4: «la temperatura de cada punto de integración del motor sale de la del elemento») | ZT toma «la media del elemento» por comodidad; la interpolación es la del propio elemento y no cambia nada con temperatura uniforme |
| D7 | 9. La temperatura de referencia | **La del final de la primera fase**: la primera fase (la de las tensiones iniciales) no tiene deformación térmica; **en cada fase siguiente, el incremento α(T_k − T_{k−1})** con el α del material del elemento en la fase k, en los elementos activos en las dos. **Un elemento que entra en la fase k nace sin deformación térmica** a la temperatura de su fase, y se dilata desde la siguiente. Va con el resultado (regla 12) | THM-15 y -16 parten de la temperatura de su primera fase; la «inicial» del transitorio no existe en el estacionario (029, D6); un revestimiento o un relleno se construye a la temperatura que hay |
| D8 | — : el convenio (regla 10) | **El motor recibe totales**: por fase y por punto, la deformación térmica acumulada desde que nació su elemento (D7); el motor resta la de la fase anterior en los puntos activos en las dos. **Tracción positiva**: un calentamiento (ΔT > 0, α > 0) es una deformación positiva | Regla 10 («en totales», como las cargas) |
| D9 | 9. Vigas, geosintéticos y los demás | **Las vigas de los revestimientos** (013; también las de las interfaces estructurales y los pilotes de la 016, que son vigas con una propiedad de revestimiento): α por propiedad del revestimiento; deformación axial uniforme en el canto, **(1 + ν_i)αΔT en cada componente** (la tira en deformación plana, la hipótesis del E/(1 − ν²) de la 013, D5); la temperatura de cada punto, la interpolada de sus nudos, y la de un nudo propio, la del nudo de la malla en su sitio. **Sin gradiente a través del canto** (ninguna fuente da la temperatura de sus caras aquí). **Geosintéticos, bulones, juntas, elementos infinitos y enlaces: sin deformación térmica**, y se dice | THM-16; lo demás, sin caso ni fuente |
| D10 | — : cuándo actúa | **Cuando el análisis térmico está activado y algún material o revestimiento tiene α ≠ 0**; sin interruptor aparte (sería un ajuste que no hace nada sin α: regla 7). **α = 0 por defecto**: sin dilatación, y se dice | Reglas 7 y 12 |
| D11 | 14. Lo que se niega | **Una fase dinámica (028) o acoplada con el agua (019) con deformación térmica** se niega antes de calcular, nombrando la fase (la referencia tampoco los junta, M25 §2). Las leyes de D4. α no finito. **Nada más**: el transitorio térmico, la consolidación y el dinámico en fases distintas, sí | Sin fuente para el acoplamiento termo-hidro-mecánico (la presurización térmica) ni para el térmico en el dinámico |
| D12 | 13. Unidades | **α en 1/°C**, como el resto del programa (029, D12); las tensiones en kPa | Una sola unidad por magnitud |
| D13 | 15. SSR con temperaturas | **El SSR de una fase toma su deformación térmica como parte de su carga**, con las temperaturas de esa fase fijas, como el agua en la 009; sale solo, porque sus pruebas son `stage_from`. Con su test de que mueve el número: **el desplazamiento de sus pruebas; su factor, no** (medido: el mismo con y sin dilatación; en plasticidad perfecta la carga de colapso no depende de una deformación impuesta ni de tensiones autoequilibradas, los teoremas del análisis límite) | Sin código propio; EJ-THM-08 no tiene referencia |
| D14 | — : los resultados | Las tensiones, los desplazamientos y las fuerzas de las vigas ya llevan el efecto. Además, por fase, **la deformación térmica de cada punto** (la lineal, acumulada desde la referencia de D7) en el grupo `thermal` del `.h5`, y en el catálogo **«deformación térmica»** por elemento. Con el resultado: α de cada material y revestimiento, la referencia (D7), la hipótesis fuera del plano (D5) y lo que no se dilata (D9) | RF-6; regla 12 |
| D15 | — : el archivo | **La versión 27**: `ThermalProperty.expansion` y `LinerProperty.expansion` (1/°C, 0 por defecto); lee la 26. En la huella, **solo si el térmico está activado** (como la 029) | Como siempre |
| D16 | — : la ventana | **El campo α** en el diálogo de propiedades térmicas (menú Térmico) y en el de la propiedad del revestimiento (menú Soporte); la deformación térmica en Interpretar. Sin acción nueva: las dos están ya en un menú | Reglas 2 y 3 |
| D17 | — : las operaciones | Las de la 029 y la 013 que fijan esas propiedades aceptan `expansion`; la consulta da la deformación térmica | Lo mismo que la ventana |
| D18 | — : rendimiento | Con α = 0 en todo, **el mismo código y los mismos bits** que antes. Con α, un vector por punto y fase; D se calcula una vez por fase | RF-10 |
| D19 | — : los casos | **078 (THM-15)**: la columna, con ν = 0 (la ficha) y con ν = 0.3 ((1 + ν)αΔT); **079 (THM-16)**: la viga en una columna de suelo blando que se dilata igual (T6: los revestimientos piden triángulos); **080 (Timoshenko y Goodier, 247)**: el cilindro hueco con flujo estacionario, en axisimetría con w = 0 y una fila de Q8, sus tolerancias de un prototipo de una dimensión ajeno al programa, escrito antes de medir | Reglas 1 y 9; 078 y 079 son exactos por construcción (campo de deformación uniforme) |
| D20 | — : identidades en la suite | Sin α, los mismos bits; el bloque coaccionado y la columna libre (plano y axisimetría); el mismo predictor ley a ley, y su fallo en las negadas; el bloque enfriado hasta el vértice de Mohr-Coulomb y de Hoek-Brown, en la referencia y en Rust; la viga coaccionada y la libre; el anillo en deformación plana frente a (247), con la convergencia medida; el elemento que entra sin deformación térmica; los incrementos cortados y automáticos con el mismo final elástico; el SSR que se mueve; la fase dinámica o acoplada negada | Reglas 1, 7 y 8 |
| D21 | Partes | **A, v0.0.134**, el motor (`solve_stage`, las vigas, la traducción por punto, `docs/motor/termico.md`); **B, v0.0.135**, el modelo, el archivo 27, la traducción de la temperatura a deformación, el `.h5`, el catálogo, las operaciones y el informe; **C, v0.0.136**, la ventana; **D, v0.0.137**, los casos y el cierre | — |
| D22 | Fuera | Lo de 033, 034 y 035; α anisótropo; el gradiente de temperatura a través del canto de una viga; la dilatación de geosintéticos, bulones, juntas, elementos infinitos y enlaces; las leyes de rigidez dependiente de la tensión; la deformación térmica en una fase dinámica o acoplada; la presurización térmica del agua; el levantamiento por helada; EJ-THM-06 (ejemplo de Hoek-Brown sin cierre, con 1000 años de transitorio) y EJ-THM-08 (sin referencia; pide geosintético y clima) | Sin fuente, sin caso, o de otro borrador |

## Depende de

- 002, 008, 009, 012, 013 (motor, leyes, SSR, fases, vigas), 022–025 (las leyes admitidas) y **029**
  (el calor): todas cerradas.
- El núcleo `ogr_core` v0.2.26, sin cambios. **Nada que pedir a OGR-Core.**

## Contexto y objetivo

La 029 calcula la temperatura y la deja a un lado. Esta spec la lleva al análisis tensional: un cambio
de temperatura dilata el terreno y los soportes, y donde algo lo impide aparecen tensiones (JCZ §7.8:
«thermally induced stresses are not caused by temperature changes per se, but rather by the combination
of a change in temperature and a mechanical restraint»). El acoplamiento es en un sentido: la
deformación no cambia la temperatura (JCZ, ibídem). Es el `TER-MEC` del índice de casos (THM-15,
THM-16, EJ-THM-06, EJ-THM-08).

## Usuarios / actores

- **Ingeniero de almacenamientos, conducciones y obras con calor**, que necesita las tensiones que
  produce un calentamiento en un modelo elastoplástico por fases.
- **Ingeniero de estructuras de sostenimiento**, que quiere los esfuerzos de un revestimiento que se
  calienta o se enfría.
- **El SSR de la 009**, con las temperaturas de su fase.

## Historias de usuario

- H1: Como ingeniero quiero dar a cada material y a cada revestimiento su coeficiente de dilatación y
  que el campo de temperaturas de cada fase deforme el modelo.
- H2: Como ingeniero quiero ver con el resultado desde qué temperatura se mide la dilatación, la
  hipótesis fuera del plano y qué elementos no se dilatan.
- H3: Como investigadora quiero comprobar la columna, la viga y el cilindro hueco contra su solución,
  con la malla fijada.

## Requisitos funcionales (EARS)

**La deformación térmica**

- RF-1: CUANDO el análisis térmico está activado y un material tiene α ≠ 0, EL SISTEMA añade a cada
  fase la deformación térmica αΔT de sus puntos, con la componente fuera del plano en deformación
  plana y la circunferencial en axisimetría (D3, D5, D6).
- RF-2: EL SISTEMA mide ΔT desde la temperatura del final de la primera fase, fase a fase, y un
  elemento que entra nace sin deformación térmica (D7).
- RF-3: CUANDO un revestimiento tiene α ≠ 0, EL SISTEMA alarga sus vigas (1 + ν)αΔT en cada
  componente (D9).
- RF-4: SI un material con α ≠ 0 tiene una ley de rigidez dependiente de la tensión, o una fase
  dinámica o acoplada con el agua tiene deformación térmica, ENTONCES EL SISTEMA no calcula y lo dice
  con el material o la fase (D4, D11).
- RF-5: EL SISTEMA aplica en el SSR de una fase su deformación térmica (D13).

**Resultados**

- RF-6: EL SISTEMA da la deformación térmica de cada punto y de cada elemento, y con el resultado α de
  cada material y revestimiento, la referencia, la hipótesis fuera del plano y lo que no se dilata
  (D14).

**Motor y reglas transversales**

- RF-7: La deformación térmica entra al motor como deformación inicial por punto, en totales y con
  tracción positiva; el motor no sabe de temperaturas (reglas 10 y 11; D3, D8).
- RF-8: Cada ley admitida pasa el test del mismo predictor en un punto antes de usarse (regla 8; D4).
- RF-9: α lleva su test que mueve el número en el sólido, en la viga y en el SSR (regla 7); sus
  textos pasan por `tr()` y sus campos están en diálogos de un menú (reglas 2 y 3; D16).
- RF-10: Un modelo sin α da los mismos bits que antes, y la misma huella (D18).

## Validación numérica

Las tolerancias de 080, de `comprobaciones/cilindro_hueco.txt`: el error que esa malla pone sin el
programa, con margen. 078 y 079 son exactos por construcción (la deformación térmica es uniforme y el
desplazamiento, lineal: todo elemento lo reproduce). **No se mueven por ninguna medida.**

| Caso | Ficha | Referencia | Qué se compara |
|---|---|---|---|
| 078 | `VER-THM-15` | ZT (4.28) y T&G §135 (b): la columna libre | El cambio del desplazamiento vertical a lo largo de la columna en las fases 2 y 3: A, ν = 0, αΔT·y (la ficha); B, ν = 0.3, (1 + ν)αΔT·y |
| 079 | `VER-THM-16` | ZT (4.28) en la tira; la viga libre | El desplazamiento vertical a lo largo de la viga en la fase 2: αΔT·y con ν = 0 |
| 080 | — | Timoshenko y Goodier, ecs. (247) y (c)–(f) | El cilindro hueco con T_i dentro y 0 fuera, en deformación plana (w = 0): u en los nudos y σ_r, σ_θ, σ_z en los puntos de integración |

**Identidades en la suite** (D20): con α = 0, los mismos bits; el bloque coaccionado,
σ = −EαΔT/(1 − 2ν), y la columna libre, (1 + ν)αΔT, en deformación plana y en axisimetría; el mismo
predictor en cada ley admitida, y su fallo en Duncan-Chang; el bloque enfriado hasta el vértice de
Mohr-Coulomb (c cot φ) y de Hoek-Brown (s σ_ci/m_b) en la referencia y en Rust; la viga coaccionada
(N = −E′A(1 + ν)αΔT) y la libre; el anillo en deformación plana frente a (247) con la convergencia
medida; el elemento que entra sin deformación térmica; los incrementos cortados y los automáticos con el
mismo final elástico; el SSR que se mueve con α; las fases dinámica y acoplada negadas.

## Requisitos no funcionales

- Sin α, ni una operación más en el bucle de las fases (D18).
- Nada se pide al núcleo; `rust/` no cambia; Slip2D no cambia.

## Casos límite

- Temperatura uniforme que cambia en un modelo libre: se dilata sin tensión (sin carga: la fase se
  resuelve igual, porque la deformación térmica es su carga).
- Elemento activo en la fase 1 y excavado después; elemento que entra con otra temperatura; material
  que cambia de α entre fases (D7).
- Revestimiento instalado después de calentar: nace sin deformación térmica.
- Material con α ≠ 0 y ley negada que no está activo en ninguna fase con deformación térmica: no se
  niega (solo lo que actúa).
- Una fase sin temperatura en un punto activo (el calor no la resolvió: un transitorio parado): la
  fase no se calcula con deformación térmica, y se dice.

## Fuera de alcance

D22. El cambio de fase y las propiedades térmicas que dependen del agua y del hielo son la 033; el agua
y el calor, la 034; los contornos especiales y la temperatura estática, la 035.

## Criterios de finalización

- [x] D1–D22 aprobadas por la propietaria (2026-12-15)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva
- [x] Cada ley admitida, con su test del mismo predictor (regla 8)
- [x] Los casos 078–080 dentro de tolerancia, con su malla y su elemento fijados (regla 9)
- [x] Las identidades de la tabla, en verde y con dientes
- [x] Todo texto nuevo con traducción española y todo campo nuevo en un diálogo de un menú
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»; los borradores 033–035 en su sitio

## Los RF, uno a uno (2026-12-15)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: αΔT por punto, con la componente fuera del plano y la circunferencial, en T3, T6, Q4 y Q8 | `engine/reference/thermal_strain.py`, `solve_stage`; `test_thermal_strain_v0134::TestTheClampedBlockAndTheFreeColumn`; `test_thermal_strain_model_v0135::TestTheColumn`, `TestTheRing`; casos 078 y 080 |
| RF-2 | Hecho: desde el final de la primera fase; el elemento que entra nace sin deformación térmica; el α del material de cada fase | `model/thermal.with_strains`; `TestTheTranslation` (las dos), `TestTheStages` |
| RF-3 | Hecho: la viga, (1 + ν)αΔT en cada componente | `beam.update`; `TestTheBeams`; `TestRuleSeven::test_a_liner_expands`; caso 079 |
| RF-4 | Hecho: Duncan-Chang, Cam-Clay y Hardening Soil, el endurecimiento sin iniciar, la fase dinámica o acoplada, negados con su material o su fase | `thermal_strain.refusal`; `TestTheSamePredictor`, `test_a_dynamic_stage_refuses_it`; `TestTheRefusals` |
| RF-5 | Hecho: las pruebas del SSR toman la deformación térmica de su fase (su desplazamiento se mueve; su factor, no: D13) | `TestRuleSeven::test_the_strength_reduction_moves` |
| RF-6 | Hecho: `strain` en el `.h5`, la magnitud por elemento, la consulta, el informe y los valores que deciden | `results/thermal.py`, `translate.thermal_values`, `report/info.py`; `TestTheResults`; `test_gui_thermal_strain_v0136::TestTheInterpretation` |
| RF-7 | Hecho: totales por punto en `Stage.thermal_strains`, tracción positiva; el motor resta la fase anterior | `engine/model.py`, `analysis._thermal_increments`; `TestTheStages`; `test_engine_input_v002` (la regla) |
| RF-8 | Hecho: el mismo predictor en las ocho leyes admitidas, y su fallo en Duncan-Chang | `TestTheSamePredictor` |
| RF-9 | Hecho: α mueve el número en el terreno, en la viga y en el SSR; sus campos en Térmico > Propiedades térmicas y Soporte > Propiedades de revestimiento, en español | `TestTheColumn::test_the_expansion_moves_the_number`, `TestRuleSeven`; `test_gui_thermal_strain_v0136` |
| RF-10 | Hecho: sin α, los mismos bits y la huella de la v0.0.133 | `test_nothing_happens_without_it`, `test_without_an_expansion_nothing_changes`, `test_the_fingerprint_of_before`; la suite entera |

Las referencias T00 y T12 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); M25, de la carpeta B. El
borrador de alcance (2026-11-23), con sus quince dudas, queda en el historial de este archivo y, en lo
que no es de esta spec, en los borradores 033 a 035.
