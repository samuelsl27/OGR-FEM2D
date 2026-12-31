# Spec 017 — Flujo FEM estacionario

> **Cerrada el 2026-12-09 por la propietaria**, que aprobó D1–D19 con D13 precisada (`flow_run` da el
> resumen sin escribir el `.h5`) y la medida del caso 040 por las reacciones de la cara de aguas
> arriba. La fijación del núcleo, en `ogr-core` v0.2.24 desde la v0.0.68 (la filtración
> axisimétrica), con el 039 medido en la suite; subida y con la CI en verde (`077048b`).
>
> **Hecha el 2026-12-08 (v0.0.63 a v0.0.67).** El 039 (GW-15),
> medido con la axisimetría de OGR Core 0.2.24 (su árbol): pared +0.15 %, caudal +0.64 %; falta fijar
> la etiqueta v0.2.24 (v0.0.67, T16). Los casos 038
> (GW-03: la altura al 0.13 % y 0.25 % de H, el caudal a +0.56 %) y 040 (Charnyi: +2.66 %) en la
> suite; el 041 (SLP-36), una comparación: SSR 1.145 frente al 1.138 de Duncan y Wright; el 039
> (GW-15) espera la axisimetría del núcleo (`pedido_ogr_core_flujo.md`, con el hallazgo de las líneas
> de corriente). Lo encontrado (CHANGELOG_v0.0.63 a v0.0.66): `TI-GRAV` con un material de flujo
> saturado, se niega; las líneas de corriente del núcleo dependen de la escala de la velocidad; el
> aviso de D12 solo en el terreno; D13 precisada (`flow_run` sin `.h5`); la sección no conservativa
> con la superficie libre y el balance sin la cara de rezume (corregido).
>
> **Revisada el 2026-12-08.** Las cuatro decisiones de fondo las eligió la propietaria ese mismo
> día entre las opciones propuestas: **la axisimetría del flujo se pide a OGR-Core** (D2,
> `pedido_ogr_core_flujo.md`); **la permeabilidad no saturada k(ψ) del núcleo entra, solo para el
> flujo estacionario con superficie libre** (D4); **GW-03 se valida con su solución exacta por
> transformación conforme** (D15, `comprobaciones/presa_confinada.py`); **la casilla de cara de
> rezume sobre un caudal va desmarcada por defecto, la del núcleo**, y se dice con el resultado
> (D3). El resto (D1, D5–D14, D16–D19) sale de ellas, del código y de las fuentes, y va con este
> documento para su OK. El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D19):
> **v0.0.63** (A, el flujo sobre la malla y sus presiones en el análisis), **v0.0.64** (B, los
> resultados, las consultas, las operaciones, la apertura de Slip2D y el informe), **v0.0.65** (C,
> la ventana) y **v0.0.66** (D, los casos 038 a 041 y el cierre). Lo que sigue a la revisión es el
> borrador de alcance; donde no coincida, mandan las decisiones.

## Revisión del 2026-12-08

### Lo que hay hoy en el código (v0.0.62)

- **El motor ya recibe una presión por punto de integración y por fase** (`Stage.pore_pressures`,
  spec 010, D1): σ = σ′ − p m, la fuerza f_int(p m) se monta una vez por fase en Python y el SSR la
  mantiene fija en todas sus pruebas (010, D13). **El flujo no necesita tocar el motor ni `rust/`**:
  cambia el origen de p, no su uso (lo que decía el borrador). Con agua, el peso es total y la
  presión entra por f_int(p m) (Zienkiewicz y Taylor 2000, ecs. 4.44–4.46): **la fuerza de
  filtración ya está dentro**, y la duda 7 queda resuelta por la formulación de la 010 (D6).
- **El preproceso del agua** (`model/water.py`, 010) da por fase la presión de cada punto con las
  reglas del núcleo (`ogr_core.hydraulic.water_rules`), el peso de cada punto (saturado bajo el
  nivel freático) y el agua embalsada como cargas de lado; `translate.to_engine` lo llama por fase.
  El método del material (`Material.pore_pressure`) tiene cinco valores; **el de elementos finitos
  falta** (el comentario de `model.py` lo deja «para la fase 4»; el núcleo ya tiene el valor `fem`,
  `PorePressureType.FEM_SEEPAGE`).
- **Las condiciones** (`model/conditions.py`) van por tramo o por vértice, con un valor por fase, y se
  llevan a los nudos de la malla con `Context.segments_of_span`, `segment_nodes` y `nodes_of`
  (las copias de una junta incluidas): el mismo camino sirve para las condiciones del flujo.
- **La malla** (`model.StoredMesh`) es T3 o T6, con las copias de los nudos de las juntas (015) y los
  nudos propios de los revestimientos de una interfaz (016). **No es un `ogr_core.fem.Mesh`**.
- **Las unidades del modelo son fijas**: m, kN, kPa y kN/m³ (004, D5). La permeabilidad irá en m/s y
  el caudal en m³/s por metro: **no hay conversión** (el requisito no funcional del borrador sobre
  MPa no aplica).
- **El `.h5`** se organiza por fases con grupos opcionales; la presión de cada punto se guarda desde
  la 010 (`pore_pressure`). El archivo del modelo va por la **versión 11** (016).
