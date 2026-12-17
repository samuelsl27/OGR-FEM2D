# Spec 014 — Bulones

> **Cerrada el 2026-12-08 por la propietaria**: aprobó D2, D3, D6–D14 y D16 y aceptó el hallazgo del
> caso 029 tal como está (la banda escrita antes de medir queda como registro de lo estimado; el caso
> sigue siendo una comparación). Hecha el 2026-12-07 (v0.0.49 a v0.0.52): las tareas T0 a T16, cada
> parte con la suite entera en verde. El hallazgo del caso 029 (regla 6, dicho antes de tocar nada): los
> anclados quedan por debajo del repartido con el signo y la causa estimados (T −1.4 % y −5.3 %,
> ur(a) +0.4 % y +2.4 % con las dos mallas, la diferencia creciendo al refinar), pero **menos que la
> banda escrita antes de medir** (−10 % a −30 % y +3 % a +15 %); la banda no se ha cambiado. Los
> casos 027 (N a 0.006 % de F, la cabeza a +0.05 %) y 028 (0.15 %) cumplen sus tolerancias.
>
> **Revisada el 2026-12-07.** Las cuatro decisiones de fondo las eligió la propietaria ese mismo día
> entre las opciones propuestas: **cuatro tipos** (anclado en los extremos, totalmente adherido, con
> interfaz y anclaje; el cable, fuera) (D1); **STR-21 como comparación** con la solución del
> refuerzo repartido, deducida aquí y contrastada con el manual corregido, y la validación de los
> elementos con soluciones exactas (D15); **rotura frágil a la residual** (D4); **los dos modos de
> pretensado**, con el de la referencia por defecto (D5). El resto (D2, D3, D6–D14, D16) sale de
> ellas y de las fuentes, y va con este documento para su OK. El cómo, en `plan.md`; las tareas, en
> `tasks.md`. Versiones (D16): **v0.0.49** (A, el motor), **v0.0.50** (B, el modelo, el archivo, la
> traducción, las operaciones y los resultados), **v0.0.51** (C, la interfaz) y **v0.0.52** (D, los
> casos 027 a 029 y el cierre). Lo que sigue a la revisión es el borrador de alcance; donde no
> coincida, mandan las decisiones.
>
> **Desde la spec 012 (D5, 2026-12-07)**: la instalación y la retirada de los objetos de esta spec
> son suyas, con el convenio de `docs/motor/fases.md` («Instalación y retirada de soportes»):
> fase de instalación y, si la admite, de retirada, editables sin borrar el objeto; retirarlo
> devuelve su fuerza como una excavación; qué pasa si su región se excava, aquí (D8). La relajación
> de la 012 retiene la fuerza de excavación (D1), no reparte la tensión de campo.

## Revisión del 2026-12-07

### Lo que hay hoy en el código (v0.0.48)

- **El motor ya tiene elementos estructurales con grados propios** (spec 013): las vigas, con sus
  giros después de los 2 grados por nudo; `beam.Beams` es un grupo de elementos con su patrón, su
  actualización desde el estado del inicio del escalón y su rigidez elástica, que el solver suma a
  la de los triángulos (`solve_stage`) sin tocar `rust/`. Un bulón es otro grupo así: sus grados
  propios (el desplazamiento axial de sus nudos, D2) van después de los giros.
- **Las fases ya hacen lo que pide un soporte** (012, D2 y D5; 013, D9): un elemento que entra
  empieza sin esfuerzos; uno que sale deja de sumar y lo que daba pasa a ser carga; las piezas sin
  sujetar se nombran (D7).
- **La caída frágil de la 008 (D5 bis)** ya marca un punto que llega a su pico y repite el escalón:
  la rotura del acero (D4) la reutiliza.
- **Un punto dentro de su elemento** ya se sabe hallar: `loads.local_coordinates` (el mapa
  isoparamétrico invertido, también en un T6 curvo) y `results/locate.Locator` (los elementos que
  contienen un punto). Con eso se ata un punto del bulón a la roca y se buscan sus cruces (D2).
- **Nada coloca objetos libres en el plano**: los revestimientos van sobre tramos de contorno
  (`Span`). Un bulón es un segmento de su cabeza a su cola, sin tocar la malla (D2); su patrón se
  coloca sobre un tramo (D7).
- **El archivo** va por la versión 8 (013, D14); el `.h5`, con grupos opcionales por fase.

### El núcleo (`ogr_core` v0.2.23) y OGR Slip2D

- **El núcleo no tiene la mecánica**: `ogr_core/support` es de equilibrio límite (los soportes son
  fuerzas sobre una superficie de rotura). Sus tipos (`EndAnchored`, `GroutedTieback`, `SoilNail`…)
  tienen otros datos (resistencias de arranque por estación, sin rigidez), y su
  `SupportPattern.generate_along_segment` coloca soportes sobre **un** segmento con la orientación de
  un talud. El patrón de esta spec va sobre un tramo de varios segmentos o un contorno cerrado (D7),
  como los revestimientos de la 013. **No se le pide nada**: si más adelante los dos programas
  compartieran un patrón sobre polilíneas, sería una petición a OGR-Core con este código como
  evidencia.
