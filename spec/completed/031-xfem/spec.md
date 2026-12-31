# Spec 031 — Juntas no conformes con la malla (XFEM)

> **Cerrada por la propietaria el 2026-12-17**: OK a D1–D25 (D25 incluida) y a los hallazgos, en el plan de
> cierre de lo pendiente (`spec/plan-de-cierre.md`, §2.b; `pendientes.md`, 031-01 y 031-02).
>
> **Hecha el 2026-12-15** (v0.0.139 a v0.0.143), **a falta del OK de la propietaria a D1–D25 y a los
> hallazgos**: **los tres casos cumplen** con sus tolerancias de la 015. El 081 (STR-28) pide una malla más
> fina en ángulo que el 030 (100 × 352): con 100 × 176 la junta casi rígida daba τ al 1.09 %, todo en el
> punto medio de los tramos, que converge más despacio que sus extremos (investigado a petición de la
> propietaria, v0.0.143; no es la penalización). Lo encontrado además: las condiciones de contorno sobre las copias (D25), la junta muy rígida
> no es la malla sin ella, la tensión de las astillas, el extremo en un contorno curvo y, en una red, el
> extremo cerrado por defecto de la conforme frente al abierto de la XFEM (24 % en el asiento).
>
> **Revisada el 2026-12-15 y abierta por la propietaria** («vamos a continuar con el desarrollo de la
> spec 031, evalúa el código existente y adapta la spec en función del estado actual del código, así
> como de la bibliografía y la documentación existente. Redacta el plan, las tareas y empieza con las
> tareas hasta completar la spec»). Las doce dudas del borrador (2026-11-23) pasan a decisiones
> (D1–D24) tomadas con el código de la v0.0.138 y con **cuatro fuentes nuevas**, bajadas con su
> permiso el mismo día (`Bibliografia/12_XFEM_y_discontinuidades/`): Belytschko, Moës, Usui y Parimi
> (2001), Daux et al. (2000), Moës, Dolbow y Belytschko (1999) y la tesis de Wells (2001), cap. 5.
> **Las decisiones van con este documento para su OK**; las de fondo, las primeras a revisar: **la
> spec se parte (D1)**: esta es la junta XFEM del análisis tensional estático; el agua, la
> consolidación con drenes y el dinámico pasan al borrador **036**; **la cinemática (D2)**: el
> enriquecimiento de Heaviside desplazado escrito como **una copia del nudo por cada trozo de su
> soporte** (la misma aproximación, en otra base), con lo que un elemento cortado es un conjunto de
> puntos normales y **ni `rust/` ni el núcleo cambian**; **el extremo dentro de un elemento (D3)**: la
> discontinuidad acaba en el último lado que cruza (Moës et al. 1999), y el resultado dice cuánto se
> acorta; **las astillas (D4)**: el criterio de área de Daux et al. y Wells, 10⁻⁴, con el resultado;
> **la integración (D5, D6)**: subtriángulos en el elemento y Newton-Cotes en la junta, como la 015;
> y **los casos 081 a 083 (D21)**, las juntas de los casos 030 a 032 cortando los elementos, escritos
> antes de medir. El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D23): **v0.0.139**
> (A, el motor), **v0.0.140** (B, la malla, el modelo, el archivo 28 y los resultados), **v0.0.141**
> (C, la ventana) y **v0.0.142** (D, los casos y el cierre).

## Revisión del 2026-12-15

### Lo que hay hoy en el código (v0.0.138)

- **La junta convencional de la 015** es una polilínea del modelo (`Boundary` de clase `joint` y un
  `md.Joint` con su propiedad, sus extremos, su fase de instalación y la de «desliza desde»), que el
  modelo corta con los demás contornos (`model/cuts.py`) y el mallador fuerza en el grafo
  (`mesh/pslg.py`); después de mallar, `mesh/joints.split` **parte cada nudo de la junta por
  sectores** y añade sus copias como nudos de verdad, con los elementos renumerados. El motor recibe
  `em.Joint` (las dos caras como filas de nudos) y la referencia en Python los calcula para las dos
  variantes (`engine/reference/joint.py`, `_Structures`): Rust no sabe de juntas.
- **Las redes** son las deterministas de la 015, D10 (`model/networks.py`): familias paralelas, sin
  semilla (el RF-9 del borrador hablaba de una semilla que no existe).
- **La frontera con Rust** (`engine/interface.Geometry`) son puntos de integración con sus nudos, sus
  dN/dx y su peso, **todos con el mismo número de nudos** (k = 3 o 6). Rust es genérico en lo demás:
  le da igual qué nudos lleve cada punto.