- **La apertura de un `.ogr` de Slip2D** dice que no trae el método de elementos finitos de sus
  materiales, ni la malla de filtración ni sus resultados (`fem.import.fea_method`,
  `fem.import.water`).

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- `ogr_core.fem.seepage`: `SeepageSolver` (saturado y lineal, T3, tensor de permeabilidad por
  material, Dirichlet por eliminación) y `UnsaturatedSeepageSolver` (Picard con relajación y el
  rescate de Anderson y de continuación; cara de rezume por conmutación nodal, Neuman 1973 y Bathe y
  Khoshgoftaar 1979; tolerancia 1e-4, 200 iteraciones, relajación 0.5 y un tope de conmutaciones
  max(25, ⌈10/w⌉)). **Trabajan sobre un `ogr_core.fem.Mesh` de T3** que puede construir quien llama
  (`Node`, `Element` con su material, `target_size`, que fija la banda de la cara de rezume).
  `SeepageResult` da altura total, altura de presión y presión por nudo, velocidad y gradiente por
  elemento, reacciones en los nudos de altura fija (positivas, agua que entra), nudos de la cara de
  rezume, iteraciones, convergencia y notas. La bandera `seepage_face` de un `NodeBC` de caudal mete
  ese nudo en la conmutación: si su presión pasa de cero se sujeta a P = 0 y su caudal se pierde.
- `ogr_core.hydraulic.HydraulicProperties` y `permeability_models`: Ks, K2/K1, el ángulo de K1 y los
  modelos k(ψ) constante (por defecto), *Simple* (convención de OGR sin fuente publicada, D190 del
  núcleo), Brooks y Corey (1964), Fredlund y Xing (1994), Gardner (1958), van Genuchten (1980) y una
  tabla del usuario, con un suelo `kr_min`.
- `ogr_core.fem.streamlines`: líneas de corriente exactas sobre T3 (velocidad constante por
  elemento). `SeepageSolver.flux_through_segment`: una sección **recta** muestreada en 200 puntos.
- **Lo que no tiene, visto**: axisimetría (D2); T6 (no hace falta, D1); infiltración vertical,
  altura que varía linealmente y presión intersticial impuesta (ningún caso las pide, D17).
- **OGR Slip2D** guarda sus condiciones de filtración **por nudo de su propia malla**
  (`Project.seepage_bcs`): no se pueden llevar a otra malla (D14).

### Las fuentes

`Referencias/Bibliografia` sigue sin ninguna fuente del agua. Por eso **los tres casos de
validación se apoyan en soluciones deducidas aquí**, cada una en su script de `comprobaciones/` y
comprobada de forma independiente:

| Caso | Solución | Dónde |
|---|---|---|
| GW-03 | **Transformación conforme** del rectángulo al semiplano (sn de Jacobi, DLMF §22.18(ii)) y del semiplano a un rectángulo de potencial (la inversa de sn, la integral elíptica de primera especie, DLMF 19.2.4 y 22.15.11). Da h(x, y) y el caudal, Q/k = H K′(κ)/(2K(κ)) = 2.3439 m. **Comprobada** contra unas diferencias finitas de 1/16 m: 0.116 % de H, el error de la rejilla en los dos puntos singulares. h(20, −10) = 1.3049 m (el programa de referencia da 1.288 con 492 T3, P08; la ficha lee ≈ 1.29 en la figura) | `presa_confinada.py` |
| GW-15 | **Thiem**: Darcy y continuidad en un cilindro, Q = 2πr b k dh/dr, integrado: h(r) = H − Q/(2πkb) ln(re/r) (Thiem 1906, la que la ficha cita de Davis y DeWiest 1966) | `pozo_y_dique.py` |
| Dique rectangular | **Charnyi**: Q L = −k ∫∫ ∂h/∂x dx dy por franjas horizontales, con h = y en la superficie libre y en la cara de rezume: Q = k(H1² − H2²)/(2L), exacto (Charnyi 1951, el resultado que cita el núcleo) | `pozo_y_dique.py` |

DLMF (NIST Digital Library of Mathematical Functions) es de acceso abierto y se cita por su
sección. **Siguen sin conseguirse**: Rushton y Redshaw (1979), Davis y DeWiest (1966), Harr (1990),
Raudkivi y Callander (1976), Vedernikov (1934), Streeter (1948), Duncan y Wright (2005), y las de las
funciones k(ψ) (las del núcleo, con su cita). Ninguna bloquea con las decisiones de abajo.

### Las fichas releídas

- **GW-03** (P08): el programa de referencia da 1.288 m en la base de la vertical 2-2, 4.156 y
  0.125 m en el fondo en x = 0 y 40, y 14.156 m de altura de presión máxima; la solución conforme da
  1.3049, 4.1318, 0.0754 y 14.13 m (diferencias del 1–2 % de H, las de 492 T3 en los puntos
  singulares). Las curvas de Rushton y Redshaw solo se leen en una figura: van al lado, sin criterio.
- **GW-15** (P17): la reproducción, con malla muy fina junto al pozo, da Thiem a 0.02 %; los caudales
  **por radián**; una infiltración negativa en la pared con la casilla de cara de rezume desmarcada.
- **GW-16** (P18): **la casilla de cara de rezume, marcada por defecto en la referencia, anuló el
  bombeo** (toda la pared a P = 0). Sin ella, Dupuit a menos del 3.3 %. Es la duda 11 de S06.
- **GW-04**: referencia aproximada (la parábola de Kozeny con el punto a 0.3 L), una errata probable
  en la fórmula impresa (1.85 m frente a 0.484), k(ψ) sin documentar y la referencia del programa un
  18 % por debajo en y1. **No cierra** (D15).