- **OGR Slip2D**: sus diálogos de soporte son de equilibrio límite; el gráfico XY común
  (`ogr_ui.xy_chart`, de OGR-GUI) se reutiliza para el axil a lo largo del bulón.

### Las fuentes, leídas y comprobadas

| Fuente | Dónde | Qué da |
|---|---|---|
| **Crisfield (1991)**, vol. 1, cap. 2 | `Bibliografia/01_…`, PDF = pág. + 15 | **La barra**: el elemento de dos nudos con funciones lineales, la deformación axial, N = EAε (2.8), las fuerzas internas q_i = N l b (2.17) y la rigidez EA l b bᵀ (2.23) por trabajo virtual (§2.1, págs. 23–26; en pequeños desplazamientos sin el término de tensión inicial); los «earthed springs» de la fig. 2.2 (pág. 27), muelles a tierra junto a la barra |
| **Zienkiewicz y Taylor (2000)**, vol. 1 | `Bibliografia/01_…`, PDF = pág. + 16 | El trabajo virtual de §2.2.4, ec. (2.10), con el que `loads.py` ya reparte una fuerza puntual con N_a(x_p): el mismo reparto ata un punto del bulón a su elemento; las fuerzas consistentes ∫Nᵀq ds (2.15) de la interfaz; el mapa isoparamétrico (cap. 9) que ya se invierte |
| **de Souza Neto, Perić y Owen (2008)** | `Bibliografia/01_…` | La ley uniaxial elastoplástica (§6.2, Box 6.1, perfecta con H = 0, dos límites) y su retorno (§7.2.3, Box 7.1): la de la interfaz (±q_max) y la del acero en su capacidad |
| La ecuación de la barra con interfaz | Manual de teoría de la referencia (`C_teoria/T02` §1.2, ecs. 3–4); fichas de STR-12 y STR-20 | EA u″ + k(u_r − u) = 0. La atribuyen a Farmer (1975) y a Hyett, Moosavi y Bawden (1996), **que no se han podido conseguir**. Es el equilibrio de un tramo ds y la ley de Hooke: aquí se deduce y se resuelve en forma cerrada, con la interfaz perfectamente plástica (`comprobaciones/barra_interfaz.py`). El manual escribe su matriz sin los términos cruzados de la forma débil (duda 2): la de esta spec sale de la energía, simétrica (D2) |
| **La solución del refuerzo repartido** (STR-21) | Ficha de STR-21 (el manual, págs. 138–141); **Carranza-Torres (2002/2009) no se ha podido conseguir** (RMRE 42, 175–228, de pago) | Se **deduce aquí** del equilibrio de la corona de roca y bulones y de la ley de Hooke, y se compara con la forma cerrada del manual (`comprobaciones/carranza_torres.py`). **Adheridos**: coinciden a 1e-12 con ρb = a/rb. **Anclados**: con **tres erratas del manual** corregidas (ρb = rb/a escrito por a/rb; (1 + ρb + β) por (1 + ρb + βρb) en el numerador de σr^b; el signo de C1), coinciden a redondeo y u es continuo en rb (P04 no lo era). Se dijeron a la propietaria antes de corregirlas (regla 6). Valores: anclados, T = 0.576 MN por bulón y ur(a) = 0.0348 m; adheridos, T(a) = 0.858 MN y ur(a) = 0.0338 m |
| Tesis de los Split Set (T02 §3) | Manual de teoría | El deslizamiento a carga constante de un bulón de fricción: la interfaz con límite (D3). Sin autor ni referencias: **no se cita como fuente** de ninguna fórmula |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Carranza-Torres (2002/2009),
Farmer (1975), Hyett et al. (1995, 1996), Moosavi (1997, el cable), Cook, Malkus y Plesha (la
edición sigue sin casar), Pockoski y Duncan (2000, SLP-99), Dight (1982, de la 015). Buscadas el
2026-12-07: el artículo de 2009 y el de Farmer solo tienen su ficha bibliográfica abierta.

### Las fichas releídas

- **VER-STR-21**: 72 bulones de 1 m, anclados o adheridos, en un túnel de 1 m de radio con elementos
  infinitos a 6 m. La solución de referencia reparte los bulones de forma continua. **Un bulón
  unido a la roca en un punto es, en 2D, una carga puntual**: su desplazamiento crece con el
  logaritmo del tamaño del elemento, así que la solución discreta no converge a la repartida al
  refinar la malla (la cabeza y la cola de cada bulón ceden más que en el reparto). La estimación
  con la flexibilidad local de la carga puntual en deformación plana da un axil de los anclados un
  15–25 % por debajo, y la reproducción en el programa de referencia lo confirma (P04: 0.448 MN
  frente a 0.576 MN, −22 %; ur(a) = 0.0386 m frente a 0.0348 m). De ahí que sea una comparación
  (D15, elección de la propietaria).
