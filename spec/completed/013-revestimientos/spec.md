# Spec 013 — Revestimientos

> **Cerrada el 2026-12-07 por la propietaria.** Hecha el 2026-12-07 (v0.0.45 a v0.0.48): las tareas T0 a T16, cada parte con la suite entera
> en verde. **D1–D16 aprobadas por la propietaria el 2026-12-07** (D1, D5–D8 y D13 elegidas por
> ella; el resto, con este documento), y **D17**, su decisión sobre el primero de los dos hallazgos
> de los casos (abajo). Los dos hallazgos (regla 6), dichos antes de corregir y decididos por ella el
> mismo día: el momento del caso 025 converge a −12.6 % de max|M| de Schwartz y Einstein (1980),
> como el programa de referencia (−12.7 %): **el caso valida N y la cara traccionada, y M es
> informativo**; en el arco de vigas de Euler-Bernoulli del caso 026, N y V leídos en los ejes de
> cada cuerda convergían con h: **se leen en los vértices en los ejes de la bisectriz** (D17).
>
> **Revisada el 2026-12-07; las cuatro decisiones de fondo, elegidas por la propietaria el mismo
> día** entre las opciones propuestas: **Euler-Bernoulli y Timoshenko** (D1), **plastificación
> perfecta por capas** (D6), **sección compuesta, rótulas y peso propio** dentro del alcance (D5,
> D7, D8) y **los diagramas de esfuerzos** en esta spec (D13), no en la 016. El resto (D2–D4,
> D9–D12, D14–D16) sale de ellas y de las fuentes, y lo aprobó con este documento el mismo día. El cómo,
> en `plan.md`; las tareas, en `tasks.md`. Versiones (D16): **v0.0.45** (A, el motor), **v0.0.46**
> (B, el modelo, el archivo, las operaciones y los resultados), **v0.0.47** (C, la interfaz) y
> **v0.0.48** (D, los casos 025 y 026 y el cierre). Lo que sigue a la revisión es el borrador de
> alcance; donde no coincida, mandan las decisiones.
>
> **Desde la spec 012 (D5, 2026-12-07)**: la instalación y la retirada de los objetos de esta spec
> son suyas, con el convenio de `docs/motor/fases.md` («Instalación y retirada de soportes»):
> fase de instalación y, si la admite, de retirada, editables sin borrar el objeto; retirarlo
> devuelve su fuerza como una excavación; qué pasa si su región se excava, aquí (D9). La relajación
> de la 012 retiene la fuerza de excavación (D1), no reparte la tensión de campo.

## Revisión del 2026-12-07

### Lo que hay hoy en el código (v0.0.44)

- **El motor solo tiene triángulos** (`engine/model.py`, `engine/analysis.py`,
  `engine/reference/solver.py`): dos grados por nudo, un tipo de elemento por modelo (T3 o T6),
  `n_dofs = 2 · nudos` en todo el solver. No hay ningún elemento de una dimensión ni grado de giro.
- **La frontera de las variantes es por punto de integración** (`engine/interface.py`): Rust
  integra los puntos de los triángulos y factoriza (`SparseLu`, con el patrón que se le da al
  construirlo); el bucle global, las cargas y la entrada son de Python. Rust dimensiona sus
  fuerzas con la longitud del vector de desplazamientos que recibe (`rust/src/lib.rs`, `update`) y
  con el `n_dofs` que se le pasa (`internal_forces`), así que **un vector con grados de más (los
  giros) no le cambia nada a los triángulos**, y su `SparseLu` ensambla cualquier patrón que se le
  dé.
- **Las fases ya hacen lo que necesita un soporte** (spec 012): un elemento que entra empieza sin
  tensión y sus nudos desde cero (D2); uno que sale deja de sumar en las fuerzas internas y su
  aportación pasa a ser carga (Z&T, ec. 2.13b); las piezas sin sujetar se nombran (D7). Una viga
  instalada en una fase y retirada en otra es lo mismo, con sus giros.
- **El modelo coloca cosas sobre los contornos por tramos** (`Span`: de un vértice a otro de un
  contorno, en su orden) y el mapa segmento → nudos de la malla está en `translate.Context` y
  `conditions.segment_nodes` (esquinas en orden y nudos intermedios por pieza, spec 003). Un
  revestimiento es un tramo, como una condición.
- **La interpretación ya tiene un diálogo de consulta con tabla y gráfico**
  (`gui/interpret/queries.py`) y el gráfico XY común de `ogr_ui.xy_chart` (de OGR-GUI): los
  diagramas de esfuerzos (D13) se apoyan en ellos.