- **SLP-36** (= SLP-110): FS de Duncan y Wright (2005), 1.138, con presiones de una red de flujo;
  k, k(ψ) y las condiciones del flujo sin documentar. El SSR de la referencia da 1.12.

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 1, RF-10: las mallas | **Una sola malla**: el flujo de cada fase se resuelve **sobre los elementos activos de la malla de la fase**, con el solver del núcleo. Un T3 va tal cual; **un T6 se parte en cuatro T3** por sus nudos intermedios (el triángulo de las tres medianas y los tres de las esquinas): la altura se calcula en todos los nudos del T6. La presión de cada punto de integración es la del sub-triángulo que lo contiene (lineal), y no se interpola entre mallas. **Las copias** de un nudo partido por una junta son un solo nudo del flujo (la junta no corta el agua: `JUNTA-HID`, fuera, D17); los nudos propios de un revestimiento y los elementos infinitos no entran. El `ogr_core.fem.Mesh` lo construye este programa (`model/flow.py`), con `target_size` = la media de los lados de sus triángulos | Sin malla nueva, sin interpolar entre mallas y sin pedir T6 al núcleo: el T6 partido es exactamente un T3 de lado h/2. Regla 9: cada caso fija su malla y su elemento |
| D2 | Duda 2, RF-5: axisimetría | (Elegido por la propietaria.) **Se pide a OGR-Core** (`pedido_ogr_core_flujo.md`): la matriz de conductividad de cada T3 pesada con r (exacta con el gradiente constante: r̄ A ∇Nᵀ K ∇N), la infiltración repartida con r, el caudal de una sección pesado con r, **todo por radián**. Este programa da los caudales **totales** (× 2π, el convenio de las cargas puntuales en axisimetría, 002, D2), en un único sitio, y lo dice con el resultado. **Hasta que llegue la etiqueta, el flujo en axisimetría se niega** con su motivo; GW-15 (caso 039) espera, y el resto de la spec no | Lo genérico del solver es del núcleo (AGENTS.md); el cambio es pequeño y no toca a Slip2D |
| D3 | Duda 3, RF-4: la cara de rezume sobre un caudal | (Elegido por la propietaria.) **La casilla, desmarcada por defecto** (la del núcleo), en las condiciones de caudal en un nudo y de infiltración en un tramo. **Qué hace**: el nudo entra en la conmutación de la cara de rezume del núcleo, de modo que **su altura no puede pasar de su cota**: si su presión sale positiva, se sujeta a P = 0 y su caudal deja de imponerse (como `elevCheck` en la referencia, M24 §13). Las condiciones con la casilla marcada y los nudos que acabaron sujetos se dicen con el resultado (regla 12) | El caudal impuesto es lo que dice la solución de GW-15 y GW-16; la referencia, con su defecto, anuló un bombeo (P18) |
| D4 | Duda 4: superficie libre y k(ψ) | (Elegido por la propietaria.) **Los modelos k(ψ) del núcleo entran, solo para el flujo estacionario**: constante (por defecto, el del núcleo), Brooks y Corey, Fredlund y Xing, Gardner, van Genuchten y la tabla del usuario, con el suelo `kr_min`, como parte de la propiedad hidráulica del material. **El *Simple* no** (el núcleo lo declara convención sin fuente; «los modelos sin publicación original no entran»). Con k(ψ) constante la zona sobre la freática conduce entera, y eso se dice con el resultado. La retención, el almacenamiento y el transitorio, en la 018. La superficie libre se valida con **la identidad de Charnyi** (caso 040) | La superficie libre de las presas y de SLP-36 la necesita, y el solver ya la tiene |
| D5 | RF-2, H1: las condiciones del flujo | **Un objeto nuevo, `FlowCondition`**, por tramo o por vértice de cualquier contorno, con un valor por fase (None: no actúa en esa fase): **altura total** (m), **altura de presión** (m), **presión nula**, **caudal** en un vértice (m³/s por metro; total del anillo en axisimetría), **infiltración** normal en un tramo (m/s, positiva hacia dentro) y **desconocida** (cara de rezume, P = 0 o Q = 0). La casilla de D3 en el caudal y la infiltración. **En cada nudo** (como las condiciones de la 004): el vértice manda sobre el tramo; una altura (total, de presión o nula) manda sobre la desconocida y sobre un caudal; dos alturas distintas en un nudo, error que nombra las dos. Un contorno sin condición es **impermeable**, y el resultado lo dice (regla 12). Como se guardan sobre la geometría, **sobreviven a un nuevo mallado** (H1) | Lo de la referencia (M24 §13) con el convenio de la 004 |
| D6 | Duda 7, duda 8, RF-10, RF-11: el agua en el análisis | **Un método más del material, `fem`** (el valor del núcleo). Sus puntos toman la presión del flujo de la fase, **sin succión** (u = máx(p, 0); los puntos cortados se cuentan y se dicen, como la 010, D10: la tensión efectiva no saturada es de la 018). **El peso saturado** de un material de flujo que lo pide va donde p > 0. Todo lo demás, **como la 010**: el mismo convenio (p positiva en compresión, σ = σ′ − p m, la conversión en un único sitio), el peso total y la fuerza f_int(p m), que **ya lleva la fuerza de filtración**. Se comprueba con **una columna con flujo vertical** (identidad: σ′v = γ′z ∓ i γw z, del equilibrio) y con **el flujo sin gradiente = el nivel freático horizontal** de la 010 (las mismas p y el mismo factor) | Una sola formulación (RF-11), la que ya está validada |
| D7 | Duda 10, RF-12: flujo y fases | **El flujo se resuelve en cada fase** sobre su malla activa, con sus condiciones y los materiales de la fase (012, D3); una fase con los mismos datos que la anterior **no se resuelve otra vez**. Cada fase es un estado estacionario independiente. Una región excavada sale del dominio del flujo, y el contorno que deja es impermeable salvo que una condición diga otra cosa. **En el SSR, las presiones quedan fijas** (009, RF-7; 010, D13): el flujo no se resuelve en cada prueba. El flujo se resuelve solo en las fases en que algún material activo usa el método `fem` | El convenio de las fases de la 012 y el estacionario |
| D8 | RF-1: las propiedades hidráulicas | Cada material lleva su **propiedad hidráulica** (`Material.hydraulic`, o None): Ks (m/s), K2/K1 (1 por defecto), el ángulo de K1 (0°) y su modelo k(ψ) con sus parámetros. **Todo material activo de una fase con flujo necesita su Ks**, aunque su método no sea `fem` (el agua lo cruza): si falta, el cálculo se niega y nombra el material (sin el defecto silencioso del núcleo) | Regla 12: un defecto que cambia el resultado no se pone a escondidas |
| D9 | Duda 9, RF-6, RF-15: el solver | Los **valores por defecto del núcleo**: tolerancia 1e-4 m, 200 iteraciones, relajación 0.5 y el tope de conmutaciones del núcleo; editables en los ajustes del flujo (`FlowSettings`) y **con el resultado** (regla 12). El γw es el del agua del modelo (010). Siempre `UnsaturatedSeepageSolver` (con k(ψ) constante y sin cara de rezume da el lineal en una iteración). **Si una fase no converge**, se calcula con sus presiones y el resultado lo dice, con las iteraciones, la tolerancia, el camino del rescate y los nudos sin asentar (RF-6); el informe y la ventana de cálculo lo muestran | Los del núcleo están medidos en Slip2D (D266, D267, D279); los de la referencia (1e-6, 500) no tienen fuente |
| D10 | RF-7, RF-8, RF-9, H2: los resultados | Por fase, en el `.h5` (ADR-0003), un grupo `flow`: la altura total por nudo, los triángulos del flujo, la velocidad, el gradiente y la permeabilidad (con kr) por triángulo, los nudos de la cara de rezume y lo del solver (convergencia, iteraciones, rescate, succión cortada). En el catálogo: **altura total, altura de presión y presión** (por nudo), **velocidad de descarga** (x, y, módulo), **gradiente** y **permeabilidad** (por triángulo). La **freática** (la isolínea de p = 0) y los **nudos de la cara de rezume** en la interpretación. **El caudal por una sección**: una polilínea cortada por los triángulos del flujo, Σ (v·n) por tramo (exacto con la velocidad constante por triángulo); con signo, positivo hacia la izquierda de la polilínea recorrida. **El balance**: las entradas y salidas por los nudos de altura fija más los caudales impuestos, y su diferencia. **Las líneas de flujo**, desde un punto o desde varios (`ogr_core.fem.streamlines`) | Lo que pide H2 sin rodear al núcleo: la sección del núcleo es recta y muestreada; la de aquí, una polilínea exacta sobre los resultados de este programa |
| D11 | Duda 11: dónde va cada cosa | El **modelo** (`.ogrfem2d`, **versión 12**, que lee la 11) guarda las condiciones del flujo, las propiedades hidráulicas, los ajustes del flujo y **las secciones de descarga** (polilíneas del usuario, fuera de la malla, como las áreas del SSR). Los **resultados del flujo**, en el `.h5` (D10). La malla del flujo no se guarda: es la del modelo | ADR-0003 |
| D12 | RF-13: agua embalsada y altura impuesta | **Independientes, como la referencia** (M24 §20): el agua sobre el terreno es la de los niveles freáticos (010, D4); una altura total no la crea. **El aviso**: si una condición de altura total pone el agua sobre un tramo del contorno exterior por encima de su cota (H > y) y ningún nivel freático embalsa allí a esa altura, el resultado lo dice (el agua no carga el terreno) | No duplicar el agua; el aviso evita el olvido |
| D13 | RF-15, regla 3: la interfaz | El menú *Agua*: **condiciones del flujo** (herramienta sobre tramos y vértices, con su diálogo: tipo, valor por fase, casilla), **secciones de descarga** (dibujar y borrar), **ajustes del flujo**, **calcular solo el flujo**; el método `fem` y la propiedad hidráulica en el diálogo de propiedades hidráulicas. En la interpretación: las magnitudes del flujo, la freática, los nudos de la cara de rezume, las líneas de flujo, el caudal de las secciones y el balance. **Calcular solo el flujo**: escribe el `.h5` con el flujo de cada fase y sin análisis tensional, y la interpretación lo dice. *Precisado en la T8 (CHANGELOG_v0.0.64), para el OK de la propietaria*: un `.h5` sin análisis tensional rompería lo que todos los lectores dan por hecho de una fase; `flow_run` resuelve el flujo de cada fase y da su resumen (convergencia, alturas, balance, cara de rezume, caudal de las secciones) sin escribir nada, y los campos del flujo se dibujan desde el cálculo, que siempre lo resuelve antes | Lo de la referencia (P08, P17, M24 §13–18) |
| D14 | La apertura de Slip2D | Trae el método `fem` de los materiales y su **propiedad hidráulica** (Ks, K2/K1, ángulo y modelo k(ψ)); un material con *Simple* llega con k(ψ) constante, dicho. **No trae** sus condiciones de filtración (van por nudo de su malla) ni sus resultados, y lo dice | Lo que se puede llevar sin inventar |
| D15 | Validación | (GW-03, elegido por la propietaria.) **Caso 038, GW-03** (validación, analítica, `presa_confinada.py`): h en la horizontal 1-1 y la vertical 2-2 y el caudal; las curvas de Rushton y Redshaw de la figura, al lado sin criterio. **Caso 039, GW-15** (validación, Thiem; **espera al núcleo**, D2): h(r) y el caudal por una sección. **Caso 040, el dique de Charnyi** (validación, identidad): el caudal frente a k(H1² − H2²)/(2L) con una k(ψ) de Gardner afilada (la del test del núcleo). **Caso 041, SLP-36** (comparación): el SSR con las presiones del flujo frente al FS de Duncan y Wright (1.138, con su red de flujo) y al de OGR Slip2D con el mismo flujo del núcleo; k(ψ) y las condiciones no están documentadas. **GW-04**, fuera (referencia aproximada, errata, k(ψ) sin documentar); GW-12, GW-13 y GW-16, a la 018 o a una spec posterior. Las tolerancias, escritas antes de medir (T0b); las mallas, por sus estudios (regla 9). **Identidades** (en la suite): flujo 1D confinado y campo lineal con tensor anisótropo y girado, exactos con T3 y T6 partido; capas en serie y en paralelo; balance de masa; el T6 partido = un T3 con esos triángulos; flujo sin gradiente = nivel freático; columna con flujo vertical; la cara de rezume de un dique sobre su cota de aguas abajo. **Regla 7**: cada opción de RF-15 mueve el número | Cada pieza contra algo externo; lo que no lo tiene, como comparación |
| D16 | RF-14, regla 11 | El flujo recibe nudos, triángulos, propiedades y condiciones por nudo y por lado (`model/flow.py` los arma con el núcleo); el motor tensional, presiones por punto. Ninguno sabe de contornos ni de menús. **No se toca `rust/`** | Como la 010 |
| D17 | Fuera de alcance | Lo del borrador, y además: **la permeabilidad variable en el espacio** (`PERM-VAR`, duda 12: sin referencia; un campo por capas es lo mismo que materiales por capas); la infiltración vertical, la altura que varía linealmente y la presión intersticial impuesta (ningún caso); las juntas permeables o impermeables (la junta no corta el agua, D1); el *Simple* (D4) | Ningún caso las pide o no tienen fuente |
| D18 | Casos límite | Ninguna altura en una fase con flujo: **no se calcula** y se dice (RF-3, `seepage.no_dirichlet` del núcleo); una condición en un contorno que no toca la malla activa: ignorada en esa fase y dicha; un nudo sobre el eje en axisimetría: como los demás; anisotropía extrema: la del núcleo; un punto de integración fuera de la malla del flujo: imposible (D1, la misma malla) | Lo que ya dicen 004, 010 y 012 |
| D19 | Partes y versiones | **Cuatro partes, todas en `main`**: **A, v0.0.63**, el modelo del flujo (condiciones, propiedades, ajustes, secciones, el método `fem`), el archivo (12), la huella, el flujo sobre la malla (`model/flow.py`) y sus presiones en el análisis, con sus identidades y la regla 7; **B, v0.0.64**, el `.h5`, el catálogo, las consultas (sección, balance, líneas de flujo), las operaciones, *calcular solo el flujo*, la apertura de Slip2D y el informe; **C, v0.0.65**, la ventana; **D, v0.0.66**, los casos 038, 040 y 041, el 039 si el núcleo ha llegado, y el cierre | Como la 010 |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fase 4 cierra con GW-03 y GW-15 y la identidad de Charnyi; GW-04 deja
  de ser un caso de cierre (D15).