- **VER-STR-12**: el bulón de fricción de 0.5 m con interfaz k = 11.2 MN/m/m y q_max = 0.175 MN/m,
  arrancado con 53, 84 y 87 kN. Con la roca rígida tiene solución cerrada (arriba): elástico hasta
  83.2 kN, una zona deslizante de 3.5 cm con 84 kN y de 26 cm con 87 kN; la cabeza, 9.95, 15.78 y
  16.56 mm (la figura de la ficha se lee 9, 14.6 y 15.2). La roca (E = 7500 MPa) cede del orden de
  10⁻⁵ m, un 0.1 % de la cabeza: **la solución de la barra sobre roca rígida es la del caso** con la
  roca elástica, con esa diferencia estimada antes de medir.
- **VER-STR-20**: el bulón adherido con k = 13882 MN/m/m (la rigidez de la lechada, de la fórmula
  de otro manual: es un dato, no una fuente). La solución cerrada da ω = 24.61 m⁻¹ y q(0) = Fω =
  2.461 MN/m, el −2.462 MN/m de la figura de la ficha. La de Farmer, 0.2/a = 23.26 m⁻¹ y τ = 0.1σ0,
  es la misma ecuación con sus números redondeados (5.5 % en ω, 5.5 % en τ(0)): se compara. La roca
  (E = 75 000 MPa) cede, estimado, menos de un 1 % del desplazamiento de la cabeza.
- **VER-SLP-99** (clavos, SSR) y **EJ-EXC-01** (puntales, no drenado): de otras fases (D10).
- **D05** (diálogo de la referencia): cinco tipos con sus valores por defecto, separación fuera del
  plano de 1 m, placa en la cabeza marcada por defecto, tramo adherido del anclaje del 20 %,
  pretensado con «fuerza constante en la fase de instalación» marcado; patrón normal al segmento,
  radial o con ángulo; gráfico de axil a lo largo del bulón con las capacidades. **P04**: el patrón
  de tres tramos duplicó el bulón de cada unión (73 en vez de 72).

### Decisiones