- **El archivo** va por la versión 7 (012, D10); el `.h5`, con grupos opcionales por fase.

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- **El núcleo no tiene vigas**: `ogr_core/support` es de equilibrio límite (los soportes son
  fuerzas sobre una superficie de rotura). Sirve como patrón de un tipo con registro, lectura y
  escritura, no como mecánica. **No se le pide nada.**
- **OGR Slip2D** tampoco tiene un elemento estructural; sus diálogos de soporte y su gráfico de
  fuerzas a lo largo de un soporte ya están en `ogr_ui` (el gráfico XY), que se reutiliza.

### Las fuentes, leídas y comprobadas

| Fuente | Dónde | Qué da |
|---|---|---|
| **Crisfield (1991)**, vol. 1, cap. 7 | `Bibliografia/01_…`, PDF = pág. + 15 | **La viga de Kirchhoff (Euler-Bernoulli) de dos nudos**: axil constante N = EA u_l/l (7.55), giros locales θ_l = θ − α (7.57) con el giro de sólido rígido α (7.66), w cúbica (7.82), curvatura χ = (1/l)[(−1 + 3ξ)θ_l1 + (1 + 3ξ)θ_l2] (7.84), M = EIχ (7.85) y su rigidez (EI/l)[4 2; 2 4] (7.87), en pequeños desplazamientos (§7.2.1–7.2.2, §7.2.6, págs. 213–217). **Timoshenko**: el giro de la sección como variable, γ = dw/dx + θ (con su signo), χ = dθ/dx, «'GA' … factor for shear (5/6 for a rectangular section)» (§7.1.4, págs. 208–209); funciones cuadráticas con **integración de 2 puntos** («very acceptable solutions»; bloqueo por cortante solo con esbeltez muy alta, §7.1.5, pág. 210); la isoparamétrica de cualquier orden, que con funciones lineales y **un punto** es el elemento de dos nudos (§7.4.1, págs. 223–225). **La no linealidad del material**: integración en el canto con la E tangente de cada punto, «'EA'», «'EX'», «'EI'» (7.26)–(7.30), los puntos guardan sus tensiones (§7.1.2, págs. 205–206) |
| **de Souza Neto, Perić y Owen (2008)** | `Bibliografia/01_…` | La ley uniaxial elastoplástica (§6.2, Box 6.1, pág. 146; perfecta con H = 0) y el predictor elástico con retorno (§7.2.3, Box 7.1, pág. 199): la ley de cada capa |
| **Schwartz y Einstein (1980)**, informe UMTA-MA-06-0100-80-4 (dominio público) | `Bibliografia/06_…`, nuevo; PDF = pág. + 16 | **La solución de STR-07** (la de Einstein y Schwartz 1979, de los mismos autores): C* y F* con el sostenimiento en deformación plana, (2.1)–(2.2) (pág. 12); con «excavation unloading» y sin deslizamiento, T y M, (2.4a)–(2.4h) (págs. 24–25); el anillo «extensible shell … in a state of plane strain» (pág. 21). Con los datos de la ficha da C* = 1.5, F* = 450, T(0°) = 14.611 MN, T(90°) = 36.618 MN y |M| = 0.70309 MN·m (`comprobaciones/einstein_schwartz.py`): los valores de control de la ficha. **No dice qué cara tracciona un M positivo** (D2) |
| **Carranza-Torres (2004)**, nota técnica no publicada | (vía `C_teoria/T03` §2) | La sección compuesta: mismas deformación axial y curvatura en los componentes, N y M repartidos por EA y EI. **No se cita como fuente**: es equilibrio y compatibilidad de la sección (D5), que se deduce en `docs/motor/vigas.md` |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Owen y Hinton (1980/1986), que la
referencia cita para las capas (las da Crisfield, §7.1.2); Zingoni (1997), para STR-10 (la
axisimetría queda fuera, D12); Flügge (1966), que Schwartz y Einstein citan para el equilibrio del
anillo.

### Las fichas releídas

- **VER-STR-07**: el revestimiento continuo de Euler-Bernoulli en medio elástico, K = 2. Sus valores
  de control coinciden con la fuente (arriba). El 12 % de error en M del programa de referencia
  (P03) es suyo, no un valor esperado. La ficha no dice el contacto: la fuente da los dos, y el
  caso es el adherido (D4).
- **VER-STR-16**: cinco vigas sin terreno; la ficha no cita autor, y la ley de M impresa de la viga
  4 no se anula en la rótula (errata, ya anotada). El caso se calcula con la estática de cada viga
  (D15), sin la tabla de la ficha.
