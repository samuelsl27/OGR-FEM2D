# Spec 009 — Reducción de resistencia al corte (SSR)

> **Revisada (2026-12-05) y aprobada por la propietaria el mismo día, con D1–D17.** Fase 2 del plan de desarrollo
> (`spec/constitution/plan_de_desarrollo.md`, «Spec 009 — Reducción de resistencia al corte
> (SSR)»). Solo el **qué** y el **porqué**; el cómo, en `plan.md`, y las tareas, en `tasks.md`. Las
> dudas del borrador (2026-11-23) son ahora las decisiones **D1–D17** (al final), cada
> una con su porqué y, donde la hay, su fuente leída. Versiones (D17): **v0.0.26** (parte
> A, el SSR en el motor), **v0.0.27** (parte B, el modelo, los resultados y las operaciones),
> **v0.0.28** (parte C, la interfaz) y **v0.0.29** (parte D, los casos medidos y el cierre).
>
> **Cerrada el 2026-12-06 por la propietaria**, con las tareas T0 a T23 hechas (v0.0.26 a v0.0.28 y
> v0.0.30: la v0.0.29 fue la parte del solver de la 011, entre las partes C y D) y todos los
> criterios de finalización marcados; la CI de `3fa79ab`, en verde en las tres plataformas (run
> 47652145592). Lo que se decidió con ella durante la spec, fuera de D1–D18: el pool de procesos que
> cabe en la memoria, se recupera si se rompe y usa un hilo de BLAS (v0.0.30); la malla de los
> taludes, la más fina de su estudio (H/20) y no la más gruesa que cumplía. Lo que deja a otras: la
> robustez con ψ < φ (con ψ = 0 no hay factor), a la 011; SLP-12 y `TI-GRAV`, a la 010.

## La revisión (2026-12-05)

- [x] **Contrastada con el código y con las specs cerradas desde el borrador** (007, cerrada el
  2026-11-29; 008, cerrada el 2026-12-05). Lo que hay hoy:
  - **Ningún rastro del SSR en el código.** El contrato de ley trae `replace(**cambios)` «para el
    SSR de la spec 009» (`engine/reference/laws.py`, 008 D1), y nada más: ni regla de reducción, ni
    bucle de pruebas, ni casilla por material, ni ajustes, ni áreas;
  - **el criterio de rotura de cada prueba ya existe**: una fase no converge cuando un incremento
    sigue sin converger tras las particiones permitidas (007, D2), y el error dice hasta qué factor
    llegó (`reached`) y el incremento más pequeño probado (`smallest`). Los ajustes (tolerancia
    1e-7, 20 escalones, 50 iteraciones, 4 particiones, búsqueda lineal) viven en el modelo y van con
    el resultado (`docs/motor/convergencia.md`);
  - **las leyes que se reducen**: Mohr-Coulomb (con corte a tracción y residual frágil),
    Drucker-Prager (tres ajustes) y Hoek-Brown generalizado (con residual), todas en el modelo, en
    el archivo (versión 3) y en la interfaz (008). La caída frágil la decide el solver, con una
    marca por punto que es estado del cálculo (008, D5 bis), y el resultado frágil depende de la
    malla;
  - **cada fase arranca del estado del final de la anterior** (`analysis.stages`), y una fase cuyos
    datos son los de la anterior no se resuelve (008, D14). La carga de una fase es lo que falta
    entre las fuerzas internas de sus tensiones de partida y la carga total
    (`solver.solve_stage`), y el criterio de convergencia divide el residuo por la norma de esa
    carga. Una prueba del SSR cambia la resistencia y no la carga: ninguno de los dos caminos le
    sirve tal cual (D4);
  - **la tensión inicial**: campo constante o gravitatorio con **superficie y estratos
    horizontales** (`engine/initial_stress.py`, `model/field.py`); el peso, como fuerza de masa
    desde cero con la carga inicial `body_force` (004, D11). La gravitatoria con la superficie real
    (`TI-GRAV`), que la 004 mandó aquí (su D14), **no está** (D13);
  - **resultados**: `gamma_max` (deformación de corte máxima) ya está en el catálogo
    (`results/quantities.py`); **no hay vectores de desplazamiento ni malla deformada** en la
    interpretación, ni ningún gráfico. `ogr_ui.xy_chart` (paquete hermano, ADR-0005) da un gráfico
    x–y; matplotlib ya es dependencia. El `.h5` se organiza por fases (`/stages/NNNN`,
    `format_version` 1), con grupos opcionales que no cambian la versión (`/failed`, 007);
  - **los contornos del modelo** son de cuatro clases (externo, material, excavación, fase): no hay
    ninguna para un área que no forme parte de la malla (D12);
  - el motor por defecto es el de Rust; las leyes cruzan la frontera como una fila de la tabla de
    materiales, así que **una ley reducida es otra fila con otros números y no toca `rust/`**.