Cr91 es Crisfield (1991), vol. 1; Z&T, Zienkiewicz y Taylor (2000), vol. 1; dSN, de Souza Neto,
Perić y Owen (2008).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 3, RF-2–RF-4: los tipos | **Cuatro** (elegido por la propietaria): **anclado en los extremos** (también el puntal, D10), **totalmente adherido**, **con interfaz** (de fricción o clavo, con la rigidez y la resistencia de su adherencia) y **anclaje** (un tramo libre desde la cabeza, con placa, y un tramo con interfaz al fondo, con su longitud o su porcentaje, 20 % por defecto como D05). **El cable, fuera**: sin formulación en el manual ni sus fuentes | Los cuatro se construyen con un solo elemento (D2); el cable pide la ley de Moosavi (1997), que no está |
| D2 | Duda 2, RF-1: el elemento y su unión a la malla | **Un bulón es recto** (de su cabeza a su cola, e su dirección) y **una cadena de barras de dos nudos** (Cr91 §2.1: axil constante, N = EAε, en pequeños desplazamientos) entre sus puntos: la cabeza, los **cruces con los lados de la malla** (con el lado curvo de un T6, su curva), la cola y, en un anclaje, el paso del tramo libre al de interfaz. Cada punto es **un grado propio** (su desplazamiento según e) o **está atado a la roca**: su desplazamiento es e·Σ N_a(x_p) u_a con **las funciones de forma de su elemento entero** (T3 o T6, el mapa invertido; el reparto de Z&T ec. 2.10 que `loads.py` ya usa con una fuerza puntual). **Interfaz** a lo largo de una barra: una fuerza por unidad de longitud τ = k δ, δ = u_barra − e·u_roca, con la energía ½∫kδ² ds: **la matriz simétrica completa, con los términos cruzados** (la del manual no los tiene); 3 puntos de Gauss por barra (exacta con un T6 elástico). Por tipo: **anclado**, una barra con sus dos extremos atados (al elemento de cada uno); **adherido**, barras entre los cruces con sus extremos atados (las barras independientes de T02, ec. 2); **con interfaz**, grados propios en todos sus puntos y la interfaz en todas sus barras, con la cabeza atada si tiene **placa** (por defecto sí, como D05); **anclaje**, la cabeza atada (placa), el tramo libre sin interfaz y el adherido con ella. El motor recibe los puntos, sus grados o sus elementos candidatos y el elemento de la interfaz de cada barra, **ya resueltos fuera** (regla 11) | Un solo elemento con fuentes leídas para los cuatro tipos; atar con las funciones del elemento es lo que ya hace una fuerza puntual, vale con T6 curvos y no pide nudos nuevos en la malla. Las barras entre cruces hacen que cada barra quede dentro de un elemento, donde las funciones de forma son suaves |
| D3 | Dudas 9 y 10, RF-11: signos, unidades y la interfaz | **N tracción positiva** en el motor y **también en la interfaz** (la magnitud de un bulón, la que da la referencia; dicho junto al gráfico, en `model/conventions.py`). **τ = k(u_barra − u_roca) según e**, de la cabeza a la cola: un arranque da τ < 0 en la cabeza (como la figura de STR-20). **k es una fuerza por unidad de longitud de bulón y de deslizamiento** (kN/m/m), y q_max una fuerza por unidad de longitud (kN/m), por bulón. **La interfaz es perfectamente plástica** en ±q_max (dSN Box 6.1 con H = 0 y Box 7.1), sin residual; sin q_max, elástica | El deslizamiento a carga constante de los bulones de fricción (la tesis de T02 §3) es un límite; la caída de la adherencia no tiene ni fuente ni caso |
| D4 | Duda 8, RF-6: la rotura del acero | **Frágil a la residual** (elegido por la propietaria): la barra cuyo axil de tracción llega a su **capacidad** se queda en ella durante el escalón; al converger se **marca** y el escalón **se repite** con la residual como límite (la caída de la 008, D5 bis); **residual = capacidad** es perfectamente plástica, sin repetir. **A compresión, elástica** sin límite. La capacidad es opcional (sin ella, elástica). Se marca la barra rota | La figura 3 de T02 (pico, caída vertical, meseta); la marca y la repetición ya están probadas en el solver y dan una caída sin tangente negativa |
| D5 | Duda 4, RF-8: el pretensado | **Los dos modos** (elegido por la propietaria), solo en el anclado y en el anclaje, sobre su tramo libre: **fuerza constante en la fase de instalación** (por defecto, como D05): en esa fase la barra libre es una fuerza T0 sin rigidez y desde la siguiente una barra que parte de T0; **con rigidez**: la barra entra con N = T0 y lo que la roca cede se lo quita. T0 no supera la capacidad | El primero es el bloqueo tras tesar (la fuerza al final de la instalación es T0); el segundo, el que pide un tesado sin bloqueo. Los dos entran como el estado inicial de la barra, sin carga aparte |
| D6 | RF-5: la separación fuera del plano | **Por propiedad, 1 m por defecto** (D05). El motor trabaja **por metro**: rigidez, capacidades, k, q_max y T0 divididos por la separación al traducir, y los resultados multiplicados por ella **por bulón**. La separación va con el resultado (regla 12) | Deformación plana por metro, como todo el motor |
| D7 | Duda 7, RF-7, H1: el patrón | **Sobre un tramo** (de un vértice a otro, o un contorno cerrado entero), cabezas **cada separación medida a lo largo del tramo** desde su inicio; en un contorno cerrado **sin repetir el de cierre** (72, no 73). Orientación: **normal al segmento** (la de la referencia, P04; en un vértice interior del tramo, la bisectriz de las dos normales), **radial desde un punto** (error si un bulón empieza en él) o **con un ángulo desde la horizontal**; hacia el terreno de la fase de instalación por defecto, con «invertir». Longitud, propiedad y fases. Los bulones del patrón llevan su `pattern` y se pueden **desagrupar**; un bulón suelto se coloca con dos clics | Lo que pide H1 sin los defectos vistos en P04; el tramo es el objeto que ya usan condiciones, cargas y revestimientos |
| D8 | RF-9, RF-10: fases y regiones | **Fase de instalación y, opcional, de retirada** (posterior), editables sin borrar el bulón. **Un bulón que entra empieza sin axil** (salvo su pretensado, D5) y sus grados propios desde cero; **uno que sale deja de sumar**, y lo que aportaba pasa a ser carga (como el revestimiento de la 013, D9). **Error que nombra el bulón y la fase** si en una fase en que está instalado alguno de sus puntos atados o alguna barra con interfaz no tiene un elemento activo (se retira antes, en sus fases); si sale de la malla o tiene longitud nula, al traducir (RF-10). Sin retirada automática | Lo mismo que los revestimientos; un tramo de bulón en el aire no tiene una mecánica fijada y el número cambiaría sin decirlo |
| D9 | H4 (STR-12, STR-20): la fuerza de arranque | **Una fuerza en la cabeza de un bulón con interfaz y sin placa**, positiva hacia fuera (el arranque), **en totales por fase** (valor × factor, como las cargas, 004 D10). En el motor, una carga sobre un grado propio | Los dos casos de la interfaz la necesitan; sobre un punto atado sería una carga puntual en la roca, que ya existe |
| D10 | Dudas 5 y 6: clavos y puntales | **El clavo es el bulón con interfaz**; VER-SLP-99 (SSR, comparación) es de la 020. **El puntal es el anclado**: una barra entre dos puntos, elástica a compresión, instalada y retirada por fase; EJ-EXC-01 (no drenado) es de la fase 5. En el SSR los bulones **entran sin reducir** (como las vigas de la 013) | Ningún caso de esta fase los pide; con D1 y D4 ya existen |
| D11 | RF-12: Python y Rust | **No se toca `rust/`**: los bulones los calcula la referencia en Python para las dos variantes, como las vigas (013, D11); las identidades, con las dos, iguales a redondeo | Los bulones son pocos al lado de los triángulos |
| D12 | Axisimetría | **Fuera**: el motor rechaza bulones en axisimetría | Un bulón en axisimetría sería un anillo: otro elemento, sin caso |
| D13 | H2, RF-11: los resultados | Por fase y por bulón, **por bulón** (× separación): el **axil de cada barra** (y su tensión N/A), si se **rompió** y si era una fuerza constante; en los puntos de la interfaz, **τ, el deslizamiento y si desliza**; el desplazamiento según e de cada punto. En el `.h5`, grupos opcionales; una consulta (`bolt_forces`); el informe; en la interpretación, **la tabla y el gráfico de axil (y de τ) a lo largo del bulón, por fase, con sus capacidades** (como los diagramas de la 013, D13: se adelanta de la 016) | Lo que pide H2 y lo que da la referencia (D05 §3) |
| D14 | El modelo y el archivo | **Propiedades de bulón** (una tabla: nombre, color, tipo, E, diámetro o área, capacidad y residual, separación, k y q_max, placa, tramo adherido, pretensado y su modo) y **bulones** (propiedad, cabeza, cola, fases de instalación y retirada, fuerza de arranque y sus factores, nombre, patrón). **Versión 9** del archivo, que lee la 8 | Como los revestimientos |
| D15 | Los casos | (elegido por la propietaria para STR-21) **Caso 027, STR-12** (validación): el bloque de la ficha con la roca elástica frente a la barra sobre roca rígida, con 53, 84 y 87 kN; **tolerancias escritas antes de medir: 2 % en el desplazamiento de la cabeza y 1 % de F en N en cada punto** (la roca, estimada en 0.1 %; la discretización de la zona deslizante). **Caso 028, STR-20** (validación): el bulón adherido con interfaz elástica, 0.1 MN; **2 % de q(0) en q y 2 % en la cabeza** (la roca, estimada por debajo del 1 %); Farmer, comparación. **Caso 029, STR-21** (comparación): cuarto de corona con 18 bulones (a 2.5° + 5°k), contorno fijo lejano, las dos variantes frente a la solución repartida, con la diferencia **estimada antes de medir**: axil de los anclados entre −10 % y −30 %, ur(a) entre +3 % y +15 %; adheridos, por medir y explicar. Las mallas, por sus estudios (regla 9). **Identidades** (en la suite): la barra con interfaz sobre roca rígida (exacta al refinar); el anclado entre dos puntos (EA/L, axil constante, la reacción); el adherido que cruza de lado a lado un bloque en deformación homogénea (N = EAε exacto y el campo sigue homogéneo, con T3 y T6); sólido rígido sin fuerzas; la rotura (a la residual, y perfectamente plástica); los dos pretensados; instalar y retirar sin más; Rust = referencia. **Regla 7**: tipo, capacidad, residual, k, q_max, placa, tramo adherido, separación, pretensado y su modo mueven el número | STR-12 y STR-20 tienen solución exacta con la roca rígida y la roca real cede poco; STR-21 no puede ser validación (la fila de la ficha y la elección de la propietaria) |
| D16 | Partes y versiones | **Cuatro partes, todas en `main`** (no tocan `rust/`): **A, v0.0.49**, el motor (barras, interfaz, rotura, pretensado, cargas, fases, resultados) con sus identidades; **B, v0.0.50**, el modelo, el archivo, la traducción (cruces y patrón), las operaciones, el `.h5`, la consulta y el informe; **C, v0.0.51**, la interfaz (propiedades, colocar, patrón, dibujo, tabla y gráfico); **D, v0.0.52**, los casos 027 a 029, `docs/motor/bulones.md` y el cierre | Como en la 013 |