- **El motor supone un número fijo de puntos por elemento** (`POINTS_PER_ELEMENT`,
  `EngineModel.n_points`, `per_element = n_points // len(elements)` en `analysis.py`), y lo mismo la
  recuperación de tensiones (`results/recovery.py`) y el probabilístico. El `.h5` guarda los puntos
  con `point_element`, que ya admite un número variable.
- **Los casos de la 015** (030 STR-28, 031 STR-06 y STR-27, 032 JNT-23, 033 STR-26) montan sus
  modelos en Python; el 030, con la malla radial partida a mano por la línea de 32°.
- **Nada de XFEM** en el programa, en el núcleo (`ogr_core` v0.2.26: intersecciones de polilíneas en
  `geometry/cleanup.py`, nada de enriquecimiento) ni en OGR Slip2D (equilibrio límite). **No se le
  pide nada al núcleo**: el enriquecimiento es de elementos finitos y de este programa.
- El archivo va por la **versión 27**.

### Las fuentes

Nuevas en `Bibliografia/12_XFEM_y_discontinuidades/` (el índice, en su `00_LEEME.md`, §12):

| Fuente | Dónde | Qué da |
|---|---|---|
| **Belytschko, Moës, Usui y Parimi (2001)**, IJNME 50, 993–1013 | Preprint de HAL, pág. = PDF − 1 | **El enriquecimiento de Heaviside** u = Σ N_I (u_I + a_I H(f)), H ∈ {0, 1} (ecs. 1, 4–6, 19); **los cruces**: H(f₁), H(f₂) y H(f₁f₂) (ec. 12), **las ramas** (ec. 13); **el salto [[u]] = Σ N_I a_I** (ec. 58); Kuu, Kua, Kaa (67–68); **los grados enriquecidos como nudos añadidos** («a 3-node triangle becomes a 6-node triangle», pág. 14); **la función desplazada H(f(x)) − H(f(x_I))**, nula fuera de los elementos cortados (pág. 14); la subdivisión para integrar (pág. 15, Fig. 7) |
| **Daux, Moës, Dolbow, Sukumar y Belytschko (2000)**, IJNME 48, 1741–1760 | Preprint de HAL, CC-BY 4.0, pág. = PDF − 1 | **La función de unión** J (pág. 7) y **la equivalencia exacta** entre la malla que sigue la rama y el enriquecimiento (ecs. 10–14); **«el mismo número de grados por nudo que el doble del número de trozos en que se corta su soporte»** (§3.2, pág. 9); **la integración por subtriángulos** (§3.3, Fig. 9); **el criterio de las astillas**, ecs. (18)–(19), τ = 10⁻⁴; **los huecos**: la integral se omite y el área del soporte se reduce (§4, págs. 11–12) |
| **Moës, Dolbow y Belytschko (1999)**, IJNME 46, 131–150 | Preprint de HAL, pág. = PDF − 1 | La regla del nudo enriquecido: **su soporte, partido en dos trozos disjuntos** (pág. 5); **con solo el Heaviside la grieta se acorta hasta el lado del elemento donde acaba** (Fig. 5, «shortens the crack to point p»); los elementos de orden alto: «a degree of freedom is enriched if its support is cut» (§3.2, pág. 8); la integración por subpolígonos (§3.3, Fig. 10) |
| **Wells (2001)**, tesis, TU Delft, cap. 5 (el de Wells y Sluys 2001) | Repositorio de Cambridge, pág. = PDF − 12 | **La junta cohesiva con partición de la unidad**: las ecuaciones débiles con ∫Γ Nᵀt dΓ (5.15, 5.18), **la rigidez y las fuerzas** (5.20)–(5.24) con t = T[[u]]; **el criterio de la astilla** (5.25), tol ≈ 10⁻⁴; **el extremo sobre un lado**: los nudos del lado que toca la punta no se enriquecen y el salto es nulo en la punta (§5.4.1, Fig. 5.1 con T6); **la integración** del T6 cortado con 3 puntos por subtriángulo (§5.4.3) |
| Vignollet, May y de Borst (2015); Schellekens y de Borst (1993); Lourenço (1996); Barton y Choubey (1977) | `08_Juntas_e_interfaces/` (spec 015) | El elemento de espesor nulo, la integración de Newton-Cotes que no oscila con rigidez alta y las leyes: los mismos de la 015 |

**No conseguidas** (ninguna bloquea con las decisiones de abajo): Belytschko y Black (1999) (la punta
singular, fuera); Moës y Belytschko (2002) (la grieta cohesiva que crece, fuera); **Moallemi, Curran
y Yacoub (2018)**, a la que remite T13 para la rigidez de la junta: congreso sin páginas de autores
vinculados a la referencia, y no hace falta (Wells, ecs. 5.20–5.24); Khoei et al. (2014) (el medio
poroso enriquecido: el borrador 036); An, Fu y Ma (2011); Hansbo y Hansbo (2004), los «nudos
fantasma», que no hace falta: la base de copias de D2 sale de Daux et al. (ecs. 10–14 y §3.2).