- **La 018** recibe GW-12, GW-13 y GW-16 si la superficie libre con k(ψ) de aquí no basta, y la
  retención, el almacenamiento y la tensión efectiva no saturada, como decía.
- **S06, duda 11** (P18) queda respondida por D3.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-08: lo encontrado, en «Revisión del 2026-12-08».)*

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - `ogr_core/fem/seepage.py`: `SeepageSolver` (saturado y lineal, triángulos de 3 nudos,
        tensor de permeabilidad por material, Dirichlet por eliminación, solver disperso, problema
        singular avisado); `UnsaturatedSeepageSolver` (k(ψ) por Picard con subrelajación y un
        rescate; **cara de rezume** por conmutación nodal, con bandas de histéresis y un tope de
        conmutaciones por nudo, `DEFAULT_MAX_NODE_SWITCHES`; la superficie libre es la isolínea de
        presión nula, `free_surface_points`); `flux_through_segment` (sección de descarga
        **recta**); `default_boundary_conditions` y `solve_project_seepage`, atados al `Project`
        y a la malla del núcleo.
      - `ogr_core/fem/seepage_data.py`: `BCType` (altura total, altura de presión, presión nula,
        caudal nodal, infiltración normal por segmento, desconocida), `NodeBC` y `SegmentBC` con la
        bandera `seepage_face` (falsa por defecto), `SeepageResult`, `element_fluxes`.
      - `ogr_core/fem/mesh.py` (malla propia, solo T3: «T6 can be added later»), `fem/generator.py`
        (la malla de filtración de Slip2D), `fem/bc_targets.py` (perímetro mojado de un embalse por
        cota y lado), `fem/streamlines.py` (líneas de corriente exactas en T3).
      - `ogr_core/hydraulic/hydraulic_properties.py` y `permeability_models.py`: Ks, K2/K1 y
        ángulo; modelos k(ψ), con el constante por defecto y el *Simple*, que el propio núcleo
        declara convención de OGR sin fuente publicada (v0.1.267, D190).
      - **Lo que no tiene, visto**: axisimetría (no aparece en el flujo); T6; infiltración vertical;
        presión intersticial impuesta; altura total que varía linealmente a lo largo de un contorno
        (la spec 005 de Slip2D la dejó fuera); sección de descarga poligonal (P17).
      - Evidencia del solver (cuenta como evidencia del solver, no de su uso aquí): en Slip2D,
        `tests/test_seepage_v126.py` (flujo 1D confinado exacto, campo lineal exacto con tensor
        anisótropo y girado, capas en serie y en paralelo, balance de masa) y
        `tests/test_streamlines_v1332.py` (flujo de punto de remanso); en OGR-Core,
        `tests/test_unsaturated_v127.py` (caudal de Charnyi en un dique rectangular al afilar
        k(ψ)), `test_picard_steep_curve_v1266.py` (presa 2 del problema 9, Bowles 1984),
        `test_rescue_face_v1356.py` y `test_face_bands_v1284.py`. El `validacion/casos/` de Slip2D
        no tiene ningún caso de filtración.
      - Aquí: `ogr_fem2d/mesh/` (mallador propio sobre `ogr_core.fem.refine`, T3 o T6, con salida
        propia, que no es un `ogr_core.fem.Mesh`), `docs/malla/entrada.md`, `docs/motor/entrada.md`.
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 003 (malla) y `004-modelo-y-proyecto` (condiciones por segmento, vértice o nudo; fases;
  propiedades hidráulicas por material; ajustes con sus defectos a la vista).