### Consecuencias en el resto del proyecto

- **Spec 015**: la interacción bulón-junta (Dight 1982) se apoya en los cruces de D2 (una junta
  corta las barras de un bulón).
- **Spec 016**: se queda con la interfaz estructural y los elementos infinitos; los gráficos de
  bulones llegan aquí (D13).
- **Spec 020**: los clavos en el SSR (VER-SLP-99).
- `plan_de_desarrollo.md`, «Spec 014»: cuatro tipos, el cable fuera, STR-21 como comparación.
- Fichas VER-STR-12, VER-STR-20 y VER-STR-21, en su «Seguimiento» al cerrar; S06, duda 1, resuelta.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-07: lo encontrado, en «Revisión del 2026-12-07».)*

Este borrador se escribió antes de que existieran las specs que lo preceden; el código, el núcleo y
OGR Slip2D habrán avanzado. Al abrirla, y antes de escribir el plan:

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23: qué
      ya está hecho, qué cambió y qué se movió de sitio.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada. Lo genérico se pide a la
      sesión de OGR-Core, no se copia (`AGENTS.md`, «Un núcleo y varios programas»). Puntos de
      partida vistos al escribir el borrador (núcleo v0.2.6):
      - Núcleo, `ogr_core/support/support.py`: en equilibrio límite los soportes son fuerzas, no
        elementos (S02), pero se aprovechan las definiciones. `SupportType` con registro y lectura
        y escritura; `EndAnchored`, `GroutedTieback`, `GroutedTiebackFriction`, `SoilNail` (sus
        propiedades, no su mecánica); `SupportInstance` (cabeza y cola, separación fuera del plano,
        `intersections_with_polyline`, útil para el cruce con juntas de la 015);
        `SupportPattern.generate_along_segment` (orientación por ángulo, normal o profundidad,
        separación, giro de 180°) y `pattern_id` para desagrupar. `support/bond.py` (adherencia a
        lo largo de un soporte, ligada al equilibrio límite).
      - Slip2D: `ogr_gui/dialogs/support_pattern_dialog.py`, `modify_support_pattern_dialog.py`,
        `define_support_dialog.py` y `support_properties_dialog.py`; las operaciones del servidor
        MCP de tipos y patrones de soporte.
      - Aquí: la entrada del motor (`docs/motor/entrada.md`: sin elementos de una dimensión) y la
        malla de la 003 (`ogr_fem2d/mesh/`), donde habrá que localizar los elementos que cruza
        cada bulón.
      - Lo observado: `dialogos/D05` (cinco tipos con sus valores por defecto, patrón, gráfico y
        tabla), `reproducciones/P04` (STR-21); teoría en `C_teoria/T02` §1 y §3.
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir»; las fichas
      de los casos no son fuente.
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1, D2…) con su porqué, para el OK de
      la propietaria.