**La errata de T13** (T00 §3.3: J(x_j) en el término de unión de su ec. 2): con la función desplazada
de Belytschko et al. (pág. 14) el término resta el valor en el propio nudo, **J(x_k)**; el borrador
tenía razón en sospecharlo. En la base de D2 no aparece.

### Las fichas releídas

- **VER-XFM-01 a -16**: comparan el mismo modelo calculado por la referencia con juntas
  convencionales y con XFEM; **ninguna es una validación** y **ninguna da la geometría completa**
  (XFM-01: «espaciado de las juntas, dimensiones del modelo y coordenadas: [NO DOCUMENTADO]»), así que
  no se pueden reproducir: quedan como fichas de comportamiento (D22). XFM-06 da factores distintos
  con juntas convencionales y XFEM sin comentarlo (borrador).
- **XFM-11 a -15** combinan XFEM con agua (11, 12), consolidación con drenes (13) y dinámico (14, 15):
  al borrador 036 (D1).
- **XFM-16** (revestimiento cortado por juntas XFEM): fuera (D1).
- **VER-STR-28, -06, -26, -27 y VER-JNT-23**: sus casos 030 a 033 de la 015, con solución externa:
  son los que esta spec repite con la junta cortando los elementos (D21).
- **M04a §3.4, M20 §2.7 y M26 §2** (carpeta B): «malla conforme» no se aplica a redes, y XFEM
  desactiva el dinámico en la referencia; aquí la elección es por junta y por red (D16) y el dinámico
  va al 036.

### Decisiones