- Spec `010-presiones-hidrostaticas`: tensión efectiva por punto de integración, agua embalsada como
  carga, convenio de la presión intersticial. Esta spec cambia el origen de la presión, no su uso.
- Specs 008 y 009: leyes en tensiones efectivas y SSR con presiones fijas (009, RF-7).
- Specs `005-resultados` y `006-interfaz-y-calculo`: magnitudes del flujo, menú *Agua*, cálculo en
  subproceso.
- Spec 002: la axisimetría del motor tensional (el flujo no la tiene; duda 2).
- Spec 018, en parte: la superficie libre del núcleo necesita una función k(ψ) (duda 4).

## Contexto y objetivo

El núcleo ya resuelve el flujo estacionario por elementos finitos, validado en Slip2D, y lo usa
para dar presiones a las rebanadas. Aquí hace falta llevarlo al modelo FEM: condiciones de contorno
sobre la geometría y por fase, el flujo sobre la malla que corresponda, sus resultados (alturas,
caudales, secciones de descarga, líneas de flujo) y, sobre todo, sus presiones en el análisis
tensional y en el SSR. Lo piden `CC-H` (55 casos), `FLU-EST` (39), `CC-REZ` (29), `POST-Q` (19),
`PP-ACOP` (15, de ellos 12 de SSR), `PERM-ANISO` (3) y `PERM-VAR` (3). El plan cierra la fase con
GW-03, GW-04 y GW-15; los tres son de flujo puro.