- **P20** (variante de STR-07): con la relajación de la 012 (retener la mitad de la fuerza de
  excavación), los esfuerzos del revestimiento son la mitad. Identidad de esta spec (D15).
- **D04** (diálogo de la referencia): cuatro tipos (viga estándar, geosintético, hormigón armado,
  cercha de cable), Timoshenko por defecto, 100 capas, pico y residual a tracción y compresión,
  peso, pretensado, holgura y propiedades por fase. Lo que entra, en D1, D5–D8.

### Decisiones

Cr91 es Crisfield (1991), vol. 1; dSN, de Souza Neto, Perić y Owen (2008); SE80, Schwartz y
Einstein (1980).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 1, RF-1, RF-9: la viga | **Euler-Bernoulli y Timoshenko, a elegir en la propiedad del revestimiento** (elegido por la propietaria). **Euler-Bernoulli**: dos nudos, axil lineal y flecha cúbica (Cr91 §7.2.6, en pequeños desplazamientos); sobre un lado de T6, **dos vigas** (de esquina a centro y de centro a esquina). **Timoshenko**: isoparamétrica con las funciones del lado (Cr91 §7.1.4 y §7.4.1, en pequeños desplazamientos): **tres nudos** sobre un lado de T6, cuadrática, con **2 puntos de Gauss**; **dos nudos** sobre un lado de T3, lineal, con **1 punto**; el cortante con κ = 5/6. **Por defecto, Euler-Bernoulli**; la formulación va con el resultado (regla 12) | Las dos tienen fuente leída. Euler-Bernoulli es la de los dos casos de la fase (STR-07 es teoría de lámina delgada, SE80; STR-16 es la estática de la viga) y la que el programa de referencia usó en P03; Timoshenko, la que usa por defecto (D04): de ahí que el defecto se diga |
| D2 | Duda 2, RF-2: signos | **Un convenio en el motor** (regla 10): N **tracción positiva**; el eje local s va **del primer nudo al último del revestimiento** (el sentido de su tramo), n es s girado +90° (a su izquierda); giros antihorarios; χ = dθ/ds; **M = EIχ, positivo cuando tracciona la cara derecha** (−n): una fibra a distancia y según n tiene σ = N/A − M y/I; **V = dM/ds**. En la interfaz, **N con compresión positiva** (la costumbre, como las tensiones; en `model/conventions.py`, el único sitio) y M y V como en el motor, con la cara traccionada dicha junto al diagrama | El de la viga de Cr91 (M = EIχ), con ejes que no dependen de la interfaz (regla 11). SE80 no dice qué cara tracciona su M; con K = 2 el anillo se ovaliza (se estrecha en horizontal), su curvatura baja en el hastial y sube en la clave, así que **en la clave tracciona la cara exterior**: el caso 025 lo comprueba con las tensiones de las fibras, no con el signo de la fórmula |
| D3 | Duda 3: unión a la malla | **Comparte los nudos de los segmentos** sobre los que va (sin junta). **Un giro por nudo**, común a todas las vigas que llegan a él (unión rígida, también entre revestimientos distintos), salvo en una rótula (D7). El motor recibe las vigas con sus nudos y **los índices de sus giros**; los grados del sistema son 2 por nudo y uno por giro, después | Lo mínimo que pide la viga; la junta entre revestimiento y terreno es de la 016. Con los giros por índice, la rótula y la unión son datos, no casos del motor |
| D4 | Duda 4: contacto en STR-07 | **Adherido** (SE80, «no-slip», 2.4a–h). El deslizante pide la interfaz (016) | Es lo que se puede modelar compartiendo nudos |
| D5 | RF-3, RF-5: la sección | **Uno o varios componentes centrados en el eje del revestimiento**, cada uno con E, ν y **espesor** (rectángulo de 1 m de ancho por metro: A = t, I = t³/12) **o A e I por metro**; en deformación plana el módulo es **E/(1 − ν²)** (SE80, 2.1–2.2: el sostenimiento en deformación plana); en Timoshenko, κGA = Σ 5/6 Gᵢ Aᵢ, G = E/(2(1 + ν)). Los componentes tienen **la misma deformación axial, la misma curvatura y el mismo cortante** (unión rígida), y el resultado da **N y M de cada uno** (elegido por la propietaria) | Equilibrio y compatibilidad de la sección: el reparto por EA y EI de Carranza-Torres (2004) sale solo, y no hace falta citar una nota no publicada. Sin término de Steiner, como ella |
| D6 | Duda 5, RF-4: plastificación | **Perfectamente plástica por capas** (elegido por la propietaria): un componente con **resistencia a tracción y a compresión** se divide en **n capas de igual espesor** (el punto medio de cada una), cada una con la ley uniaxial de dSN (Box 6.1 con H = 0 y dos límites; retorno del Box 7.1) y la deformación de la fibra ε = ε0 − y χ (Cr91 §7.1.2); N, M y su tangente salen de sumar las capas. El cortante, elástico. **Sin residual.** Por defecto **100 capas** (las de la referencia): con n capas el EI elástico es (1 − 1/n²) del exacto, y el número va con el resultado (regla 12) y con su test (regla 7). Un componente por A e I no se puede plastificar (no tiene canto). Se marca cada punto de la viga con alguna capa plástica | Cr91 recomienda Gauss o Lobatto de 5 puntos para el canto, pero con 5 puntos una sección elastoplástica se resuelve mal; las capas iguales dan exacta la sección totalmente plastificada (N y M plásticos) y su error elástico es conocido. La caída a residual no tiene caso que la pida y es un problema frágil (spec 008) |
| D7 | RF-6: rótulas y extremos | **Rótula en un vértice interior del revestimiento**: cada viga que llega a ese nudo tiene allí su propio giro (M = 0 a los dos lados). **En cada extremo, giro libre (por defecto) o impedido** (empotrado). Las traslaciones son las del terreno o de las condiciones | STR-16 (vigas 4 y 5) y los extremos de H4; la simetría de STR-07 (giro nulo en los ejes) es un giro impedido |
| D8 | RF-10: el peso | **Peso propio por componente** (γ por unidad de volumen; carga q = Σ γᵢ Aᵢ por unidad de longitud según −y), **desde la fase de instalación**, con sus fuerzas nodales consistentes (con momentos en Euler-Bernoulli) (elegido por la propietaria). Fuera: pretensado, holgura, propiedades por fase, hormigón armado, cercha de cable, geosintético | Ningún caso de la fase pide los otros; el peso es una carga de la viga como las de STR-16 |
| D9 | Duda 10, RF-7, RF-8: instalación y retirada | **Fase de instalación y, opcional, de retirada** (posterior), editables sin borrar el revestimiento. **Una viga que entra empieza sin esfuerzos y sus giros desde cero** (como un elemento de la 012, D2); **una que sale deja de sumar** en las fuerzas internas, y lo que aportaba pasa a ser carga (012, D5). **No hay retirada automática**: un revestimiento sigue instalado aunque se excave el terreno de los dos lados; si queda suelto, el error de las piezas (012, D7) lo nombra (RF-8) | Lo mismo que el motor ya hace con los triángulos; «retirada automática» no se pudo comprobar en la referencia y retirar sin decirlo cambia el resultado |
| D10 | Cargas sobre la viga | **En el motor, una carga repartida sobre una viga** (`BeamLoad`, en totales, lineal de un extremo a otro, en ejes globales), con sus fuerzas consistentes (Z&T ec. 2.15 con las funciones de la viga): la usan el peso (D8) y STR-16. En el modelo, las cargas sobre un tramo siguen yendo a los lados de los triángulos | STR-16 no tiene terreno; en un modelo con terreno la carga del tramo ya llega a los mismos nudos |
| D11 | RF-9: Python y Rust | **No se toca `rust/`**: las vigas las calcula la referencia en Python para las dos variantes (sus fuerzas, su rigidez y sus capas), y Rust sigue con los triángulos y el sistema lineal con el patrón ampliado. Las identidades, con las dos variantes, iguales a redondeo | Como el agua de la 010 (D1) y las fases de la 012 (D9): las vigas son pocas al lado de los triángulos. Si el coste lo pidiera, se mediría y se propondría la rama corta |
| D12 | Duda 7, duda 8: axisimetría | **Fuera**: el motor rechaza vigas en axisimetría (STR-10 necesita la lámina de revolución, con esfuerzo circunferencial). En deformación plana, **por metro** de túnel | Sin fuente (Zingoni no está) y sin caso de la fase |
| D13 | H1, RF-2: los resultados | Por fase y por viga: **N, V y M en sus extremos** (por equilibrio del elemento: fuerzas internas menos la carga de la propia viga) **y en sus puntos**, si cada punto **plastificó**, **N y M de cada componente** y los giros. En el `.h5`, grupos opcionales; una consulta (`liner_forces`); el informe; en la interpretación, **la tabla y los diagramas de N, V y M a lo largo del revestimiento** (elegido por la propietaria: se adelanta de la 016) | Lo que pide H1–H3; los extremos por equilibrio del elemento son exactos en una viga de Euler-Bernoulli recta con cargas consistentes |
| D14 | El modelo y el archivo | **Propiedades de revestimiento** (una tabla como la de materiales: nombre, color, formulación, componentes, capas) y **revestimientos** (propiedad, tramo, fase de instalación y de retirada, rótulas, extremos, nombre). **Versión 8** del archivo, que lee la 7 | Como los materiales y las condiciones, que ya son así |
| D15 | Los casos | **Caso 025, STR-07** (SE80, 2.4a–b), en la suite: cuarto de corona con el hueco y el revestimiento, **b = 100 a**, contorno fijo, rodillos y giro impedido en los ejes (la simetría), excavación y revestimiento en la misma fase, Euler-Bernoulli; **tolerancias escritas antes de medir: 1 % en N en cada nudo del revestimiento, 2 % del máximo de |M| en M en cada nudo**, y la cara traccionada de D2; la malla, la de su estudio de convergencia (regla 9). **Caso 026, STR-16**: las cinco vigas solas, con su estática calculada aquí (isostáticas, y la 3 por compatibilidad); Euler-Bernoulli **exacta en los nudos** (1e-9 de la mayor) en las rectas y **1 %** en el arco (poligonal), Timoshenko **1 %**, con su número de vigas por estudio. **Identidades** (en la suite): sólido rígido, equilibrio de un tramo libre, Timoshenko → Euler-Bernoulli al crecer GA, la sección por capas (N y M plásticos, el EI con 1 − 1/n²), el voladizo que agota en Mp, la compuesta (reparto por EA y EI), el revestimiento que tiende a rigidez nula es Kirsch, **P20** (la mitad de los esfuerzos con la mitad retenida), instalar y retirar sin más devuelve el estado sin él, Rust = referencia. **Regla 7**: formulación, capas, resistencias, peso, rótula y extremos mueven el número | STR-07 es analítico con fuente; STR-16, la estática que la ficha no cita. La tolerancia de M es mayor porque M es una diferencia pequeña (1 − 2a₂* + 2b₂* = 0.030) |
| D17 | Hallazgo del caso 026 (2026-12-07, decidido por la propietaria) | **En un nudo entre dos vigas de un revestimiento, N y V se leen en los ejes de la bisectriz de sus tangentes**: la fuerza sobre la sección, f = N e − V n en los ejes de cada extremo, es el mismo vector desde las dos vigas, y sus componentes sobre la tangente media son las de la sección de la poligonal en su vértice (`results/liners.at_vertices`, en las consultas, la tabla, los diagramas y el informe). En una recta no cambia nada; el motor guarda los ejes de cada viga (`BeamForces.ends`). En un extremo sin vecina, los de su viga | En los ejes de cada cuerda, N y V de un arco poligonal convergían con h (V del 026: 33.8 % con 12 vigas, 1.06 % con 384); en la bisectriz, con h² (0.83 % con 12) |
| D16 | Partes y versiones | **Cuatro partes, todas en `main`** (no tocan `rust/`): **A, v0.0.45**, el motor (vigas, giros, capas, compuesta, rótulas, peso, cargas, fases, resultados) con sus identidades; **B, v0.0.46**, el modelo, el archivo, la traducción, las operaciones, el `.h5`, las consultas y el informe; **C, v0.0.47**, la interfaz (propiedades, colocar y editar revestimientos, dibujo, tabla y diagramas); **D, v0.0.48**, los casos 025 y 026, `docs/motor/vigas.md` y el cierre | Como en la 012 |