B01 es Belytschko et al. (2001); D00, Daux et al. (2000); M99, Moës et al. (1999); W01, Wells (2001);
VMB, Vignollet, May y de Borst (2015).

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | Dudas 7, 8, 11 y 12: el alcance | **Entra** la junta XFEM en el **análisis tensional estático en deformación plana**, con **T3 y T6**: juntas sueltas y las redes de la 015, cruces en X y en T, extremos en el material, en un contorno o en otra junta; las leyes, las fases y el SSR de la 015; resultados y ventana. **Al borrador 036** («XFEM con agua y dinámico»): la presión en una junta XFEM y el flujo a través de ella (XFM-11, -12), la consolidación con drenes (XFM-13, `DREN`, que ninguna spec tiene) y el dinámico (XFM-14, -15): la presión enriquecida pide Khoei et al. (2014), sin conseguir, y la carpeta B dice que la referencia desactiva el dinámico con XFEM. **Fuera**: la axisimetría (como la 015, D14), los cuadriláteros (la 015 tampoco los junta, D12 de la 021), la propagación, la punta singular, el bulón que cruza una junta XFEM (el bulón-junta sigue aplazado desde la 015) y el revestimiento cortado (XFM-16). Una junta XFEM con una fase con agua, dinámica, acoplada o con deformación térmica: **error** que lo dice (RF-12). **Orden** (duda 12): se mantiene al final, después de las térmicas, como ya está | Lo que tiene sus fuentes en la carpeta y casos con solución; lo demás no se puede escribir sin inventar |
| D2 | Duda 1, RF-1, RF-2: la cinemática | **El enriquecimiento de Heaviside desplazado** (B01 ecs. 1, 4–6 y pág. 14; M99 pág. 5), con los cruces y las ramas (B01 ecs. 12–13; D00 J), **escrito en la base de las copias**: cada nudo lleva **una copia por cada trozo en que las juntas parten su soporte** (D00 §3.2: «el doble del número de trozos» en grados), y la parte de un elemento cortado usa, de cada nudo suyo, la copia del trozo en que cae. Es la misma aproximación (D00 ecs. 10–14; el cambio de base u_{i,p} = u_i + a_{i,p}), así que la solución discreta es la misma. Un nudo cuyo soporte no se parte (la junta acaba dentro de él, M99 Fig. 4) no tiene copias; uno partido en cuatro (cruce en X) tiene tres, como B01 ec. 12. **Consecuencia**: cada punto de un elemento cortado es un punto normal (k nudos con sus dN/dx de siempre): **ni `rust/` ni el núcleo cambian**, y una junta que va por los lados de los elementos es exactamente la junta de la 015 (identidad, D21) | Una regla, de su fuente, para todos los casos de T13 (completo, parcial, en el extremo) y los de D00; sin configuraciones «sin decidir» (RF-2) |
| D3 | Duda 2, RF-3: el extremo dentro de un elemento | **La discontinuidad acaba en el último lado que cruza la junta**: el tramo dentro del elemento de la punta no se representa (M99 Fig. 5: «shortens the crack to point p»; W01 §5.4.1: el salto es nulo en el lado que toca la punta, y sus nudos no se enriquecen). Sale solo de D2: el soporte de un nudo de ese lado no se parte. **El resultado dice la longitud representada de cada junta frente a la dibujada** (regla 12). Un extremo en un contorno libre o en otra junta (con XFEM), abierto por la geometría. Las opciones de extremo abierto o cerrado de la 015 **no se aplican** a una junta XFEM (se desactivan en su diálogo: regla 7). La función de rama de B01 (ec. 10), fuera | La única opción con fuente que no añade grados ni funciones nuevas; la (c) del borrador (rechazar) haría inútiles las juntas finitas de las redes |
| D4 | Duda 4, RF-4: junta cerca de un nudo, por un nudo o por un lado | **El criterio de área** (D00 ecs. 18–19; W01 5.25): un trozo cuya área es ≤ **τ = 10⁻⁴** del área del soporte del nudo se une al trozo mayor (con dos trozos, el nudo no se enriquece, como ellos). τ va con el resultado (regla 12). **La tensión de la astilla no representa nada** (queda atada a la copia del otro lado; lo vio la T4): su área sí es despreciable. **Una sola tolerancia geométrica**, ε = 10⁻⁹ veces el tamaño del elemento: un nudo a menos de ε de una junta está **sobre** ella. Junta por un nudo: el soporte se parte igual y el nudo queda en el trozo mayor (cualquiera da la misma aproximación). **Junta por un lado**: los elementos de los dos lados no se cortan y se separan por ese lado: es la junta de la 015 | Las fuentes lo dan; nunca un sistema mal condicionado en silencio |
| D5 | Duda 3, RF-5: el elemento base y la integración del cortado | **T3 y T6** (M99 §3.2; W01 usa T6). Cada elemento cortado se parte en sus trozos **en coordenadas del elemento** (lados rectos: las de sus vértices), cada trozo se triangula (M99 Fig. 10; D00 Fig. 9; B01 pág. 15) y cada subtriángulo se integra con **1 punto en el T3** (el integrando es constante en cada trozo: exacto) y **3 en el T6** (W01 §5.4.3; exacto para Bᵀ D B, de grado 2), con el peso del subtriángulo por det J; **en axisimetría, nada** (D1). Un **T6 de lado curvo** (arcos de la 003): el corte se calcula con sus cuerdas y los puntos se llevan con su aplicación isoparamétrica (la misma en los dos elementos de un lado: la junta queda continua); la posición de la junta difiere de la dibujada en menos que la flecha del arco, y se dice | Las reglas de sus fuentes; la del T3, exacta y sin puntos de más |
| D6 | Duda 5: la integración sobre la junta | Por **tramo de junta dentro de un elemento**, **Newton-Cotes en los extremos del tramo** (2 puntos en el T3, pesos L/2) **y en su punto medio con el T6** (Simpson, L/6 · (1, 4, 1)): la regla de la 015, D2 (VMB ec. 19; Schellekens y de Borst 1993), que no oscila con rigidez alta. W01 usa dos puntos de Gauss porque su ley no tiene parte elástica; la nuestra sí. Con la junta por los lados de los elementos, los puntos son los nudos y la regla es la de la 015 (identidad). La regla va con el resultado | La regla ya validada en la 015 (caso 030, junta casi rígida sin oscilar) |
| D7 | Duda 10, RF-6, RF-7: la ley | **La misma de la 015** (`joint.update_point`, sus criterios, dilatancia, tracción, residual y Barton-Bandis) en cada punto, con **[[u]] = u⁺ − u⁻ interpolado** de las dos partes en ese punto: Σ N_a(x) (u_{a⁺} − u_{a⁻}) sobre las copias de cada lado (W01 ecs. 5.20–5.24: t = T[[u]], fuerzas ∫ Nᵀ t dΓ, rigidez ∫ Nᵀ T N dΓ; B01 ec. 58). Ejes de la 015: s del primer vértice de la junta al último, n girado 90° a la izquierda, la cara ⁺ a la izquierda; tracción positiva (regla 10) | W01 escribe la misma ley con el salto del campo enriquecido: confirma la duda 10 |
| D8 | RF-8 de la 015, D5: el estado con que entra | **Como la 015, D5**: la tracción inicial de cada punto, la media de σ·n de las dos partes que separa con el campo de tensiones del elemento (constante en el T3; en el T6, el campo lineal por sus puntos); su salto, cero. Sin «deformación inicial» de la referencia | La misma regla para las dos clases de junta |
| D9 | Fases | **Como la 015, D7**: la fase de instalación y la de «desliza desde», por junta; **antes de instalarse, las copias que separa son un nudo** (los alias de la 015 por fase); una junta no instalada y con su elemento entero equivale al elemento sin cortar. **Un elemento cortado que se excava** deja de integrarse entero (sus partes; D00 §4: «we simply omit the integral in the holes») y su fuerza pasa a la carga como la de cualquiera; un tramo sale con su elemento (o, sobre un lado, con cualquiera de sus dos elementos). El enriquecimiento se calcula **una vez, con la malla entera** (D10) | El convenio de la 012 y de la 015 |
| D10 | RNF: el patrón fijo | Las copias, las partes y los tramos se calculan **una vez por malla** (en el mallador, como las copias de la 015) y **no se guardan**: salen, deterministas, de la malla y de las juntas (la huella de la malla incluye las juntas XFEM). El patrón de rigidez es fijo en todo el análisis (frontera del ADR-0001). **Como en la 015**, una junta que acaba en el contorno de una excavación futura se une por los elementos de dentro mientras existen | El cálculo es barato y así no hay dos verdades |
| D11 | RF-13: el motor y las variantes | El motor recibe **nudos (con las copias), elementos (los no cortados con sus copias), los elementos cortados con sus puntos** (por punto: los k nudos de su parte, sus coordenadas en el elemento y su peso) **y los tramos de junta** (elemento, nudos de cada cara, extremos en coordenadas del elemento, ley, fase de «desliza desde» y la junta de la que salen): ni contornos ni redes (regla 11). Los puntos de los cortados van a la variante (Rust incluido) como los demás; los tramos, a la referencia en Python para las dos, como las juntas de la 015 (D13 de la 015). **Rust = referencia** (identidad) | La base de D2 lo hace posible sin tocar `rust/` |
| D12 | Los puntos de integración | **El número de puntos de un elemento deja de ser fijo**: un elemento cortado tiene los de sus subtriángulos. El motor lleva el desplazamiento de cada elemento en su tabla de puntos (`point_offsets`); las entradas por punto (tensión inicial, presiones, pesos, deformación térmica) van en ese orden, y el `.h5` ya guarda `point_element`. **La tensión inicial de un punto de un cortado se calcula en su sitio**, como la de cualquier punto | Es lo que dicen las fuentes; adaptar un número fijo perdería la historia de cada trozo |
| D13 | RF-7: los resultados de la junta | **Los de la 015, D8**, por punto de la junta en vez de por par de nudos: σn, τ, δn, δs, el deslizamiento plástico, el estado y la marca; **en la tabla y el gráfico a lo largo de la junta**, como las de la 015; σn con compresión positiva en la interpretación. Además, por junta XFEM, **su longitud representada** (D3) y **sus elementos cortados y copias** | H2: se lee igual |
| D14 | RF-8: el dibujo | Las juntas XFEM con su trazo (discontinuo, para distinguirlas de las conformes), **los nudos con copias** marcados y los elementos cortados, en el modelo mallado y en la interpretación | Lo que pide el RF |
| D15 | RF-10: el SSR | **La regla de la 015, D11**, por propiedad de junta (las XFEM usan las mismas propiedades): reducidas por defecto, con su casilla, y el resultado lista las reducidas | Una sola regla |
| D16 | Duda 6, RF-9, H2: la elección | **Por junta y por red** («malla conforme» o «XFEM», conforme por defecto, como la 015), en sus diálogos y en las operaciones. **Una junta XFEM no puede cruzar ni tocar una conforme** (error con las dos): el cruce de dos clases no tiene fuente. Una XFEM sobre un contorno de material lo sigue por sus lados (D4); sobre el contorno exterior, error (como la 015) | La carpeta B se contradice; la elección es lo que pide H2 |
| D17 | El mallador | Las juntas XFEM **no se fuerzan** en el grafo ni parten regiones; se cortan entre sí con `model/cuts` como las demás (un vértice en cada cruce, D4); después de mallar, `mesh/xfem.py` calcula las copias, los elementos cortados, sus partes y sus tramos. Una red XFEM, igual | La geometría es del mallador, como en la 015 (D3) |
| D18 | El archivo | **Versión 28**: `xfem` en cada junta y en cada red (falso al leer la 27). Lo demás no se guarda (D10) | Lo mínimo |
| D19 | RNF: el rendimiento | Una red de juntas XFEM se mide (copias, puntos y tiempo de un análisis elástico frente a la misma red conforme) y se anota en el changelog, sin umbral inventado; el coste de los tramos, en Python, como las juntas de la 015 | La 011 midió así |
| D20 | Duda 9: la tolerancia entre XFEM y conforme | **No hay casos de comparación**: los de validación (D21) se miden contra su solución externa con **las tolerancias de su caso de la 015**, y la malla de cada uno se fija con su estudio (regla 9). La diferencia con la junta conforme se anota, sin tolerancia | Una comparación no valida; la solución externa sí |
| D21 | Validación | **Caso 081** (STR-28, Kirsch): el 030 con la malla radial **sin** línea de nudos en 32° (la junta corta los T6), sus dos rigideces y sus tolerancias (3 %, 4 % en la pared, 1 % la casi rígida). **Caso 082** (STR-06 y STR-27, JCZ 3.28): el 031 con malla general que no sigue la junta, sus diez variantes y sus tolerancias (0.5 % y 1 %). **Caso 083** (JNT-23, la ley en forma cerrada): el corte de tensiones uniformes del 032 con la junta cortando los elementos en oblicuo, sus seis variantes, a 10⁻⁵. **Identidades** (en la suite): el parche (σn y τ exactos con la junta en oblicuo, T3 y T6, también con un cruce en X); el sólido rígido sin fuerzas; **la junta muy rígida, contra el medio continuo en el 081** (no es la malla sin junta: con salto nulo el espacio enriquecido aún deja quebrar la deformación, hallazgo de la T4; en la suite, que la diferencia baja con la rigidez); **la junta por los lados = la de la 015 a redondeo**; la junta no instalada = la malla sin junta; Rust = referencia. Tolerancias, escritas antes de medir (T0b). Ninguna comparación con los VER-XFM (D22) | Los casos de la 015 tienen solución externa y la ley ya validada |
| D22 | Los VER-XFM | Sus fichas reciben su «Seguimiento»: qué entra (01–10, sin geometría completa para reproducirlas), qué pasa al 036 (11–15) y qué queda fuera (16) | Regla 1: una comparación sin geometría no prueba nada |
| D23 | Partes y versiones | **Cuatro partes en `main`** (no tocan `rust/`): **A, v0.0.139**, el motor (la geometría del corte, los puntos variables, los tramos) con sus identidades; **B, v0.0.140**, la malla, el modelo, el archivo 28, la traducción, el `.h5` y las operaciones; **C, v0.0.141**, la ventana; **D, v0.0.142**, los casos 081 a 083, `docs/motor/xfem.md` y el cierre | Como la 015 |
| D24 | Casos límite | Los del borrador, uno a uno, en «Casos límite» con su decisión | — |
| D25 | (De la T4, para su OK.) Las condiciones de contorno sobre las copias | Una condición sobre un lado se aplica al nudo y **a las copias cuyo trozo toca ese lado**; una copia cuyo trozo no lo toca queda libre. W01 (§5.3.1) anula el enriquecimiento en todo nudo con condición: con una junta que no llega al contorno restringido eso ata el bloque del otro lado (el parche lo daba con un error de 9 veces la presión) | La condición es del material que está en el lado |