## Usuarios / actores

- **Ingeniero de presas, taludes y excavaciones** con agua en movimiento.
- **El análisis tensional y el SSR** (009), que reciben las presiones del flujo.
- **OGR Slip2D**, que usa el mismo solver a través del núcleo y no debe notar ningún cambio.

## Historias de usuario

- H1: Como ingeniero quiero imponer alturas, presión nula, caudales y caras de rezume sobre los
  contornos dibujados, y que sobrevivan a un nuevo mallado.
- H2: Como ingeniero quiero ver alturas, presiones, gradientes y velocidades, la línea freática, el
  caudal por una sección y las líneas de flujo, para comprobar la red de flujo.
- H3: Como ingeniero quiero calcular un talud o una presa con las presiones del flujo, en tensiones
  efectivas y en el SSR, para no dibujar a mano un nivel freático que el flujo ya conoce.
- H4: Como ingeniero quiero saber con el resultado qué hizo cada condición desconocida y cada
  casilla de cara de rezume, porque en la referencia una de ellas anuló un bombeo (P18).

## Requisitos funcionales (EARS)

**Flujo**

- RF-1: EL SISTEMA resuelve el flujo estacionario con el solver del núcleo, sin copiarlo, con
  permeabilidad isótropa o anisótropa (K2/K1 y ángulo) por material.
- RF-2: EL SISTEMA admite altura total, altura de presión, presión nula, caudal nodal, infiltración
  por segmento y condición desconocida (rezume), por segmento, vértice o nudo y por fase; un
  contorno sin condición es impermeable, y eso se dice con el resultado (regla 12).
- RF-3: SI ninguna condición fija la altura, ENTONCES EL SISTEMA no calcula y lo dice (problema
  singular).
- RF-4: EL SISTEMA documenta qué hace la cara de rezume sobre una condición de caudal o de
  infiltración, y su valor por defecto se muestra con el resultado (regla 12; duda 3, S06 duda 11).
- RF-5: EN axisimetría, EL SISTEMA resuelve el flujo axisimétrico y dice si los caudales son por
  radián o totales (P17).
- RF-6: SI el flujo no converge (rezume, superficie libre, k(ψ)), ENTONCES EL SISTEMA lo dice con
  sus iteraciones, su tolerancia y los nudos sin asentar, y no pasa sus presiones al análisis
  tensional sin ese aviso.

**Resultados**

- RF-7: EL SISTEMA da altura total, altura de presión, presión intersticial, gradiente, velocidad de
  descarga y permeabilidad por elemento, la línea de presión nula y los nudos que acabaron como
  cara de rezume.
- RF-8: EL SISTEMA integra el caudal a través de una sección de descarga y da el balance de masa
  entre entradas y salidas del modelo.
- RF-9: EL SISTEMA traza líneas de flujo desde un punto o desde varios.

**Presiones del flujo en el análisis tensional**

- RF-10: CUANDO un material toma su presión del flujo, EL SISTEMA la lleva a cada punto de
  integración de la malla tensional (duda 1), con el convenio de signos único y la conversión en un
  único sitio, el mismo de la 010 (regla 10).
- RF-11: EL SISTEMA formula de un solo modo la acción del agua sobre el esqueleto en presencia de
  flujo, con fuente (duda 7), y comprueba con una identidad que no cuenta dos veces el peso del agua.
- RF-12: MIENTRAS dura un SSR, EL SISTEMA mantiene fijas las presiones del flujo (009, RF-7).
- RF-13: SI una altura total impuesta sobre el terreno y el agua embalsada de la 010 no describen el
  mismo nivel, ENTONCES EL SISTEMA lo avisa (en la referencia son independientes, M24 §20).