### Consecuencias en el resto del proyecto

- **Spec 016**: se queda con la interfaz estructural, los elementos infinitos y los diagramas de
  bulones y juntas; los de revestimientos llegan aquí (D13). Su geosintético (de la 010, D14)
  necesitará un elemento de tracción: no lo da esta spec (D8).
- **Spec 014 y 015**: los giros y las vigas como elementos con índices propios (D3) son el patrón
  de sus elementos.
- `plan_de_desarrollo.md`, «Spec 013»: Euler-Bernoulli y Timoshenko, capas sin residual, sin
  retirada automática, los casos 025 y 026.
- Fichas VER-STR-07 y VER-STR-16, en su «Seguimiento» al cerrar.

## Antes de abrirla: reevaluar esta spec

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

*(Todos hechos el 2026-12-07: lo encontrado, en «Revisión del 2026-12-07».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - Aquí: `docs/motor/entrada.md` (dos grados de libertad por nudo, un tipo de elemento por
        modelo; una viga añade el giro), `ogr_fem2d/engine/reference/` (oráculo; no hay
        elementos de una dimensión) y el mapa segmento → nudos y lados de la malla (spec 003), que
        dice sobre qué nudos va un revestimiento colocado en un contorno.
      - Núcleo: `ogr_core/support/support.py` es de equilibrio límite (los soportes son fuerzas):
        sirve el patrón de tipos con registro y lectura y escritura (`SupportType`,
        `register_support`, `to_dict`, `from_dict`) y el `Geosynthetic`, no la mecánica.
      - Slip2D: `ogr_gui/dialogs/define_support_dialog.py` y `support_properties_dialog.py`
        (propiedades por tipo), `support_force_diagram.py` y `ogr_gui/xy_chart.py` (diagramas a lo
        largo de un soporte, para la 016).
      - Lo observado: `dialogos/D04` (cuatro tipos y sus valores por defecto, *Add Liner* con
        instalación y retirada, gráfico y tabla de esfuerzos), `reproducciones/P03` (STR-07) y
        `P20` (instalación diferida); teoría en `C_teoria/T03` y `T01` §4 (convenios).
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 002 (motor y entrada), 003 (nudos de cada segmento), `004-modelo-y-proyecto` (el
  revestimiento como objeto del modelo), 007 y 008 (no linealidad, para la plastificación), 012
  (fase de instalación y retirada).
- Spec 001, D1 (tracción positiva): el convenio interno vale también para los esfuerzos de la viga
  (regla 10).

## Contexto y objetivo

Un revestimiento de hormigón proyectado, una cercha o una pantalla trabajan a axil y a flexión: en
2D son vigas colocadas sobre un contorno y unidas al terreno. Esta spec añade al motor ese elemento,
elástico y con plastificación de la sección, su sección compuesta, sus rótulas y su instalación y
retirada por fase, y lo valida con STR-07, el caso que cierra la fase con él. Ningún manual de
teoría formula la viga del revestimiento (`C_teoria/T00`, §3.1 y T03): solo su plastificación por
capas. El signo del momento en la reproducción de STR-07 salió opuesto al de la expresión
analítica (S06, duda 4): el convenio se fija antes de programar.

## Usuarios / actores

- **El ingeniero de túneles y de excavaciones**; **el modelo** (004) y **la interpretación**
  (016), que leen los esfuerzos; **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero colocar un revestimiento sobre el contorno de una excavación y ver su
  axil, su cortante y su momento a lo largo de él, para dimensionarlo.
- H2: Como ingeniero quiero que el revestimiento plastifique cuando su sección se agota y ver dónde,
  para saber si resiste.
- H3: Como ingeniero quiero una sección compuesta (cercha y hormigón), con el reparto de esfuerzos
  entre las dos.
- H4: Como ingeniero quiero rótulas en el revestimiento y extremos articulados o empotrados.
- H5: Como ingeniero quiero saber qué convenio de signos tiene cada esfuerzo, sin adivinarlo.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA coloca un revestimiento sobre segmentos de contorno, unido a los nudos de la
  malla de esos segmentos, con un tipo de viga que se elige (duda 1); el tipo usado va con el
  resultado (regla 12).
- RF-2: EL SISTEMA calcula, por elemento de revestimiento y fase, axil, cortante y momento en los
  puntos que se fijen, con **un único convenio interno** documentado (regla 10; duda 2) y la
  conversión a la costumbre del usuario en un solo sitio.
- RF-3: EL SISTEMA define la sección por espesor o por área e inercia, con el ancho fuera del plano
  que se decida (por metro, o con separación); en axisimetría, lo que se decida en la duda 7.
- RF-4: EL SISTEMA admite revestimiento elástico y con plastificación de la sección por capas
  (Owen y Hinton, por comprobar), con resistencias de pico y residual a compresión y a tracción, y
  marca los elementos plastificados.
- RF-5: EL SISTEMA admite una sección compuesta de dos o más componentes y da el reparto de
  esfuerzos entre ellas.
- RF-6: EL SISTEMA admite rótulas (momento nulo) en un punto del revestimiento y condiciones de giro
  en sus extremos.
- RF-7: EL SISTEMA instala y retira el revestimiento por fase (spec 012) y permite cambiar las dos
  fases sin borrarlo (en la referencia no se puede, P20).
- RF-8: SI un revestimiento queda sobre un contorno que no tiene terreno a ningún lado, o con un
  extremo sin sujeción, ENTONCES error que nombra el revestimiento y la fase.
- RF-9: EL SISTEMA tiene cada tipo de viga en la referencia en Python, oráculo de Rust, con su
  identidad (ADR-0001).
- RF-10: Las opciones que se admitan (peso propio, pretensado, holgura de deslizamiento,
  propiedades por fase, tipos de hormigón armado y de cercha de cable, ver la duda 6) entran cada
  una con el test que demuestra que mueve el número (regla 7).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-STR-07`, túnel revestido en medio elástico | Einstein y Schwartz (1979) | Axil y momento a lo largo de un cuadrante del revestimiento. Contorno lejano y fijo con su identidad de dominio finito (como la D3 bis de la spec 001), si los elementos infinitos (016) no están. El 12 % de error en el momento de la referencia no es valor esperado |
| `VER-STR-16`, cinco vigas clásicas | Estática de vigas (la ficha no cita autor: fuente de resistencia de materiales por elegir) | Cortante y momento de vigas isostáticas e hiperestáticas, con rótulas; sin terreno. Es para la viga lo que la regla 8 es para una ley |
| Sección por capas | Owen y Hinton (1986 o 1980), cap. 5 | Sección sola con axil y momento conocidos: capas plastificadas y esfuerzos resistentes frente a la teoría de la sección |
| Variante de `VER-STR-07` con relajación (P20) | La de STR-07 | Mitad sin revestir y mitad con él: esfuerzos, la mitad (con la 012) |
| Signos | Spec 001, D1 | En STR-07, el signo del momento en el hastial y en la clave, con la cara traccionada que diga la solución (S06, duda 4) |
| Límites de rigidez | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4 | Con rigidez del revestimiento que tiende a cero, el hueco sin sostener |
| Identidades de elemento | — | Sólido rígido con giro; equilibrio de un tramo libre; referencia y Rust idénticas |
| `VER-STR-10`, cúpula esférica (axisimetría) | Zingoni (1997), aproximación de Hetényi | Solo si entra la axisimetría (duda 7); referencia **aproximada** |
| `VER-STR-11`, túnel revestido en medio plástico | — (otro programa) | **Comparación**, no validación; necesita Drucker-Prager (008) |

Otros que piden `VIGA` y son de otras fases: `VER-CON-02` (fase 4), `VER-DYN-03`, `-04`, `-15` y
`VER-THM-16` (fase 7), `VER-XFM-16` (XFEM), `EJ-EXC-01` (campo, con no drenado) y `EJ-SEE-02`
(sin referencia).

## Fuentes por conseguir

- La formulación del elemento viga (Euler-Bernoulli y Timoshenko) y su unión a una malla de
  triángulos: sin manual de teoría. Zienkiewicz y Taylor (2000), vol. 1, está en la bibliografía,
  pero las vigas no son de ese volumen (por comprobar); el vol. 2 no está.
- Einstein y Schwartz (1979), «Simplified analysis for tunnel supports» (de la ficha).
- Owen y Hinton, *Finite Elements in Plasticity*, cap. 5.5: el catálogo lo fecha en 1986 y en 1980
  (T03 §1.8); por comprobar si son dos ediciones.
- La sección compuesta: la única fuente es una nota técnica no publicada (Carranza-Torres 2004,
  T03 §2); la deducción es de equilibrio y compatibilidad, pero hay que decidir si se cita o se
  busca una publicación.
- Zingoni (1997), *Shell Structures in Civil and Mechanical Engineering*, si entra STR-10.
- Hormigón armado y holgura de deslizamiento: sin fuente en el catálogo.

## Requisitos no funcionales

- Un único convenio de signos interno para los esfuerzos, documentado en `docs/motor/` (regla 10).
- El motor recibe vigas como datos discretos (nudos, sección, material, fase), sin contornos
  (regla 11). Sin dependencias nuevas.

## Casos límite

- Revestimiento cerrado (anillo) y abierto; extremos libres; tres revestimientos en un nudo.
- Revestimiento sobre un arco con T6 (nudo intermedio sobre el arco, spec 003, D14).
- Revestimiento en el contacto de dos regiones activas, o sobre una que se excava después.
- Viga muy esbelta con la formulación de Timoshenko (bloqueo por cortante, por comprobar con la
  fuente); rótula en un extremo; espesor nulo; sección compuesta con un componente nulo.

## Fuera de alcance

- La interfaz estructural (junta entre revestimiento y terreno) y el pilote: spec 016. Aquí el
  revestimiento comparte los nudos del terreno.
- Bulones (014), juntas (015), los gráficos de esfuerzos en la interpretación (016).
- El geosintético como revestimiento, mientras la 010 no decida dónde va (su duda 13).
- Dinámico, térmico y XFEM (fase 7).

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1–D16 el 2026-12-07; D17,
      su decisión sobre el hallazgo del caso 026)
- [x] Convenio de signos de los esfuerzos fijado y documentado antes de programar (D2,
      `docs/motor/vigas.md`, en la T1)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo: RF-1 (la viga sobre un
      tramo, `test_liners_model_v0046`), RF-2 (los esfuerzos con su convenio, `test_beams_*_v0045`,
      `conventions.user_axial`), RF-3 (espesor o A e I por metro), RF-4 (capas, D6), RF-5 (compuesta),
      RF-6 (rótulas y extremos), RF-7 (instalar y retirar sin borrar), RF-8 (un revestimiento suelto,
      nombrado), RF-9 (la referencia para las dos variantes, D11), RF-10 (el peso, D8; los demás,
      fuera); la regla 7 en `TestRule7` y en la traducción
- [x] STR-07 y STR-16 dentro de la tolerancia fijada antes de medir, con la malla y el estudio de
      convergencia que la justifican (regla 9): N del 025 con 32 × 16 (−0.42 %), y su M informativo
      por decisión de la propietaria (−12.6 %, como el programa de referencia); el 026 entero con 10
      vigas en las rectas y 12 en los dos arcos, con D17
- [x] Las identidades de la tabla, en verde y con dientes; referencia y Rust idénticas
- [x] Changelog con lo encontrado; fichas STR-07 y STR-16 con su «Seguimiento»

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. Euler-Bernoulli o Timoshenko** (el plan: «por decidir con fuente»):
  (a) los dos, a elegir; (b) uno. ¿Cuál por defecto? En la referencia, Timoshenko (D04), y STR-07
  se hizo con Euler-Bernoulli: el defecto cambia el número (regla 12).
- [NECESITA ACLARACIÓN] **2. Convenio de signos de N, V y M** (S06, duda 4): axil de tracción
  positivo, coherente con el motor; el momento, según la cara traccionada respecto al sentido del
  revestimiento o respecto al terreno. La referencia no dice qué cara es positiva (T01 §4, T03 §3).
- [NECESITA ACLARACIÓN] **3. Unión a la malla**: con T6, el lado tiene tres nudos; (a) viga de tres
  nudos; (b) dos vigas por lado; (c) otra. El giro es un grado de libertad nuevo: la entrada del
  motor deja de tener dos por nudo.
- [NECESITA ACLARACIÓN] **4. Hipótesis de contacto en STR-07**: la ficha no la dice; la fuente
  trata, por comprobar, el contacto adherido y el deslizante. Aquí el revestimiento va adherido; el
  deslizante pide la interfaz (016).
- [NECESITA ACLARACIÓN] **5. Plastificación por capas**: criterio de cada capa, papel del cortante,
  residual distinta de cero y número de capas por defecto (la referencia usa 100: regla 12); todo
  `[NO DOCUMENTADO]` en T03 §1.4.
- [NECESITA ACLARACIÓN] **6. Qué tipos y opciones entran**: viga estándar sí; hormigón armado,
  cercha de cable, geosintético, peso, pretensado, holgura, propiedades por fase: ¿aquí, después o
  nunca? Ningún caso de la fase los pide.
- [NECESITA ACLARACIÓN] **7. Axisimetría** (STR-10): una viga en axisimetría es una lámina de
  revolución, con esfuerzo circunferencial. ¿Entra aquí o en una spec propia?
- [NECESITA ACLARACIÓN] **8. Esfuerzos por metro o por anillo**: en deformación plana, por metro de
  túnel; en axisimetría, por el anillo entero, como las fuerzas (spec 002, D2).
- [NECESITA ACLARACIÓN] **9. El contorno de STR-07**: la reproducción P03 dice 17.5 m de radio
  exterior con elementos infinitos y la ficha lee ≈ 12.5 m en la figura 7.5. Con contorno lejano y
  fijo el dato no hace falta; con elementos infinitos sí.
- [NECESITA ACLARACIÓN] **10. «Retirada automática»** (el plan): no se dice qué es (¿cuando se
  excava el terreno de los dos lados?). Por comprobar en la referencia antes de proponerlo.