### Consecuencias en el resto del proyecto

- **Borrador 036** (`036-xfem-agua-y-dinamico`): lo de D1, con Khoei et al. (2014) por conseguir.
- `plan_de_desarrollo.md`: la fila de la 031 y la del 036.
- `docs/motor/xfem.md` y `docs/motor/entrada.md` (los puntos variables y los tramos).
- Las fichas VER-XFM-01 a -16 y VER-STR-06, -26, -27 y -28, en su «Seguimiento» al cerrar.

## Depende de

- **Spec 015** (juntas): la ley, las fases, el SSR, los resultados y la ventana de la junta, y sus casos
  030 a 032.
- Specs 002 y 003 (motor y malla), 007 y 008 (no linealidad, Mohr-Coulomb), 009 (SSR), 011 (coste),
  012 (excavación).

## Contexto y objetivo

En la 015 una junta es un elemento de espesor nulo entre dos filas de nudos duplicados, y la malla
tiene que seguirla. Con una red de muchas juntas eso da mallas enormes y ángulos pequeños, que el
mallador no garantiza (spec 003). El método de elementos finitos extendido deja que la junta corte los
elementos: los nudos cuyo soporte parte la junta reciben grados de libertad que permiten un salto del
desplazamiento dentro del elemento, con su combinación en los cruces y la subdivisión de los
elementos cortados para integrar (B01; D00; M99). La ley de la junta es la misma (W01); cambia la
cinemática.