## Depende de

- Spec 002 (motor), 003 (malla: localizar el cruce de un bulón con los elementos),
  `004-modelo-y-proyecto` (el bulón y el patrón como objetos del modelo), 007 (no linealidad: la
  rotura del bulón y de su adherencia), 012 (instalación, retirada y pretensado por fase).

## Contexto y objetivo

Un bulón es una barra que atraviesa el terreno sin que sus nudos coincidan con los de la malla. La
referencia tiene cinco tipos: anclado en los extremos (un muelle entre dos puntos), totalmente
adherido (unido a lo largo), de cable de cordón simple, de fricción (expansivo o ranurado) y
anclaje con tramo libre y tramo adherido. Esta spec los añade al motor en orden de dificultad
(anclado y adherido; fricción; anclaje; cable), con sus patrones, su pretensado y sus resultados, y
los valida con STR-21, el caso que cierra la fase con ellos. Las fórmulas de la ficha de STR-21 dan
desplazamientos discontinuos en el extremo de los bulones (S06, duda 1, P04): hay que revisarlas
con el artículo antes de usarlas.

## Usuarios / actores

- **El ingeniero** que sostiene un túnel, un talud o una pantalla con bulones, anclajes o clavos;
  **el modelo** (004); **la interpretación** (016); **los casos de validación**.

## Historias de usuario

- H1: Como ingeniero quiero colocar un patrón de bulones a lo largo de un contorno, normal a él o
  radial, con longitud y separación, y que una vuelta completa no duplique el bulón de cierre
  (en la referencia sí, P04).
- H2: Como ingeniero quiero ver el axil a lo largo de cada bulón y si ha roto, para dimensionarlo.
- H3: Como ingeniero quiero pretensar un anclaje en su fase de instalación.
- H4: Como ingeniero quiero clavos en un talud y puntales entre dos pantallas con los mismos
  elementos, instalados y retirados por fase.

## Requisitos funcionales (EARS)

**Elementos**

- RF-1: EL SISTEMA representa un bulón por segmentos entre sus cruces con los lados de la malla, y
  pasa su rigidez y sus fuerzas a los nudos de los elementos que atraviesa (duda 2).
- RF-2: EL SISTEMA ofrece el bulón **anclado en los extremos**, unido al terreno solo en sus dos
  extremos, y el **totalmente adherido**, con la rigidez de su adherencia, cada uno con capacidad
  de pico y residual.