- [x] **Mirados el núcleo (v0.2.13) y OGR Slip2D.** Nada del algoritmo (Slip2D es de equilibrio
  límite). `ogr_core.materials.GeneralizedHoekBrown` tiene la envolvente τ(σ'n) de Balmer, que
  haría falta si Hoek-Brown se reduce como en Hammah et al. (2005) (D9);
  `ogr_core.loads.overburden` es la columna de suelo sobre un punto de un proyecto de Slip2D, no
  de este modelo (D13). **No hay nada que pedir al núcleo para esta spec.** Slip2D sirve de
  **comparación independiente**: sus casos 001 (ACADS 1a) y 004 (Arai y Tagyo ej. 1) son los
  modelos de SLP-01 y SLP-10, y su servidor MCP calcula el FS de equilibrio límite en el mismo
  modelo.
- [x] **Fuentes buscadas y leídas** (2026-12-05; detalle con página y ecuación en `plan.md`,
  «Formulación»). Bajadas de repositorios abiertos y ordenadas en
  `Referencias/Bibliografia/07_Reduccion_de_resistencia/` (tarea T0), con su ficha en `00_LEEME.md`:
  - **Griffiths y Lane (1999)**, *Géotechnique* 49(3), 387–403, **leído entero**: la definición
    (ecs. 4–5, c/F y arctan(tan φ/F), «exactly the same as … limit equilibrium»), la rotura como no
    convergencia con un techo de iteraciones (pág. 391), cada factor «a completely independent
    analysis», el peso cargado de una vez sobre el talud sin tensiones y que el factor «appears
    unaffected» por la forma de cargarlo con Mohr-Coulomb (pág. 390), ψ = 0, sin corte a tracción,
    y seis ejemplos con sus datos (ej. 1: 2:1, φ = 20°, c/γH = 0.05, FS ≈ 1.4 frente a 1.380 de
    Bishop y Morgenstern; ej. 3: arcilla φu = 0, Taylor 1.47);
  - **Sysala et al. (2021)**, *IJNAMG* 45, 2388–2407 (arXiv 2101.01005): el factor como **el
    máximo λ con solución** (§3), su **monotonía** (lema 3.1: si hay solución para λ̄, la hay para
    todo λ < λ̄, que es lo que justifica bisecar), las dos reglas de la dilatancia (ecs. 2.1 y 2.2),
    las variantes de Davis y el talud de Tschuchnigg et al. (2015): asociado 1.51–1.52 con tres
    programas; **con ψ = 0, 1.27–1.35 sin un valor único y dependiente de la malla** (tabla 1);
  - **Matsui y San (1992)** (ec. 2, la misma reducción; su rotura es una banda de corte del 15 %,
    no la no convergencia) y **Ugai (1989)** (ec. 4; el F crece desde un estado elástico y compara
    **dos maneras de devolver a la superficie reducida una tensión que queda fuera**, con
    resultados «casi idénticos»: es la situación de D4);
  - **Hammah et al. (2004, 2005)**: el SSR de Hoek-Brown generalizado como envolvente τ/F
    reajustada a un GHB por mínimos cuadrados con σci/F y D = 0 (2005, ecs. 6–9); el rango del
    ajuste depende del σ3 máximo del talud, que no se dice cómo se obtiene;
  - **Farnsworth (2015)**, tesis de Colorado School of Mines: el algoritmo del programa de Griffiths,
    subida por pasos y bisección entre el mayor que converge y el menor que no (pág. 14);
  - He et al. (2019, el criterio de rotura mueve F de 1.05 a 1.12 en el talud de Dawson), Zhang et
    al. (2022, corte a tracción con resistencia nula), Swan y Seo (1999), Dhauri (2025), Naeij et
    al. (manuscrito sin revista confirmada) y Sysala et al. (2025): secundarias.
  - **Siguen sin conseguirse** (de pago; «Fuentes por conseguir»): Dawson, Roth y Drescher (1999),
    la única que citaba el borrador; Zienkiewicz, Humpheson y Lewis (1975); Tschuchnigg et al.
    (2015, partes I y II); Benz et al. (2008); Li, Merifield y Lyamin (2008); Chen (1975); Cheng et
    al. (2007). **Ninguna bloquea** con las decisiones tomadas (D9 deja Hoek-Brown fuera hasta
    tener Benz et al.).
- [x] **Documentación de referencia releída** (solo para entender el comportamiento; la regla de
  no copiar su texto ni nombrarla en el código sigue): el algoritmo del programa de referencia
  (estimación 1, paso automático, tolerancia 0.01, el crítico es el menor del último par) no cita
  fuente y las secuencias observadas no son una bisección pura (P05: entre 1.00 y 1.05 probó 1.01);
  su área de búsqueda **vuelve elásticos los elementos que quedan enteros fuera** (la exclusión, al
  revés); por defecto reduce la tracción y la dilatancia (ψ como tan ψ/F) y no reduce juntas ni
  soporte; su «reducir iteraciones tras la rotura» viene activada y la propia ayuda admite que puede
  mover el número; el SSR va solo en la última fase. La documentación de Itasca es la única con
  citas: bisección «similar to Dawson, Roth and Drescher (1999)», **cada prueba parte del mismo
  estado guardado**, c/F y arctan(tan φ/F), la tracción solo si se pide, la dilatancia sin dividir
  pero nunca mayor que φ reducido, y el ablandamiento de Hoek-Brown **desactivado** durante la
  búsqueda porque su parámetro de evolución queda mal definido.
- [x] **Fichas releídas** (su «Seguimiento», vacío; detalle en `plan.md`, «Casos»):
  - **SLP-12 no puede cerrar esta spec**: necesita el nivel freático de la 010, que ya lo tiene en
    su cierre. Su pareja sin agua es **SLP-10** (Arai y Tagyo, ej. 1, el caso 004 de Slip2D);
  - SLP-21/87 (Prandtl, φ = 0, presión flexible) y SLP-20/86 (la carga en la coronación de Chen y
    Shao): sin peso, F = 1 exacto. La de SLP-20 necesita Chen o Chen y Shao, que no están;
  - SLP-60 (Hoek-Brown) no da σci ni D; SLP-56 a 58 (Pruska 2003) son comparación; SLP-59, 61 y 65
    no dan coordenadas utilizables; SLP-62 compara dos programas que difieren ×1.9; SLP-74 compara
    con un círculo prefijado; **SLP-47 queda un 9 % por debajo de Taylor, que con φ = 0 es una cota
    superior** (anomalía, regla 6: anotada en la ficha, sin explicación);
  - **recuento propio sobre la tabla del índice**: 155 casos piden SSR; sin agua, juntas ni soporte,
    58; de ellos, **40 VER-SLP se alcanzan con la 008 y esta spec**. Solo cinco (SLP-20, 21, 86, 87
    y STR-17) no piden `TI-GRAV`.
- [x] **El hallazgo que viene de la 007 y de la 011**: con ψ < φ el problema está mal planteado y
  el motor puede no converger sin estar en colapso (007, RF-8; `docs/motor/convergencia.md`); y con
  flujo asociado y mallas finas, las zapatas en faja agotan las particiones ya sobre la meseta
  (casos 013 y 014). **El SSR toma la no convergencia por rotura**: con ψ < φ puede dar un factor
  bajo por robustez, no por colapso (D7). Griffiths y Lane resolvían con el algoritmo
  viscoplástico, el que la spec 011 tiene como remedio.
- [x] Las dudas, convertidas en decisiones (D1–D17), **aprobadas por la propietaria el 2026-12-05**.

## Depende de

- **Spec 007**: el criterio de no convergencia de cada prueba (D2), los ajustes del cálculo y su
  sitio junto al resultado.
- **Spec 008**: las leyes y su copia (`replace`), la caída frágil del solver, el aviso de ψ < φ
  (D6) y el de la ley frágil (D5 bis).
- **Spec 004**: el modelo, el archivo y la edición; las cargas repartidas (C-DIST) de los casos sin
  peso; la carga inicial `body_force` de los taludes.
- **Spec 005**: el `.h5` con la huella, la recuperación en los nudos, `gamma_max`, las consultas.
- **Spec 006**: el cálculo en un subproceso cancelable con progreso, el servidor MCP, la ventana de
  interpretación.
- **Ya no depende de**: la tensión gravitatoria con la superficie real (`TI-GRAV`), que se propone
  pasar a la 010 (D13).

## Contexto y objetivo

Es la función que más casos pide: 155 de los 274 exigen SSR. El método reduce las resistencias por
un factor de prueba F hasta que el modelo deja de tener solución; el mayor F con solución es el
factor de seguridad, definido como en el equilibrio límite (Griffiths y Lane 1999, pág. 390).
Ninguno de los 46 manuales de teoría del programa de referencia describe el algoritmo; ahora hay
fuentes leídas para la definición, el criterio de rotura, la monotonía que justifica la búsqueda y
las reglas de la dilatancia, y comparaciones publicadas con datos completos.

El objetivo es el factor crítico de un modelo, con el criterio de rotura de la 007, con control de
qué materiales se reducen, con un área de búsqueda o de exclusión, y con los resultados que permiten
juzgar el mecanismo: la deformación de corte máxima, los desplazamientos y la curva del factor
frente al desplazamiento máximo.

## Usuarios / actores

- **Ingeniero de taludes**, que necesita el factor de seguridad y el mecanismo.
- **Docente**, que compara el SSR con el equilibrio límite de OGR Slip2D en el mismo modelo.
- **Agente vía MCP**, que lanza el SSR y lee la tabla de pruebas.

## Historias de usuario

- H1: Como ingeniero quiero el factor de reducción crítico de un talud y su mecanismo de rotura,
  para comparar con el factor de seguridad de equilibrio límite.
- H2: Como ingeniero quiero ver qué resistencias se han reducido y cuáles no, material por material,
  para no tomar por bueno un factor que dependa de una casilla olvidada (P21).
- H3: Como ingeniero quiero restringir el SSR a una zona o excluir otra, para estudiar un mecanismo
  concreto o evitar uno superficial sin interés.
- H4: Como ingeniero quiero la curva del factor frente al desplazamiento máximo, con las pruebas
  convergidas y las que no, para juzgar si el colapso está bien definido.

## Requisitos funcionales (EARS)

**Algoritmo**

- RF-1: CUANDO se pide SSR, EL SISTEMA busca el factor crítico resolviendo la fase del SSR con las
  resistencias de los materiales marcados reducidas por factores de prueba (D5, D6, D8, D10),
  acotándolo entre un factor que converge y otro que no y biseca hasta la tolerancia (D1).
- RF-2: EL SISTEMA ofrece la búsqueda (D1) y el barrido con paso fijo hasta un factor final (D2),
  desde una estimación inicial, y encuentra factores menores que 1.
- RF-3: Cada prueba usa el criterio de no convergencia de la 007 con los ajustes del cálculo del
  modelo (D3); el resultado dice el criterio, los ajustes y la tolerancia de la búsqueda
  (regla 12).
- RF-4: SI ninguna prueba converge hasta el factor mínimo, ENTONCES EL SISTEMA lo dice y no da un
  factor; SI todas convergen hasta el factor máximo, ENTONCES da ese factor como cota inferior y lo
  dice; SI se agotan las pruebas permitidas, ENTONCES da el intervalo alcanzado y lo dice.
- RF-5: Cada prueba parte del mismo estado, el del final de la fase anterior a la del SSR calculado
  sin reducir, y su resultado no depende del orden de las pruebas (D4).

**Qué se reduce**

- RF-6: EL SISTEMA reduce, por material, los parámetros de resistencia de cada ley con la regla de
  D5 (Mohr-Coulomb), D6 (dilatancia), D8 (Drucker-Prager) y D10 (residual); los materiales
  elásticos y los no marcados no se reducen (D11); el resultado lista qué se redujo y cómo.
- RF-7: SI un material marcado es de Hoek-Brown, ENTONCES EL SISTEMA no calcula el SSR y dice por
  qué (D9).
- RF-8: CUANDO un material reducido tiene ψ < φ o valores residuales, EL SISTEMA lo avisa junto al
  factor, con lo que significa para él (D7, D10).

**Áreas**

- RF-9: CUANDO el usuario define áreas de búsqueda (o de exclusión), EL SISTEMA da a los elementos
  que quedan enteros fuera de todas (o enteros dentro de alguna) una copia elástica de su material
  en las pruebas, y solo en ellas; el resultado lo dice y las dibuja (D12).

**Resultados**

- RF-10: EL SISTEMA guarda el factor crítico, el intervalo final y la tabla de pruebas (factor,
  converge o no, hasta dónde llegó, desplazamiento máximo, iteraciones, incrementos), y los campos
  de cada prueba que converge en `modelo.h5` con la huella (D14).
- RF-11: EL SISTEMA dibuja, para cada prueba convergida, la deformación de corte máxima y los
  vectores de desplazamiento, y la curva del factor frente al desplazamiento máximo con las pruebas
  que convergen y las que no; por defecto, la del factor crítico (D14).

**El modelo y las operaciones**

- RF-12: La casilla del SSR por material, los ajustes del SSR y las áreas viven en el modelo y en el
  archivo, cambian la huella y se editan por operaciones, desde la ventana, la línea de órdenes y el
  servidor MCP (D15).

**Reglas transversales**

- RF-13: La búsqueda y las reglas de reducción tienen su referencia en Python; el motor recibe las
  leyes reducidas como datos y no conoce la interfaz (regla 11); el cálculo es cancelable y
  muestra el progreso por prueba.

## Validación numérica

Se proponen **seis casos nuevos** (D16), escritos con su tolerancia y su estudio de malla **antes
de medir**, y las identidades en la suite. Los valores numéricos, comprobados aparte el 2026-12-05.

| Caso | Fuente | Qué valida | Tipo |
|---|---|---|---|
| **016**, zapata de Prandtl con **presión**, φ = 0 (SLP-21): q = q_c → F = 1; q = 1.25 q_c → F = 0.8 | Prandtl (1921), a través de dSN §7.5.4 y §8.4.3 (la del caso 013) y de Davis y Selvadurai (2002), ec. (5.33). Con φ = 0 la carga límite es lineal en c: **F = q_lim / q exacto** | La búsqueda, el criterio de rotura y **F < 1** (RF-1 a RF-4); la identidad F · q = q_lim con la carga límite de la misma malla por escalones | analítica |
| **017**, zapata c–φ **asociada** (φ = ψ = 20°) con q = q_lim / 1.5 | Prandtl, N_c(20°) = 14.83 (la del caso 014): F resuelve (c/F) N_c(arctan(tan φ / F)) = q → **F = 1.2195** (con q_lim/1.25, 1.1122) | Que **se reducen c y tan φ a la vez** (reducir solo c daría 1.5; regla 7) | analítica |
| **018**, talud de arcilla homogéneo, φu = 0, 2:1, D = 2, cu/γH = 0.25 (Griffiths y Lane, ej. 3) | Taylor (1937), **1.47**, a través de Griffiths y Lane (1999), págs. 395–396 (figs. 7 y 10) | El SSR con peso, sin el problema de la dilatancia (Tresca es asociado) | publicada |
| **019**, talud 2:1, φ = 20°, c/γH = 0.05, D = 1 (Griffiths y Lane, ej. 1), **asociado** | Bishop y Morgenstern (1960), **1.380**, a través de Griffiths y Lane (1999), pág. 392 | El SSR con c y φ y peso. Con ψ = 0 (lo del artículo, FS ≈ 1.4), **medido y anotado, no criterio** (D7) | publicada (equilibrio límite) |
| **020**, ACADS 1(a) (SLP-01) | Giam y Donald (1989): árbitro 1.00, media de 33 programas 0.991 | El caso del plan; con OGR Slip2D en el mismo modelo como comparación independiente | comparación (equilibrio límite) |
| **021**, Arai y Tagyo (1985), ej. 1, seco (SLP-10, en lugar de SLP-12) | Arai y Tagyo (1985): Bishop 1.451 | Ídem; aísla el agua de SLP-12, que pasa a la 010 | comparación (equilibrio límite) |

**Identidades** (en la suite, con mallas pequeñas): la escala (con c/k y tan φ/k, el factor sale
F/k); la semejanza (γ, c y E por k, el mismo F); Mohr-Coulomb asociado igual a Drucker-Prager con el
ajuste de deformación plana (dSN 6.124; Drucker y Prager 1952, ec. 10); un material no marcado o
elástico fuera del mecanismo no mueve F, y dentro lo sube; un área de búsqueda que contiene el
mecanismo no mueve F; el peso en 1 o en 20 escalones da el mismo F con flujo asociado (Griffiths y
Lane, pág. 390 y fig. 3); el orden de las pruebas no cambia ninguna.

**Lo que no es validación y se mide igual**: el talud de Tschuchnigg (45°, φ = 45°, c = 6 kPa) con
ψ = 0, para mostrar si aquí también se pierde el número único (Sysala et al. 2021, tabla 1); y la
sensibilidad de F a las iteraciones y a las particiones en los casos 018 y 019.

Ojo: en 019, 020 y 021 la referencia es un factor de equilibrio límite; el SSR y el equilibrio
límite no tienen por qué coincidir, y la tolerancia de cada caso se justifica en su `caso.md`
antes de medir (se proponen 2 % en 016 y 017, como 013 y 014; 3 % en 018 y 019; en 020 y 021, la
de Slip2D en ese caso más la diferencia entre los dos métodos que se escriba antes de medir).

## Fuentes por conseguir

Para pedir por la biblioteca de la UPCT, en orden de utilidad:

- **Benz, Schwab, Kauther y Vermeer (2008)**, *IJRMMS* 45(2), 210–222: Hoek-Brown con el factor de
  resistencia dentro del criterio. **Con ella se abriría D9.**
- **Dawson, Roth y Drescher (1999)**, *Géotechnique* 49(6), 835–840: la bisección, la comparación
  con el análisis límite y el efecto de ψ.
- **Tschuchnigg, Schweiger y Sloan (2015)**, *Comput. Geotech.* 70, partes I (169–177) y II
  (178–189): SSR con flujo no asociado y análisis límite.
- **Chen (1975)**, *Limit Analysis and Soil Plasticity* (ya pedida por la 008): la cota superior de
  espiral logarítmica, que daría una referencia rigurosa a cualquier talud homogéneo.
- Zienkiewicz, Humpheson y Lewis (1975), *Géotechnique* 25(4), 671–689: el origen del método.
- Li, Merifield y Lyamin (2008), *IJRMMS* 45(5), 689–700 (SLP-60); Cheng, Lansivaara y Wei (2007),
  *Comput. Geotech.* 34, 137–150; Chen y Shao (1988) (SLP-20); Davis (1968); Sloan y Randolph
  (1982).
- **De acceso abierto, pero la descarga automática está bloqueada** (hay que bajarlos desde el
  navegador): Oberhollenzer, Tschuchnigg y Schweiger (2018), *JRMGE* 10(6), 1091–1101 (la tensión
  inicial no afecta al factor con Mohr-Coulomb); Rafiei Renani y Martin (2020), *JRMGE* 12(3),
  473–483 (ablandamiento).
- Giam y Donald (1989) y Arai y Tagyo (1985): las tiene leídas OGR Slip2D (sus casos 001 y 004).

## Requisitos no funcionales

- Un SSR son de seis a quince análisis no lineales de una fase. El coste se mide en los casos y se
  anota para la 011; los casos que tarden van al banco, y en la suite quedan las identidades.
- Las pruebas son independientes del orden en que se calculan (RF-5); la tabla de pruebas y el
  factor son los mismos, bit a bit, con progreso y sin él, **y con cualquier número de procesos**
  (D18).

## Casos límite

- Modelo estable para cualquier factor (sin peso ni carga, o todo elástico): no hay SSR que hacer, y
  se dice.
- Inestable sin reducir (F < 1): la búsqueda baja (D1).
- Material con cohesión nula y φ = 0 (no tiene resistencia que reducir): se rechaza con su motivo.
- Tresca puro (φ = 0): solo se reduce c; ψ = 0 es asociado.
- Rotura local superficial sin interés (lo que motiva el área de exclusión).
- Dos factores de prueba que quedan a menos de la tolerancia: la búsqueda para.
- Modelo con varias fases: el SSR va en una, por defecto la última (D4).
- Ningún material marcado: no hay SSR que hacer, y se dice.

## Fuera de alcance

- **Hoek-Brown en el SSR** hasta tener Benz et al. (2008) (D9).
- **La tensión gravitatoria con la superficie real** (`TI-GRAV`), a la 010 (D13).
- Las reglas de Davis (SSR «asociado con resistencia equivalente») y cualquier regularización de
  ψ < φ (la 011).
- Reducción de juntas, interfaces y soporte (fase 3; aquí solo queda previsto en el resultado: qué
  se redujo).
- Presiones del flujo en el SSR (fase 4); las hidrostáticas son de la 010, que las mantendrá fijas
  durante la búsqueda.
- Grieta de tracción, sismo, curva potencial y propiedades variables (spec 020).
- «Reducir iteraciones tras la rotura» y cualquier atajo que mueva el número sin fuente (D3).
- SSR probabilístico (fase 6).

## Criterios de finalización

- [x] Todos los RF con su test en verde (uno a uno, en `CHANGELOG_v0.0.30.md`, T23; suite entera
      en verde)
- [x] Los casos 016 a 021 dentro de la tolerancia fijada antes de medir, con su estudio de malla (el
      banco, 6 de 6; la malla de los taludes, la más fina de su estudio por decisión de la
      propietaria del 2026-12-06)
- [x] Algoritmo y reglas de reducción documentados con su fuente (`docs/motor/reduccion.md`)
- [x] Lo que se reduce y lo que no, los ajustes y los avisos, mostrados con el resultado (regla 12)
- [x] Todo texto nuevo con traducción española y toda acción nueva en un menú (los censos de la
      suite)
- [x] Changelog de cada versión registrando qué se encontró (v0.0.26 a v0.0.28 y v0.0.30)
- [x] Las fichas de los casos usados, con su «Seguimiento» (SLP-01, 10, 12, 21, 47 y 87); la 010
      con SLP-12 y `TI-GRAV` (su «Antes de abrirla»)

## Decisiones (propuestas y aprobadas por la propietaria el 2026-12-05)

G&L es Griffiths y Lane (1999); dSN, de Souza Neto, Perić y Owen (2008). Las referencias P05, P10,
P21, P22, M28 y D01 son del análisis de interfaz
(`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`).

| # | Duda del borrador | Decisión | Por qué |
|---|---|---|---|
| D1 | Duda 6 de S06: el algoritmo; la tolerancia | **Acotar y bisecar.** Primera prueba en la estimación (**1.0**). Si converge, se sube de **0.5** en 0.5 hasta la primera que no converge; si no converge, se baja a la **mitad** cada vez hasta la primera que converge. Después, **bisección** entre el mayor F que converge y el menor que no, hasta que su diferencia es **≤ 0.01** (absoluta). **El factor crítico es el mayor F que converge**, y el resultado da además el intervalo. Límites: F entre **0.01 y 100**, como mucho **40 pruebas**. Los cinco valores son ajustes del modelo, con su defecto a la vista (regla 12) y su test que mueve el número (regla 7) | La monotonía (Sysala et al. 2021, lema 3.1) justifica la bisección; el algoritmo es el de Farnsworth (2015, pág. 14) y el que Itasca atribuye a Dawson et al. (1999). Dar el mayor convergido es lo conservador: G&L dan el primero que no converge (1.4 con 1.35 convergido), Hammah et al. (2004) el último convergido, Sysala el supremo; con el intervalo, nadie lo confunde. La tolerancia 0.01 es la del programa de referencia (D01) y la resolución de G&L era 0.05; los casos usan una más fina (D16) |
| D2 | Barrido con paso fijo | **Sí, como segundo modo**: de la estimación a un factor final con un paso fijo, todas las pruebas, para dibujar la curva (H4). El crítico, el mayor convergido antes del primero que no converge | Es lo que hacen G&L (tabla 2) y la curva de RF-11; sin él la curva solo tiene los puntos de la bisección |
| D3 | Duda 8: el criterio de rotura de cada prueba; «acelerar tras la rotura» | **La no convergencia de la 007** (D2 de la 007), **con los ajustes del cálculo del modelo**, los mismos que el resto de fases. El salto del desplazamiento y la continuidad de la zona plástica **no deciden**: se ven en la curva y en el dibujo. **Sin «acelerar tras la rotura»** ni ningún atajo | Es la única definición con fuente (dSN §7.5.3; G&L pág. 391: «no stress distribution can be found that is simultaneously able to satisfy both the Mohr–Coulomb failure criterion and global equilibrium»). He et al. (2019) muestran que el criterio mueve F (1.05 a 1.12): por eso se elige uno y va con el resultado. La opción del programa de referencia admite en su ayuda que puede mover el número, y no tiene fuente (regla 7) |
| D4 | De qué estado parte cada prueba; varias fases; tensión inicial fuera de la superficie reducida | **El SSR va en una fase, por defecto la última** (cualquiera, a elección). Las fases anteriores se calculan **una vez**, sin reducir; **cada prueba resuelve otra vez esa fase** con las leyes reducidas, **desde el estado del final de la anterior** (tensiones, desplazamientos y marcas frágiles), aunque sus datos sean los de la anterior. Antes de empezar, **las tensiones de partida que quedan fuera de la superficie reducida se devuelven a ella** con la propia ley reducida (un incremento de deformación nulo), y el desequilibrio que eso deja entra en la carga de la fase, que se aplica por escalones como cualquier otra. Las fases posteriores a la del SSR se calculan como siempre. El motor no cambia en `rust/` | Que cada prueba parta del mismo estado hace el resultado independiente del orden (RNF; Itasca: «each factor of safety calculation stage starts from the "FOS-Init.sav" state»; G&L: «a completely independent analysis»). Devolver la tensión a la superficie reducida es lo que hace Ugai (1989, fig. 1), que compara dos maneras y encuentra resultados casi idénticos; meter el desequilibrio en la carga por escalones evita que la primera iteración cargue de golpe un desequilibrio que la partición no puede repartir. Con el peso cargado desde cero en la fase del SSR (G&L), no hay nada que devolver. **Por medir en la parte A** (anomalía vigilada): en una fase que no cambia nada, la norma del criterio de convergencia es solo ese desequilibrio |
| D5 | Mohr-Coulomb; tracción | **c/F y arctan(tan φ/F)**, en pico y en residual (D10). **El corte a tracción también: σt/F**, siempre (no hay opción). *Corregido por la propietaria el 2026-12-05 (hallado en la T1)*: **σt / max(F, 1)**; con F < 1 el corte queda como está, porque σt/F pasaría por encima del vértice, que no se mueve, y la 008 lo rechaza (D3) | G&L ecs. (4)–(5); Matsui y San (1992), ec. (2); Ugai (1989), ec. (4). Para la tracción **no hay fuente leída**: se reduce porque es una resistencia del material, como el programa de referencia por defecto (D01) e Itasca cuando se pide (ec. 3); como c/F · cot(φ_F) = c cot φ, el corte sigue dentro de su rango de la 008 (D3). Sin límite (el defecto de la 008), no hay nada que reducir |
| D6 | Duda: la dilatancia | **arctan(tan ψ / F)**, siempre (no hay opción). Con ψ = φ sigue asociado; con ψ = 0 sigue en 0; ψ_F ≤ φ_F siempre | Sysala et al. (2021), ec. (2.1), la regla de su SSR, y la del programa de referencia (T07c §4). La otra (ec. 2.2: ψ fijo hasta que φ_F lo alcanza, la de Itasca) da lo mismo en los dos extremos, que son los que validan los casos; una sola regla, sin opción que probar |
| D7 | Nueva: el SSR con ψ < φ | **Se permite**, con el aviso de la 008 (D6) **ampliado para el SSR**: el factor puede no ser único, depende de la malla, y una prueba puede no converger sin estar en colapso, así que **puede quedar por debajo del real**. **Los casos que cierran la spec son asociados** (o Tresca). G&L ej. 1 con ψ = 0 y el talud de Tschuchnigg con ψ = 0 se miden y se anotan como hallazgo. **La 011 no se adelanta**: con esas medidas se decide su orden y si su regularización entra antes de la 010 | Sysala et al. (2021), tabla 1: con ψ = 0, 1.27–1.35 «cannot be uniquely determined», frente a 1.51–1.52 asociado; 007, RF-8: el motor no converge con ψ < φ en mallas finas. Prohibirlo dejaría fuera casi todas las fichas (ψ = 0 por defecto); cerrar con ello haría depender la validación de la 011 |
| D8 | Drucker-Prager | **Se reducen c, tan φ y tan ψ como en D5 y D6, y se recalcula el ajuste del material** (η, ξ, η̄ de dSN 6.122–6.124 y 6.162–6.166). No se dividen η y ξ | Drucker y Prager (1952), ec. (10): el ajuste en deformación plana es no lineal en φ; reducir c y φ y reajustar es lo que mantiene la identidad con Mohr-Coulomb asociado (y Wang et al. 2021, solo por resumen, encuentran que así concuerda con el equilibrio límite) |
| D9 | Hoek-Brown | **Fuera de esta spec: un material de Hoek-Brown marcado para el SSR se rechaza con su motivo**, hasta conseguir Benz et al. (2008). *Alternativa*: el reajuste de Hammah et al. (2005) (τ/F de Balmer, ajustado a un GHB con σci/F y D = 0 por mínimos cuadrados), fuera del motor, con el error del ajuste y su rango junto al resultado | Hammah et al. (2005) es una aproximación con un rango de ajuste (el σ3 máximo del talud) que no dice cómo se obtiene y que mueve el número; su único caso es una comparación, con el talud descrito a 35.5° en 2004 y a 45° en 2005. La alternativa local de Itasca (Mohr-Coulomb tangente en el σ3 actual) hace la ley dependiente del estado y no cabe en el retorno implícito. Solo SLP-60 (sin σci) pide Hoek-Brown entre los 40 casos alcanzables |
| D10 | Del cierre de la 008: el material con valores residuales | **Se reducen el pico y el residual por el mismo F** (c, φ, σt, ψ), y cada prueba arranca con las marcas del estado de partida (D4): lo roto sigue roto. **Aviso** junto al factor: sin fuente, depende de la malla (008, D5 bis) y del camino | No hay convenio leído (literatura, §8 de la búsqueda); Itasca pide desactivar el ablandamiento de Hoek-Brown durante la búsqueda. Reducir los dos es lo único coherente con «reducir las resistencias del material» que no cambia la ley en silencio; el aviso de la 008 ya está y aquí se amplía. *Alternativa*: rechazar el SSR con materiales frágiles hasta la 024 |
| D11 | La casilla por material | **«Aplicar el SSR» por material, marcada por defecto** en los plásticos; los elásticos nunca se reducen (no tienen resistencia). El resultado lista los reducidos, los no marcados y los elásticos | Es la entrada mínima de H2 y del caso de la zona elástica; el defecto del programa de referencia, y el de G&L (todo se reduce) |
| D12 | Duda: el área de búsqueda y la de exclusión | **Como el programa de referencia, dicho como definición propia**: con áreas de búsqueda, los elementos que quedan **enteros fuera de todas** pasan, **solo en las pruebas**, a una copia **elástica** de su material; con áreas de exclusión, los que quedan **enteros dentro de alguna**. Las dos clases no se mezclan en un modelo. Son polígonos cerrados que **no entran en la malla**. El factor se rotula como el de esa zona con el resto elástico | No hay literatura (búsqueda, §11). Es la única regla documentada que se puede entender (M28) y la que piden los 15 casos; con «enteros fuera» un elemento cortado sigue pudiendo romper. Se valida con identidades (un área que contiene el mecanismo no mueve F; fuera del mecanismo lo sube), no con un caso |
| D13 | Duda: tensión inicial antes del SSR; `TI-GRAV` (004, D14) | **Los taludes de esta spec cargan el peso desde cero en la fase del SSR** (carga inicial `body_force`, que ya existe), como G&L. **`TI-GRAV` pasa a la 010**, donde la tensión inicial necesita además el nivel freático (la tensión efectiva por encima y por debajo). La identidad «peso como tensión inicial = peso desde cero» se escribirá allí | G&L, pág. 390: el factor «appears unaffected» por la forma de cargar el peso con Mohr-Coulomb; con flujo asociado la carga de colapso no depende del estado inicial (Oberhollenzer et al. 2018, solo por resumen). Bajo un talud, la columna de suelo no es un campo en equilibrio y pide su fuente (004, D14): no hace falta para ningún caso de esta spec |
| D14 | Los resultados | El `.h5` gana un grupo **`/ssr`** opcional (sin cambiar `format_version`): la fase, los ajustes, el factor, el intervalo, la tabla de pruebas y, **por cada prueba que converge, sus campos** como los de una fase. De una prueba que no converge, solo su fila (lo que llegó), como en la 007. **El desplazamiento de una prueba es el de la fase del SSR desde su principio.** En la interpretación: un selector de prueba (por defecto la del crítico), `gamma_max` por defecto, **vectores de desplazamiento** (nuevos) y la **curva** F–desplazamiento máximo (convergidas y no, el crítico marcado) | Lo de RF-10 y RF-11; los campos de una fase no convergida no se dan desde la 007. Medir desde el principio de la fase es lo de G&L (δmax de cada análisis); el programa de referencia resta la primera prueba porque su estado inicial no está en equilibrio |
| D15 | El modelo y el archivo | **`Material.ssr`** (bool), **`SsrSettings`** (activo, fase, modo, estimación, paso, tolerancia, factor final, límites, pruebas) y **`SsrArea`** (polígono y clase) en el modelo; **formato versión 4**, que lee la 3; la huella cambia con todo ello. Operaciones **`ssr_configure`** y **`ssr_area_set`/`ssr_area_delete`**, y `material_set` con `ssr`. `analysis_run` calcula el SSR si está activo | Como los ajustes del cálculo de la 007 (D9): viven en el modelo, en el archivo y en una operación; la versión del formato sube porque un archivo de la 3 no tiene dónde guardarlos |
| D16 | Los casos que la cierran | **016 a 021** (tabla de «Validación numérica»), con `caso.md` y `esperado.json` **escritos antes de medir** en un commit propio, la malla a `null` y en `PENDING`. **El intervalo final de la búsqueda entero dentro de la tolerancia**, con una tolerancia de búsqueda de **0.002** en los casos. Estudio de malla en cada uno, con dos familias de crecimiento (memoria «barrer los bordes de la malla»). **SLP-12, a la 010.** Las identidades, en la suite | 016 y 017 son analíticos y aprovechan las mallas y los dominios estudiados de 013 y 014 (casos nuevos: la carga es otra, regla 9); 018 y 019 son los únicos con peso y valor publicado con todos los datos que no dependen de la dilatancia; 020 y 021 son los del plan, con Slip2D al lado |
| D17 | Nueva: cómo partirla | **Cuatro partes, todas en `main`** (no tocan `rust/`): **A, v0.0.26**, el SSR en el motor (reglas, estado de partida, búsqueda, barrido) con las identidades; **B, v0.0.27**, el modelo, el archivo, las operaciones, el `.h5`, el cálculo y el informe; **C, v0.0.28**, la interfaz (diálogo, áreas, progreso, selector, vectores, curva); **D, v0.0.29**, los casos medidos, el banco y el cierre. **Entre C y D, la parte del solver de la spec 011** (decisión de la propietaria del 2026-12-05): los casos se miden con el solver que va a quedar | Como la 008: lo que no cambia ningún número primero, y cada parte cerrada y en verde. Una ley reducida es otra fila de la tabla de materiales: Rust no cambia, así que no hace falta rama. Un SSR de un caso son unas 10 pruebas, y medir las dos familias de malla con el solver de hoy, y otra vez con el nuevo, sería pagar dos veces la parte D |
| D18 | Nueva (2026-12-05, el plan de los núcleos de la propietaria): varios procesos | **Las pruebas, en varios procesos, con el resultado idéntico bit a bit a una sola.** Con W procesos, la búsqueda pide por adelantado las pruebas siguientes de su árbol de decisión (D1): al acotar, los siguientes factores hacia arriba y hacia abajo; al bisecar, los d niveles siguientes, con 2^d − 1 ≤ W. **Solo cuentan las pruebas del camino de la búsqueda en serie**: el factor, el intervalo y la tabla de pruebas son los mismos con 1 proceso que con 16, y las demás se descartan (se dice cuántas). El barrido (D2), todo a la vez. W sale del ajuste **«Procesadores a usar»**, en porcentaje de los procesadores lógicos, **por defecto el 50 %** (como OGR Slip2D), con la regla del núcleo y la etiqueta «En este equipo: n de N». Vive con los ajustes del cálculo del modelo y en su archivo (D15), **fuera de la huella**: no cambia el resultado. El conjunto de procesos (pool), con su parada, viene de `ogr_core` (pedido a OGR-Core el 2026-12-05); si no ha llegado cuando la parte B lo necesite, se para y se dice, sin copiarlo. Cada proceso resuelve en un hilo; el solver en varios hilos es de la spec 011 | Cada prueba parte del mismo estado guardado y no depende de las demás (D4, RF-5): adelantar las del árbol solo cambia el reloj. Que el número de procesos no mueva el resultado es lo que permite dejarlo fuera de la huella y de la regla 12; su test es que el resultado es el mismo y que arranca los procesos que dice (regla 7). Con 15 procesos se adelantan cuatro niveles: unas 3–4 veces menos rondas. El perfil de una fase plástica (caso 014, 2940 T6) da la factorización de SuperLU en el 51 % y la integración en Rust en el 3.5 %: el reparto por hilos dentro de una prueba es del solver (011), no de esta spec |

### Consecuencias en el resto del proyecto

- **Spec 010**: recibe SLP-12 (ya lo contaba) y `TI-GRAV` (D13), con la identidad de la tensión
  inicial; y mantiene fijas las presiones durante el SSR (su RF-3).
- **Spec 011**: las medidas de D7 (ψ = 0 en G&L ej. 1 y en Tschuchnigg) y el coste de los casos le
  llegan como dato para decidir su orden y su alcance. **Su parte del solver va entre las partes C y
  D de esta** (D17), y lee el mismo ajuste de procesadores (D18).
- **OGR-Core**: el conjunto de procesos con parada y la regla del porcentaje, pedidos el 2026-12-05
  (D18); se sube la fijación a su etiqueta en un commit propio.
- **Spec 020**: Hoek-Brown en el SSR, si llega Benz et al. (2008) (D9), con la curva potencial.
- `plan_de_desarrollo.md`, «Spec 009»: SLP-12 a la 010; las áreas como copia elástica; Hoek-Brown
  fuera. «Fase 2»: los casos de la fase.
- `Referencias/Bibliografia`: las fuentes bajadas, ordenadas en una carpeta propia
  (`07_Reduccion_de_resistencia/`) con su índice.
- Fichas VER-SLP-01, 10, 12, 21, 47 y 87: su «Seguimiento».