## Usuarios / actores

- **Ingeniero de rocas**, con taludes y túneles en macizos con familias de juntas densas.
- **El mallador** (003), que deja de seguir las juntas XFEM, y **el motor**, con puntos variables por
  elemento.
- **Los casos de validación** de la 015, que se repiten con la junta cortando los elementos.

## Historias de usuario

- H1: Como ingeniero quiero dibujar o generar una red de juntas y mallar sin que la malla la siga,
  para modelar macizos con muchas discontinuidades en un tiempo razonable.
- H2: Como ingeniero quiero elegir, junta a junta y red a red, malla conforme o XFEM, y ver que el
  resultado de la junta (tensiones, saltos, estado) se lee igual que en la 015.
- H3: Como investigadora quiero comparar el mismo modelo con juntas convencionales y XFEM, para saber
  cuánto cambia el resultado y por qué.

## Requisitos funcionales (EARS)

**Cinemática**

- RF-1: EL SISTEMA representa juntas que cortan elementos sin que la malla las siga, con una copia de
  cada nudo por trozo de su soporte (D2).
- RF-2: EL SISTEMA trata los cruces en X y en T y los extremos en otra junta con la misma regla (D2);
  SI la geometría de un elemento no se puede partir (un trozo degenerado que no cae en D4), ENTONCES lo
  dice con el elemento y las juntas, y no calcula.