- RF-3: EL SISTEMA ofrece el bulón **de fricción**, con la rigidez y la resistencia de su interfaz
  (duda 9), y el **anclaje** con tramo libre y tramo adherido.
- RF-4: EL SISTEMA ofrece el **cable de cordón simple** solo si se consigue su formulación (duda 3).
- RF-5: EL SISTEMA reparte la rigidez de un bulón por su separación fuera del plano, y la separación
  usada va con el resultado (regla 12).
- RF-6: CUANDO el axil supera la capacidad, EL SISTEMA lo lleva a la residual según la ley que se
  decida (duda 8) y marca el segmento.

**Patrón, pretensado y fases**

- RF-7: EL SISTEMA genera patrones a lo largo de un contorno con orientación normal al segmento,
  radial a un punto o con ángulo fijo, longitud y separación; en un contorno cerrado, sin
  duplicados; el patrón se puede desagrupar.
- RF-8: EL SISTEMA aplica un pretensado en la fase de instalación, mantenido o no en las siguientes
  según se decida (duda 4; la referencia lo mantiene por defecto, D05).
- RF-9: EL SISTEMA instala y retira cada bulón por fase (spec 012).

**Comprobación, resultados y motor**

- RF-10: SI un bulón sale del modelo, cae entero en una región excavada o tiene longitud nula,
  ENTONCES error que nombra el bulón y la fase.
- RF-11: EL SISTEMA da por fase el axil y la tensión de cada segmento, la fuerza en la adherencia y
  el estado (elástico, roto), con el convenio interno (tracción positiva, regla 10).
- RF-12: EL SISTEMA tiene cada tipo en la referencia en Python, oráculo de Rust, con su identidad
  (ADR-0001); cada opción (placa de reparto, residual, pretensado mantenido) con su test (regla 7).

## Validación numérica

| Caso | Fuente científica (por comprobar) | Qué se compararía |
|---|---|---|
| `VER-STR-21`, túnel con 72 bulones (anclados y adheridos) | Carranza-Torres (2002) | σr, σθ y ur a lo largo de un radio. Antes, revisar las ecuaciones con el artículo (S06, duda 1). La solución reparte los bulones de forma continua: la diferencia con 72 bulones discretos tiene una razón física y hay que estimarla antes de fijar la tolerancia |
| `VER-STR-20`, bulón adherido a tracción | Farmer (1975) | Tensión tangencial a lo largo del bulón. La rigidez de la lechada de la ficha sale del manual de otro programa: no es fuente |
| `VER-STR-12`, arranque de un bulón de fricción | Farmer (1975); Hyett, Moosavi y Bawden (1996); Cook, Malkus y Plesha (año y edición por comprobar) | Axil a lo largo del bulón, avance de la rotura de la interfaz y curva fuerza-desplazamiento; el manual no tabula la solución teórica |
| Barra con interfaz lineal | La solución cerrada de la ecuación de la barra en medio elástico (T02 §1.6), con su fuente | Lo que la regla 8 pide a una ley: un bulón solo, con su interfaz, contra la solución |
| Bulón anclado en un bloque | — (equilibrio) | La fuerza del muelle y la reacción coinciden; axil constante a lo largo |
| Patrón | — | Número y posición de los bulones en un contorno cerrado (72, no 73, P04) |
| `VER-SLP-99`, muro claveteado (clavos) | Pockoski y Duncan (2000), numérica publicada | **Comparación**: factor del SSR frente a los programas del estudio; necesita la 009; las propiedades de los clavos, de otra fuente |

Otros con bulones: `EJ-SEE-02` (sin referencia, fase 4) y `EJ-EXC-01` (puntales; referencia de
campo, con no drenado y modelos de la fase 5).

## Fuentes por conseguir

- Carranza-Torres (2002), el artículo original de la solución de STR-21 (duda 1).
- Farmer (1975); Hyett et al. (1995, 1996); Moosavi (1997), tesis, para el cable (el manual solo
  lo describe); Cook, Malkus y Plesha (el catálogo da «1981» con «3.ª edición», que no casan).
- El acoplamiento del bulón con la malla y la transferencia por funciones de forma: el manual solo
  lo esboza (T02 §1.8); partir de las funciones de forma de Zienkiewicz y Taylor (2000), que sí
  está en la bibliografía.
- El anclaje, el pretensado y la ley de la interfaz del bulón de fricción: sin fuente. La tesis de
  T02 §3 no tiene autor, año ni lista de referencias.

## Requisitos no funcionales

- El motor recibe cada bulón como segmentos con sus nudos de anclaje y los elementos que cruza, ya
  resueltos fuera del motor (regla 11). Sin dependencias nuevas.
- Lo genérico (propiedades, patrones) se pide a OGR-Core si hace falta cambiarlo; aquí no se copia.

## Casos límite

- Bulón que pasa exactamente por un nudo, sigue un lado o termina sobre él; bulón dentro de un solo
  elemento; bulones que se cruzan.