- RF-14: El flujo recibe nudos, elementos, propiedades y condiciones por nudo y lado; el motor
  tensional, presiones por punto. Ninguno sabe de contornos ni de menús (regla 11).

**Reglas transversales**

- RF-15: Cada opción nueva (tolerancia, iteraciones, relajación, tope de conmutaciones, cara de
  rezume, peso específico del agua, modelo k(ψ) por defecto) lleva su test que mueve el número
  (regla 7) y su valor a la vista con el resultado (regla 12); su texto pasa por `tr()` y su
  acción está en el menú *Agua* (reglas 2 y 3).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-GW-03`, flujo confinado bajo una presa | Rushton y Redshaw (1979) | Altura total en la horizontal 1-1 y en la vertical 2-2 (duda 6: las curvas pueden ser numéricas y solo se leen en una figura) |
| `VER-GW-15`, pozo en acuífero confinado, axisimétrico | Davis y DeWiest (1966) | Altura frente al radio; caudal en una sección igual al bombeo |
| `VER-GW-04`, presa con dren de pie, superficie libre | Parábola de Kozeny, en Harr (1990) y Raudkivi y Callander (1976) | x1 e y1 del dren (duda 5: referencia aproximada y fórmula del manual con errata) |
| `VER-GW-16`, pozo en acuífero libre, axisimétrico | Davis y DeWiest (1966), Dupuit | Freática frente al radio, lejos del pozo (duda 3) |
| `VER-GW-12` y `-13`, zanjas sobre capa drenante | Vedernikov (1934), en Harr (1990) | Caudal y anchura de la zona de filtración |
| `VER-GW-02`, flujo alrededor de un cilindro | Streeter (1948) | Altura total en puntos del dominio |
| `VER-GW-01`, flujo libre con recarga | Harr (1990) | Posición y cota del punto más alto de la freática |
| `VER-SLP-36` (= `-110`), `-37`, `-40`, `-114`, SSR con flujo | Duncan y Wright (2005), factores de equilibrio límite publicados | Factor crítico; el de Slip2D en el mismo modelo es una comparación independiente, no una validación |
| Flujo 1D confinado y campo lineal con tensor anisótropo | Identidad (Darcy) | Alturas y velocidades exactas a redondeo, también en axisimetría con el campo que la fuente dé por exacto |
| Dique rectangular sobre base impermeable | Charnyi, como en el núcleo (por comprobar) | El caudal tiende al de la fórmula al afilar k(ψ) |
| Flujo sin gradiente frente a nivel freático | Identidad | Mismas presiones por punto y mismo factor que con el nivel horizontal de la 010 |
| Columna con flujo vertical | Identidad de equilibrio (fuente de la duda 7) | Tensiones efectivas iguales con las dos formas de escribir la acción del agua |
| Regla 7 | — | Cada opción de RF-15 mueve el número |

Se proponen como los que la cierran **GW-03 y GW-15** (del plan), **SLP-36** para las presiones en
el SSR, y GW-04 según la duda 5. Cada caso fija su malla y su elemento con su estudio (regla 9).
GW-05, GW-09 y GW-11 solo tienen otro programa como referencia: serían comparaciones.

## Fuentes por conseguir

- `Referencias/Bibliografia` no tiene ninguna fuente de agua (`00_LEEME.md`, 2026-11-22).
- Las de la tabla: Rushton y Redshaw (1979); Davis y DeWiest (1966); Harr (1990) (las fichas de
  GW-01 y GW-04 escriben «Haar»); Raudkivi y Callander (1976) (la ficha escribe «Raukivi»);
  Vedernikov (1934); Streeter (1948); Duncan y Wright (2005); la de Charnyi que cite el núcleo.
- La formulación: Fredlund y Rahardjo (1993), que T11 §1 cita sin año; la conmutación nodal de la
  cara de rezume, Neuman (1973) y Bathe y Khoshgoftaar (1979), que cita el núcleo.
- La acción del agua sobre el esqueleto con flujo (duda 7): sin fuente localizada; el principio de
  tensión efectiva se trata en la 010.

## Requisitos no funcionales

- El flujo se calcula una vez por fase, no en cada factor del SSR ni en cada iteración tensional.
- Unidades: el núcleo trabaja en metros, kPa y m/s, con el peso del agua de sus ajustes; el modelo
  FEM puede ir en MPa. La conversión, en un único sitio.
- Slip2D sigue bit a bit: lo que se pida al núcleo no cambia su `generate_mesh` ni su solver.

## Casos límite

- Ninguna condición de altura; todo impermeable; dos condiciones en un nudo; un embalse por encima
  de la coronación; una cara de rezume que no se asienta (nudos congelados por el tope).
- Anisotropía extrema; material sin propiedades hidráulicas (el núcleo lo avisa); nudo sobre el eje.
- Región excavada en una fase (spec 012); punto de integración fuera de la malla de flujo.

## Fuera de alcance

- Retención, almacenamiento, transitorio, condiciones en el tiempo y tensión efectiva no saturada
  (spec 018); no drenado y consolidación (spec 019).
- Drenes y pozos: `DREN` solo lo pide VER-XFM-13 (XFEM, fase 7) y `POZO`, ningún caso.
- Juntas permeables (`JUNTA-HID`, ningún caso); flujo con cuadriláteros (spec 021).
- Permeabilidad función de la deformación (EJ-SEE-02, sin referencia).

## Criterios de finalización

> Marcados el 2026-12-31 (spec 039, 017-01) con la evidencia que ya había: la spec no se reabre.

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria: D1–D19, el 2026-12-09 (la cabecera)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva: uno a uno en `CHANGELOG_v0.0.66.md`, «El
      cierre»
- [x] Los casos que la cierran dentro de tolerancia, con su malla y su elemento fijados: 038, 039 (v0.0.68) y 040; el
      041, una comparación
- [x] El solver usado desde el núcleo; lo pedido a OGR-Core, en una versión etiquetada y fijada aquí: `v0.2.24`, desde
      la v0.0.68
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú: `test_gui_flow_v0065.py`
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»: v0.0.63 a v0.0.68; GW-03, GW-04, GW-15 y SLP-36

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. La malla del flujo y la tensional.** El flujo del núcleo usa su propia
  malla de T3; la tensional es la de la 003, que puede ser T6. Opciones: (a) una sola malla: el
  flujo sobre los vértices de los T6, o sobre cada T6 partido en cuatro T3, o con T6 pedido al
  núcleo; (b) dos mallas y la presión interpolada a los puntos de integración (el núcleo tiene
  `Mesh.locate` e `interpolate`); (c) otra. Cada una cambia la precisión de `PP-ACOP` y lo que fija
  un caso (regla 9).
- [NECESITA ACLARACIÓN] **2. Axisimetría y T6 en el flujo.** GW-15 y GW-16 son axisimétricos y sus
  fichas usan T6. Son genéricos, pero solo los usaría este programa: (a) pedirlos a OGR-Core; (b)
  escribirlos aquí, que contradice «aquí no se rodea»; (c) casos propios con T3 y su estudio.
- [NECESITA ACLARACIÓN] **3. S06, duda 11 (P18).** En la referencia, con la casilla de cara de
  rezume marcada (su defecto) sobre una infiltración negativa, toda la pared del pozo quedó a
  presión nula y el bombeo no se impuso; sin ella, Dupuit a ±1 % lejos del pozo. Su ayuda dice que
  la altura calculada no puede superar la cota del nudo (M24 §13). El núcleo trata un nudo con la
  bandera como desconocido (`solve_unsaturated`, `_switch_seepage_face`) y la deja falsa por
  defecto. Opciones: (a) el defecto del núcleo, mostrado; (b) el de la referencia; (c) sin defecto,
  que el usuario elija. Antes, averiguar la regla exacta de la referencia.
- [NECESITA ACLARACIÓN] **4. Superficie libre y k(ψ): la frontera con la 018.** En el núcleo la
  superficie libre sale de un flujo saturado y no saturado; con k(ψ) constante la zona de encima
  conduce entera (lo que mide su test de Charnyi). GW-04, GW-16 y GW-01 la necesitan, y sus fichas
  no dan la función. Opciones: (a) traer aquí los modelos k(ψ) del núcleo, solo para la superficie
  libre; (b) mover esos casos a la 018; (c) cerrar la superficie libre con una identidad que no
  dependa de k(ψ). En todo caso, qué modelo por defecto: el núcleo usa el constante; la referencia,
  *Simple* (P08), que el núcleo reproduce con números propios sin fuente.
- [NECESITA ACLARACIÓN] **5. GW-04 como caso de cierre.** La referencia es aproximada (parábola de
  Kozeny con el punto a 0.3 L de la ficha); la fórmula impresa en el manual da 1.85 m y no los
  0.484 m de su tabla (errata probable, según la ficha); el programa de referencia queda un 18 % por
  debajo en y1; k(ψ) no está documentada. Opciones: (a) mantenerlo, con la tolerancia fijada antes
  de medir; (b) dejarlo como comparación; (c) sustituirlo por GW-12 y GW-13 y la identidad de
  Charnyi.
- [NECESITA ACLARACIÓN] **6. Tipo de referencia de GW-03.** La ficha la da por analítica, pero el
  manual no dice si las curvas son de una red de flujo o de un cálculo numérico, y solo se leen en
  una figura. ¿`analitica` o `publicada`, y con qué tolerancia?
- [NECESITA ACLARACIÓN] **7. La acción del agua sobre el esqueleto con flujo**: peso total y presión,
  o peso sumergido y fuerzas de filtración. Tienen que dar lo mismo; falta la fuente que lo diga
  para elementos finitos y la decisión de cuál se programa.
- [NECESITA ACLARACIÓN] **8. Convenio de la presión intersticial** (regla 10; S06 duda 14): el núcleo
  da la presión positiva en compresión y el motor trabaja en tracción positiva. Lo decide la 010
  para las hidrostáticas; esta spec tiene que usar la misma conversión, no otra.
- [NECESITA ACLARACIÓN] **9. Valores por defecto del solver.** Los del núcleo (tolerancia 1e-4, 200
  iteraciones, relajación 0.5, 25 conmutaciones) y los observados en la referencia (1e-6 y 500,
  P08) son distintos. ¿Cuáles, cómo se justifican y dónde se muestran? Y las condiciones que el
  núcleo no tiene (antes de abrirla): ¿se piden solo si un caso las exige? No se vio ninguno.
- [NECESITA ACLARACIÓN] **10. Flujo y fases**: ¿se recalcula en cada fase?, ¿qué hace una región
  excavada o un material que cambia (EJ-SEE-02, -04)?, ¿«solo esta fase», como la referencia?
- [NECESITA ACLARACIÓN] **11. Dónde se guardan la malla y el resultado del flujo.** El `Project` del
  núcleo los guarda dentro del `.ogr` (`fem_mesh`, `seepage_result`); ADR-0003 manda los resultados
  al `.h5`. Se cruza con la duda 4 de la 004.
- [NECESITA ACLARACIÓN] **12. Permeabilidad variable en el espacio** (`PERM-VAR`, EJ-SEE-03 y -04):
  solo tiene otro programa o ninguna referencia. ¿Entra con una identidad (un campo por capas igual
  a materiales por capas) o queda fuera?

Las referencias P08, P17 y P18 son de la carpeta A del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`, `reproducciones/`); M24, de la
carpeta B (`modelo/M24_agua_subterranea.md`).