- RF-3: EL SISTEMA acaba la discontinuidad de una junta que termina dentro de un elemento en el último
  lado que cruza, y da su longitud representada (D3).
- RF-4: SI un trozo del soporte de un nudo es menor que τ = 10⁻⁴ de su área, ENTONCES EL SISTEMA lo une
  al mayor (D4); una junta por un lado es la de la 015.
- RF-5: EL SISTEMA integra los elementos cortados por subtriángulos (1 punto en el T3, 3 en el T6) y la
  junta con Newton-Cotes por tramo (D5, D6).

**Ley y resultados**

- RF-6: EL SISTEMA usa en la junta XFEM las leyes de la 015 con la misma implementación (D7).
- RF-7: EL SISTEMA da a lo largo de cada junta XFEM lo mismo que la 015 (D13), con el convenio interno
  (tracción positiva, regla 10).
- RF-8: EL SISTEMA dibuja las juntas XFEM sobre la malla y deja ver qué nudos tienen copias (D14).

**Uso en el modelo**

- RF-9: EL SISTEMA deja elegir por junta y por red malla conforme o XFEM (D16).
- RF-10: CON SSR, EL SISTEMA reduce las juntas XFEM con la regla de la 015, y el resultado lo dice (D15).
- RF-11: EL SISTEMA admite excavaciones con elementos cortados (D9).
- RF-12: SI una junta XFEM coincide con una fase con agua, dinámica, acoplada o con deformación
  térmica, o con axisimetría o cuadriláteros, ENTONCES EL SISTEMA lo rechaza con un error que lo
  explica (D1).

**Motor y reglas transversales**

- RF-13: El motor recibe nudos, elementos, los puntos de los elementos cortados y los tramos de junta;
  no sabe de contornos ni de redes (regla 11, D11). Rust = referencia (identidad).
- RF-14: La elección entre conforme y XFEM lleva su test que demuestra que cambia la discretización y
  el número (regla 7); τ de D4 mueve el número; los textos pasan por `tr()` y las opciones están en un
  menú (reglas 2 y 3).

## Validación numérica

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| **081**, STR-28 con XFEM | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.5 | σn y τ a lo largo de la junta, con las tolerancias del 030 |
| **082**, STR-06 y STR-27 con XFEM | Jaeger (1960), en JCZ §3.5, ec. (3.28) | La meseta de la columna, con las tolerancias del 031 |
| **083**, JNT-23 con XFEM | Lourenço (1996); Barton y Choubey (1977) | La ley en forma cerrada en un corte uniforme, a 10⁻⁵ |
| Parche con junta oblicua (y en X) | — (identidad) | Tensión uniforme a través de la junta: σn y τ exactos |
| Junta por los lados | — (identidad) | Igual a la junta de la 015 a redondeo |
| Sólido rígido, junta muy rígida, junta no instalada | — (identidad) | Sin fuerzas; el medio continuo; la malla sin junta |
| Referencia y Rust | — (identidad) | Mismos resultados hasta el redondeo |

## Requisitos no funcionales

- El patrón de rigidez, fijo dentro de un análisis (D10); `rust/` y el núcleo, sin cambios.
- Una única tolerancia geométrica, documentada (D4).
- Una red de juntas XFEM se mide y se anota (D19). Sin dependencias nuevas.

## Casos límite

| Caso | Qué hace (decisión) |
|---|---|
| Junta por un nudo, sobre un lado o a ε de un nudo | D4: el nudo está sobre ella; el lado es la junta de la 015 |
| Astilla de elemento | D4: el trozo pequeño se une al mayor |
| Dos juntas casi paralelas en un elemento | Tres trozos o una astilla (D2, D4) |
| Tres juntas en un elemento; cruce en un nudo | D2: un trozo más por cada una |
| Junta que termina sobre un lado, en un nudo o dentro de un elemento | D3: acaba en el lado |
| Junta que corta el contorno externo, una excavación | D16 (sobre el exterior, error); D9 y D10 |
| Revestimiento cortado | Fuera (D1) |
| Elemento cortado que se excava | D9 |
| T6 cortado; lado curvo cortado | D5 |
| Junta abierta en toda su longitud: bloque suelto | Como en la 015: lo dice la comprobación de piezas del motor |