- Bulón que atraviesa una región excavada después de su instalación; cabeza en un contorno que se
  excava.
- Pretensado mayor que la capacidad; capacidad residual mayor que la de pico.
- Patrón en un tramo con vértices; orientación radial con el punto sobre el contorno.

## Fuera de alcance

- La interacción bulón-junta (Dight 1982): spec 015. El pilote: spec 016.
- Los gráficos de bulones en la interpretación (016); los bulones en el SSR (con la 009).
- Bulones en axisimetría; el bulón helicoidal y las fuerzas de equilibrio límite del núcleo.

## Criterios de finalización

- [x] Dudas convertidas en decisiones y aprobadas por la propietaria (D1, D4, D5 y D15 elegidas por
      ella el 2026-12-07; el resto, aprobadas el 2026-12-08)
- [x] Ecuaciones de STR-21 revisadas (S06, duda 1), **sin el artículo** (de pago): la solución deducida
      aquí coincide con la del manual de los adheridos y, en los anclados, con tres erratas del manual
      corregidas (`comprobaciones/carranza_torres.py`)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo: RF-1 (barras entre los
      cruces, atadas con las funciones del elemento: `test_bolts_engine_v0049`, `model/bolts.path`),
      RF-2 (anclado y adherido, con capacidad y residual), RF-3 (con interfaz y anclaje), RF-4 (el
      cable, fuera, D1), RF-5 (la separación, por metro, con el resultado: `test_bolts_model_v0050`,
      `deciding_values`), RF-6 (la rotura frágil marcada), RF-7 (el patrón, 72 y no 73), RF-8 (los dos
      pretensados), RF-9 (instalar y retirar), RF-10 (fuera de la malla, en un elemento excavado:
      nombrados), RF-11 (axil, tensión, τ y estado por fase, tracción positiva), RF-12 (la referencia
      para las dos variantes, Rust = referencia; la regla 7 en `TestRule7` y en la traducción)
- [x] STR-12 y STR-20 dentro de la tolerancia fijada antes de medir; STR-21, como comparación (D15),
      con la malla y el estudio de convergencia que la justifican (regla 9)
- [x] Las identidades de la tabla, en verde y con dientes (mutaciones en `tasks.md`); referencia y
      Rust idénticas
- [x] Changelog con lo encontrado; fichas VER-STR-12, -20 y -21 con su «Seguimiento»; S06, duda 1

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. Las ecuaciones de STR-21** (S06, duda 1): el manual escribe ρb = rb/a,
  la ficha ve que las fórmulas de la zona no reforzada casan con a/rb, y aun así ur no es continuo
  en rb (P04).
  Revisar con Carranza-Torres (2002); sin eso, STR-21 no se valida.
- [NECESITA ACLARACIÓN] **2. Acoplamiento con la malla**: el manual escribe una matriz por bloques
  sin los términos cruzados de la forma débil (T02 §1.8); funciones de forma del lado o del
  elemento; qué pasa con el T6.
- [NECESITA ACLARACIÓN] **3. Tipos y orden**: (a) los cinco aquí; (b) anclado, adherido y fricción
  aquí, anclaje y cable después. El cable no tiene formulación en el manual.
- [NECESITA ACLARACIÓN] **4. Pretensado**: cómo se aplica y si se mantiene después de la fase de
  instalación (la referencia: «fuerza constante en la fase de instalación», marcada por defecto).
- [NECESITA ACLARACIÓN] **5. Clavos (`CLAVO`, `VER-SLP-99`)**: se proponen aquí, como bulón adherido
  con resistencia de adherencia; su caso es una comparación y necesita la 009.
- [NECESITA ACLARACIÓN] **6. Puntales (`PUNTAL`, `EJ-EXC-01`)**: se proponen aquí, como barra entre
  dos puntos que trabaja también a compresión, instalada y retirada por fase. Los forjados del mismo
  caso son «apoyos»: ¿restricción, viga (013) o puntal?
- [NECESITA ACLARACIÓN] **7. Patrón**: «normal al contorno» es normal al segmento del polígono en la
  referencia (P04), no radial; ¿se ofrecen las dos? ¿Qué hace un bulón en un vértice?
- [NECESITA ACLARACIÓN] **8. Rotura**: frágil a la residual o plástica; cómo entra en Newton (no
  documentado en el manual); efecto de la partición del incremento.
- [NECESITA ACLARACIÓN] **9. Bulón de fricción**: el manual no da límite a su interfaz, la tesis de
  T02 §3 sí muestra deslizamiento a carga constante. ¿Con límite o sin él?
- [NECESITA ACLARACIÓN] **10. Unidades de la rigidez de la adherencia**: fuerza por unidad de
  longitud y de desplazamiento, no «rigidez a cortante» (T02 §1.8); cómo se muestra.