## Fuera de alcance

- La propagación de grietas y la punta singular (B01 ec. 10–11; Belytschko y Black 1999).
- El agua, la consolidación, los drenes y el dinámico con XFEM: borrador 036.
- La axisimetría, los cuadriláteros, el bulón que cruza una junta XFEM y el revestimiento cortado.
- Juntas ubicuas como ley de material (la 025).

## Criterios de finalización

> Marcados el 2026-12-31 (spec 039, 031-01 y 031-02) con la evidencia que ya había: la spec no se reabre.

- [x] Decisiones aprobadas por la propietaria: D1–D25, el 2026-12-17 (la cabecera)
- [x] Todos los RF con su test en verde, y la regla 7 en la opción nueva: uno a uno en la tabla de abajo; el RF-10
      (la reducción de las juntas XFEM en el SSR), que se cerró sin test propio, lo tiene desde la v0.0.191 (031-11)
- [x] 081 a 083 dentro de las tolerancias de sus casos de la 015, con la malla fijada por su estudio
      (regla 9): `test_cases_081_083_v0142.py`; el 081, desde la v0.0.143 con 100 × 352
- [x] Las identidades, en verde y con dientes; referencia y Rust idénticas: `test_xfem_v0139.py` (`TestIdentities`,
      `test_rust_is_the_reference`)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú: `test_gui_xfem_v0141.py`
- [x] Changelog con lo encontrado; fichas con su «Seguimiento»: v0.0.139 a v0.0.143; STR-06, -27, -28 y XFM-01 a -16

Las referencias T00 y T13 son de la carpeta C del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/C_teoria/`); M04a, M20 y M26, de la carpeta
B (`modelo/`). El borrador de alcance (2026-11-23), con sus doce dudas, queda en el historial de este
archivo y, en lo que no es de esta spec, en el borrador 036.

## Los RF, uno a uno (2026-12-15)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: una copia por trozo del soporte, T3 y T6 | `mesh/xfem.py`, `model/xfem.py`; `test_xfem_v0139::TestThePatch`, `TestIdentities` |
| RF-2 | Hecho: X, T y extremos en otra junta con la misma regla; una junta sobre el contorno exterior, error | `TestTheGeometry::test_a_crossing_in_x…`, `test_two_joints_in_x`, `test_a_joint_on_the_outer_boundary_is_refused` |
| RF-3 | Hecho: la punta acaba en el último lado; la longitud representada, en el informe | `test_a_tip_stops_at_the_last_side…`; `test_xfem_model_v0140::TestTheReport` |
| RF-4 | Hecho: τ = 10⁻⁴, que mueve el número; la junta por un lado = la de la 015 | `test_tau_joins_a_sliver_and_moves_the_number`, `test_the_joint_along_the_sides_is_the_joint_of_spec_015` |
| RF-5 | Hecho: subtriángulos (1 y 3 puntos) y Newton-Cotes por tramo | `TestThePatch`, `test_the_self_weight_with_six_nodes` |
| RF-6 | Hecho: las leyes de la 015 (`update_point`) | caso 083 (`test_cases_081_083_v0142::TestCase083`) |
| RF-7 | Hecho: los valores de la 015 por punto, en el `.h5`, la tabla y el gráfico | `TestTheResults` |
| RF-8 | Hecho: trazo discontinuo y anillos en los nudos con copias | `test_gui_xfem_v0141::TestTheCanvas` |
| RF-9 | Hecho: por junta y por red, en los diálogos y las operaciones | `test_xfem_model_v0140::TestTheModel`, `test_gui_xfem_v0141::TestTheDialogs` |
| RF-10 | Hecho: la regla de la 015 por propiedad (los tramos usan las leyes reducidas del SSR) | `strength_reduction.trial_model` (sin test propio del SSR con XFEM: el factor de un SSR con juntas XFEM no tiene caso con solución) |
| RF-11 | Hecho: el elemento cortado que se excava | `test_a_cut_element_excavated_with_the_joint_not_installed` |
| RF-12 | Hecho: agua, dinámico, acoplado, térmico, axisimetría, cuadriláteros, bulones, infinitos, probabilístico, negados | `TestTheRules`, `test_xfem_with_quadrilaterals_is_refused`; `test_engine_input_v002` |
| RF-13 | Hecho: el motor recibe puntos y tramos; Rust = referencia | `test_rust_is_the_reference` |
| RF-14 | Hecho: la elección mueve la discretización y el número; τ también; textos en español, opciones en menús | `test_rule_7_the_choice_moves_the_number`, `test_tau_…`, `test_gui_xfem_v0141` |
