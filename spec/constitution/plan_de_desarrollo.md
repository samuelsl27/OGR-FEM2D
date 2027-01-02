# Plan de desarrollo

> **Aprobado por el propietario (2026-10-27)**, con las cuatro propuestas P1–P4 tal como están.
> Desglosa la [hoja de ruta](roadmap.md) aprobada en *specs*
> SDD y tareas, desde la fase 1 hasta el final del FEM. Cada *spec* se escribe, se aprueba y se
> cierra como la 001 (`spec.md`, `plan.md`, `tasks.md`), así que aquí solo va lo que cada una debe
> resolver, de dónde sale y qué casos la cierran: el detalle se fija al abrirla. Fuentes de este plan:
> la hoja de ruta, el análisis inicial (`../Referencias/Doc_Guia/Analisis_interfaz_funcionamiento/`:
> S01 especificación inicial, S02 reutilización de Slip2D, S06 pendientes y dudas, lo observado en
> 22 reproducciones, el árbol de menús y el catálogo teórico T00) y el índice de los 274 casos de
> verificación (`../Referencias/Ejemplos/Casos_por_problema/00_INDICE.md`).

## Dónde estamos

- **Fase 0 cerrada** (spec 001): elemento T6, elasticidad, Mohr-Coulomb con su tangente consistente,
  escalones con Newton y partición del incremento; referencia en Python validada contra Kirsch y
  Salençon; variantes NumPy y Rust detrás de una interfaz común; ruedas y congelado en tres
  plataformas. ADR-0001 aceptada: el motor va en Rust.
- **Fase 0b cerrada**: `ogr-core` v0.1.0 con geometría, malla (Delaunay de SciPy, triángulos de 3
  nudos), filtración, materiales, cargas, proyecto `.ogr`, DXF, estadística e informes.
- **Fase 1 cerrada** (specs 002 a 006, 2026-11-28): motor elástico general en deformación plana y
  axisimetría, malla de calidad, modelo `.ogrfem2d` con fases, resultados en `.h5` con su huella,
  operaciones, línea de órdenes, servidor MCP, modelador, cálculo e interpretación en la interfaz.
  STR-01, STR-04 y STR-09, con su `modelo.ogrfem2d`, por las operaciones y por la interfaz.
- **Lo que no había al empezar la fase 1**: modelo de proyecto FEM, mallado general, interfaz gráfica, `ogr_api`,
  línea de órdenes, servidor MCP, resultados en `.h5`, casos con `modelo.ogrfem2d`. El motor solo resuelve
  el cuarto de corona de la spec 001.

## Borradores de las specs (2026-11-23)

Con el OK de la propietaria del 2026-11-23, cada spec pendiente tiene ya un **borrador de alcance**
en `spec/features/NNN-nombre/spec.md`: solo el qué y el porqué, sin fórmulas ni decisiones tomadas,
con los casos que la cerrarían, las fuentes por conseguir y las dudas abiertas. **Ninguno está
aprobado.** Cada uno empieza por «Antes de abrirla: reevaluar esta spec»: al abrirla se contrasta
con el código, con OGR Slip2D y con el núcleo de ese momento, se leen sus fuentes, las dudas pasan a
decisiones con el OK de la propietaria y solo entonces se escriben `plan.md` y `tasks.md`. La
numeración 004–019 es la de este plan; desde la 020 son specs nuevas.

| Spec | Carpeta | Fase | Nota |
|---|---|---|---|
| 004 | `004-modelo-y-proyecto` | 1 | |
| 005 | `005-resultados` | 1 | |
| 006 | `006-interfaz-y-calculo` | 1 | En cuatro partes, una versión cada una (D2, 2026-11-24): A, lo que falta sin Qt; B, operaciones y transporte; C, modelador; D, cálculo e interpretación y el cierre de la fase |
| 007 | `007-convergencia-y-colapso` | 2 | **Cerrada el 2026-11-29**, en dos partes: A, el motor y STR-05 (v0.0.16); B, el modelo, las operaciones y la interfaz (v0.0.17). La robustez con flujo no asociado, hallazgo aceptado, pasa a la 011 |
| 008 | `008-leyes-plasticas` | 2 | Con el contrato común de ley constitutiva y el material plástico en el modelo. **Cerrada el 2026-12-05** (abierta el 2026-12-03), en tres partes (D16): A, el contrato y el Mohr-Coulomb completo (v0.0.18); B, Drucker-Prager y GHB (v0.0.19); C, el modelo, los resultados y la interfaz (v0.0.20); y lo que salió al medir los casos y al repasar los requisitos, hasta la v0.0.25. Sin el modelo de usuario como código externo (D1) y sin la conversión a GHB, que pasa a la 020 (D9) |
| 009 | `009-reduccion-de-resistencia` | 2 | Con el área de búsqueda y exclusión y la curva del SRF. **Cerrada el 2026-12-06**: A, el motor (v0.0.26); B, el modelo, el archivo, el cálculo y el informe (v0.0.27); C, la interfaz (v0.0.28); D, los casos 016 a 021 en el banco y la memoria de los procesos (v0.0.30). La v0.0.29 fue la parte del solver de la 011 |
| 010 | `010-presiones-hidrostaticas` | 2 | Con el peso sobre y bajo el nivel freático y `TI-GRAV`. **Cerrada el 2026-12-06** (D1–D17): A, el motor (v0.0.31); B, el modelo y el preproceso con el núcleo (v0.0.32); C, la interfaz (v0.0.33); D, los casos 022 y 023 en el banco y el cierre (v0.0.34). Sin geosintéticos, que pasan a la 016 (D14). Va antes que la robustez de la 011 |
| 011 | `011-rendimiento-bucle-global` | 2 | La parte del solver (`faer`), hecha en la v0.0.29 (su rama, fusionada el 2026-12-06). Queda la robustez con ψ < φ, con las medidas de la 009 (D7), **después de la 010** (decisión de la propietaria del 2026-12-06). **Abierta el 2026-12-06** (D13–D26, aprobadas): partes E a I, v0.0.35 a v0.0.39, **hechas el 2026-12-07**; la F, en la rama `dev/011-viscoso` (toca `rust/`), fusionada. **Cerrada el 2026-12-07** |
| 012 | `012-fases-de-construccion` | 3 | **Cerrada el 2026-12-07** (D1–D13, aprobadas): relleno y reactivación, material por fase, relajación sobre la fuerza de excavación, piezas sin sujetar con su nombre y resumen por fase; A, el motor (v0.0.40); B, el modelo y los resultados (v0.0.41); C, la interfaz (v0.0.42); D, el caso 024 y el cierre (v0.0.43). Sin propiedades por fase (D4) y sin la instalación de soportes, que pasa a la 013–016 con el convenio fijado aquí (D5) |
| 013 | `013-revestimientos` | 3 | **Cerrada el 2026-12-07** (v0.0.45 a v0.0.48), con D1–D17 aprobadas (D17, la lectura de N y V en los vértices, y M del caso 025 como comparación: decisiones de la propietaria sobre los dos hallazgos). **Abierta el 2026-12-07** (D1–D16; D1, D5–D8 y D13 elegidas por la propietaria): Euler-Bernoulli y Timoshenko, sección compuesta por capas perfectamente plásticas, rótulas, peso, instalación y retirada por fase, tabla y diagramas de esfuerzos; A, el motor (v0.0.45); B, el modelo y los resultados (v0.0.46); C, la interfaz (v0.0.47); D, los casos 025 (STR-07) y 026 (STR-16) y el cierre (v0.0.48) |
| 014 | `014-bulones` | 3 | **Cerrada el 2026-12-08** (v0.0.49 a v0.0.52): la propietaria aprobó D2, D3, D6–D14 y D16 y aceptó el hallazgo del caso 029 (los anclados, por debajo de la banda estimada) sin cambiar la banda. **Abierta el 2026-12-07** (D1–D16; D1, D4, D5 y D15 elegidas por la propietaria): anclado en los extremos (y puntal), totalmente adherido, con interfaz (y clavo) y anclaje, con un solo elemento de barra atado a la malla; el cable fuera; rotura frágil a la residual; los dos pretensados; patrón sobre un tramo; tabla y gráfico de axil. A, el motor (v0.0.49); B, el modelo y los resultados (v0.0.50); C, la interfaz (v0.0.51); D, los casos 027 (STR-12) y 028 (STR-20), validaciones, y 029 (STR-21), comparación, y el cierre (v0.0.52) |
| 015 | `015-juntas` | 3 | **Cerrada el 2026-12-08** (v0.0.53 a v0.0.57): la propietaria aprobó D3, D5–D10 y D12–D17 (D1, D2, D4 y D11, elegidas por ella): el elemento de espesor nulo con T3 y T6 integrado en los nudos, Mohr-Coulomb (tracción, pico y residual frágil, ψ constante) y Barton-Bandis, la junta abierta sin tracción, la junta que entra en equilibrio, las redes deterministas de juntas paralelas, el SSR que las reduce por defecto; fuera el hiperbólico, las redes estadísticas y el bulón-junta. A, el motor (v0.0.53); B, la malla con juntas (v0.0.54); C, el modelo y los resultados (v0.0.55); D, la interfaz (v0.0.56); E, los casos 030 (STR-28), 031 (STR-06 y STR-27), 032 (JNT-23) y 033 (STR-26) y el cierre (v0.0.57). Hallazgos: τ de la junta flexible en la pared del 030 (3.44 % del mayor |τ|, la perturbación de la junta, admitida); STR-06 acotado por carga, como la ficha (con desplazamiento impuesto, la vuelta al vértice con ψ = 0); la búsqueda lineal sobre un residuo de redondeo y el camino regularizado con la referencia, corregidos |
| 016 | `016-interfaz-estructural-y-contornos-infinitos` | 3 | **Cerrada el 2026-12-08** (D1–D18, aprobadas; v0.0.58 a v0.0.62): 034 (u_r 0.05 %, σθ 0.70 %), 035 (N 0.38 % y 0.18 %), 036 (la meseta a +0.5–1 %) y la identidad de STR-21 en la suite; el 037, una comparación en los círculos A y B (decisión de la propietaria), con el SSR como hallazgo; la escala del fuste solo en el corte. **Abierta el 2026-12-08** (D1–D18; D1, D5, D7, D12 y D15 elegidas por la propietaria): los elementos infinitos mapeados (Zienkiewicz y Taylor 2000, §9.13; 1/r, elásticos, condición por tramo y polo); la interfaz estructural (revestimiento con junta a un lado, a los dos o a ninguno, sobre una línea abierta o cerrada); el geosintético (sin flexión, solo a tracción) y el pilote (interfaz con el fuste escalado, punta y carga por pilote); los resultados de soporte completos (CSV, ejes, varios soportes, evolución por fases, diagramas sobre el modelo); los muelles, fuera. A, el motor (v0.0.58); B, la malla (v0.0.59); C, el modelo y los resultados (v0.0.60); D, la ventana (v0.0.61); E, los casos 034 (STR-01 infinito), 035 (STR-07 infinito y con deslizamiento), 036 (STR-31) y 037 (SLP-24, comparación con OGR Slip2D) y el cierre (v0.0.62) |
| 017 | `017-flujo-estacionario` | 4 | **Cerrada el 2026-12-09** (D1–D19 aprobadas, D13 precisada; v0.0.63 a v0.0.68, con `ogr-core` v0.2.24 fijado): 038 (GW-03, 0.13 % y 0.25 % de H) y 040 (Charnyi, +2.66 %) en la suite; 041 (SLP-36), SSR 1.145 frente a 1.138; 039 (GW-15) medido con la axisimetría de OGR Core 0.2.24 (pared +0.15 %), pendiente de fijar esa etiqueta (v0.0.67). **Abierta el 2026-12-08** (D1–D19; D2, D3, D4 y D15 elegidas por la propietaria): el flujo del núcleo sobre la malla de la fase (el T6 partido en cuatro T3), condiciones por tramo y vértice y por fase, la cara de rezume desmarcada por defecto sobre un caudal, k(ψ) del núcleo solo para el estacionario (sin el *Simple*), el método `fem` del material con las presiones de la 010, la axisimetría pedida a OGR-Core (`pedido_ogr_core_flujo.md`); A, el flujo y sus presiones (v0.0.63); B, resultados, consultas, operaciones, apertura e informe (v0.0.64); C, la ventana (v0.0.65); D, los casos 038 (GW-03, solución conforme), 039 (GW-15, Thiem, espera al núcleo), 040 (Charnyi) y 041 (SLP-36, comparación) y el cierre (v0.0.66). GW-04 deja de cerrar la fase |
| 018 | `018-flujo-no-saturado-y-transitorio` | 4 | **Cerrada el 2026-12-09 (v0.0.69 a v0.0.72)** por la propietaria (D1–D20 aprobadas; la corrección de `_node_props`, pedida a OGR-Core): 042 (GW-14, 0.0009 %), 043 (GW-17, 0.28 %), 044 (GW-18, 0.40 %), 045 (GW-23, 0.30 %) y 046 (CON-09, 0.098 %) en la suite; 047 (SLP-67), comparación; el hallazgo de `_node_props` del núcleo, medido (no bloquea). **Abierta el 2026-12-09** (D1–D20; D3, D4, D9 y D17 elegidas por la propietaria): el transitorio del núcleo por fases con tiempo (Euler implícito, el campo inicial estacionario o una altura de presión uniforme, el mismo dominio en todas las fases), la retención de van Genuchten sin defecto, el almacenamiento como mv (Ss = γw mv), la tensión efectiva de Bishop con χ de Bishop, Bolzon, Gudehus o Khalili en los materiales del flujo; A, el modelo, el transitorio y la succión (v0.0.69); B, resultados, operaciones, apertura e informe (v0.0.70); C, la ventana (v0.0.71); D, los casos 042 (GW-14), 043 (GW-17), 044 (GW-18), 045 (GW-23), 046 (CON-09) y 047 (SLP-67, comparación) y el cierre (v0.0.72) |
| 019 | `019-no-drenado-y-consolidacion` | 4 | **Cerrada el 2026-12-11 (v0.0.74 a v0.0.77)** por la propietaria (D1–D20 aprobadas): 048 (CON-01, 0.67 % de q), 049 (CON-02, 0.44 %), 050 (CON-04: Hill a 4.5·10⁻⁶, las horquillas de los dos colapsos, las rampas a menos del 1 %) y 051 (CON-05: −1.7 % / +1.4 %). **Abierta el 2026-12-11** (D1–D20, para el OK de la propietaria): Biot u–p con el exceso como incógnita (Zienkiewicz y Taylor 2000, §19.3), el T6 con presión lineal continua (T6/C3, §12.3), esquema θ (1 por defecto), agua incompresible por defecto y 1/M = n/Kw, el no drenado como paso acoplado de tiempo nulo, los contornos drenantes de las condiciones de altura del flujo, las cargas lineales en el tiempo de la fase; A, el motor (v0.0.74); B, el modelo, el archivo, los resultados, las operaciones y el informe (v0.0.75); C, la ventana (v0.0.76); D, los casos 048 (CON-01), 049 (CON-02), 050 (CON-04) y 051 (CON-05) y el cierre (v0.0.77). CON-03 (Booker), por deducir |
| **020** | `020-complementos-ssr` | 2 | **Nueva**: grieta de tracción, sismo pseudoestático, criterio de potencia, propiedades variables con la profundidad. **Cerrada el 2026-12-12 (v0.0.78 a v0.0.82)** por la propietaria: 052 (−0.056 %), 053 (+0.4 %) y 055 (dentro, cocientes −1.8 y −3.0 %); segunda vuelta de D1–D22 (v0.0.82): 056 frente al equilibrio límite del mismo modelo (−1.4 %), 054 con c = 0.1 kPa en el terraplén (b, c y d dentro; a, +5 %, en el borde, aceptado por la propietaria el 2026-12-12). **Abierta el 2026-12-11** (D1–D22, para el OK de la propietaria): la grieta como franja sin tracción (contorno `tension_crack`) con su agua como presión intersticial (modos del núcleo); kh y kv por fase en los ejes del modelo, sobre el peso del terreno; la curva potencial como ley nueva de Mohr (τ = a(σn + d)^b, ψi = r φi), solo en la referencia en Python; E y c variables con la profundidad (desde una cota o la cima del estrato), evaluados en cada punto de integración; A, el motor (v0.0.78); B, el modelo, el archivo 15, la traducción y la apertura (v0.0.79); C, la ventana (v0.0.80); D, los casos 052 (STR-25), 053 (SLP-101), 054 (SLP-46), 055 (SLP-34/100) y 056 (SLP-70, comparación) y el cierre (v0.0.81) |
| **021** | `021-cuadrilateros-y-malla-mapeada` | — | **Nueva** (P2). **Cerrada el 2026-12-12 (v0.0.83 a v0.0.87)** por la propietaria (D1–D19 aprobadas): 057 (σθ +0.18 %), 058 (Q8 −0.06/−0.09 %; Q4 −0.95/−0.82 %), 059 (+1.85 %) y 060 (+1.44 %), con tres hallazgos aceptados (el Q4 con ψ = 30° y el 060 con la malla siguiente a la familia escrita; las zapatas con Q8 con 50 iteraciones). **Abierta el 2026-12-12 por la propietaria** sin un caso que la exija por la física (D1–D19, para su OK): Q4 (ec. 8.22) y Q8 serendípito (ec. 8.23) de Zienkiewicz y Taylor (2000) con Gauss 2 × 2 (reducida en el Q8, la de las fuentes de plasticidad), en deformación plana y axisimetría, en las tres variantes sin tocar `rust/`; la malla mapeada por funciones de mezcla (§9.12) de regiones de cuatro esquinas, de cuadriláteros o de triángulos; cuadriláteros en la radial; la plasticidad abierta solo donde un caso la valida; juntas, infinitos, bulones, revestimientos, flujo y consolidación negados con cuadriláteros. A, el motor (v0.0.83); B, la malla (v0.0.84); C, el modelo, el archivo 16 y los resultados (v0.0.85); D, la ventana (v0.0.86); E, los casos 057 (STR-01, Kirsch en malla mapeada de Q8), 058 (STR-02, Salençon con Q4 y Q8), 059 (STR-05, Prandtl con Q8) y 060 (Cox con Q8 en axisimetría) y el cierre (v0.0.87) |
| **022** | `022-elasticidad-anisotropa-y-no-lineal` | 5 | Elasticidad anisótropa y Duncan-Chang; ensayos de laboratorio de un elemento. **Cerrada el 2026-12-13 (v0.0.88 a v0.0.97)** por la propietaria (D1–D33 aprobadas, los hallazgos aceptados); F, Duncan-Chang con el escalón de la fuente en el cálculo (D33), el caso 062 dentro de su tolerancia y las zapatas 063 y 064 como hallazgos. A–E: 061 (`VER-STR-08`) con 14 400 Q8, σθ 0.34 y 0.68 %, u 0.04 y 0.03 % (α = 0 y 30°); el banco, punto y probeta iguales a 1e-12. **Abierta el 2026-12-12 por la propietaria** (D1–D21, para su OK): la ortótropa y la transversalmente isótropa de Jaeger, Cook y Zimmerman (2007, §5.10) con la notación νij = −εj/εi bajo σi, el eje 3 fuera del plano y un ángulo por material, ley elástica sola y solo en la referencia (Rust delega); el banco de ensayos de estado homogéneo en un punto y en una probeta, con su identidad; el caso 061 (`VER-STR-08`) con la solución de la ficha comprobada como identidad. Duncan-Chang (parte F), con la fuente que dejó el 2026-12-13 (Duncan y Chang 1970; Duncan et al. 1980). A, el motor (v0.0.88); B, el modelo y el archivo 17 (v0.0.89); C, el banco (v0.0.90); D, la ventana (v0.0.91); E, el caso 061 y el cierre (v0.0.92) |
| **023** | `023-cam-clay` | 5 | Cam-Clay modificado. **Cerrada el 2026-12-13 (v0.0.98 a v0.0.101)** por la propietaria (D1–D22 aprobadas): 065 cumple con 16 subescalones por fila (0.97 % frente a 1 %). **Abierta el 2026-12-13 por la propietaria** (D1–D22, para su OK): la ley de Potts y Zdravković (1999), N a p′ = p_ref (1 kPa por defecto), el retorno implícito de Borja (elasticidad variable) con su tangente, solo en la referencia (Rust delega); el estado inicial por OCR o pc0, agrandado y dicho si queda fuera; la duda 9 de S06 cerrada (el manual lleva λ y κ cambiados); el caso 065 (`VER-STR-13`) contra la solución cerrada de la fuente. A, el motor (v0.0.98); B, el modelo, el archivo 19 y los resultados (v0.0.99); C, la ventana (v0.0.100); D, el caso 065 y el cierre (v0.0.101) |
| **024** | `024-endurecimiento-y-ablandamiento` | 5 | Endurecimiento por rozamiento y ablandamiento por cohesión. **Cerrada el 2026-12-14 (v0.0.102 a v0.0.105)** por la propietaria (D1–D24 aprobadas): 066 cumple con 32 escalones por fila (0.61 % frente a 1 %). **Abierta el 2026-12-13 por la propietaria** (D1–D24, para su OK): la ley de Vermeer y de Borst (1984) (Pietruszczak 2010, la del catálogo, no está), con la ley de la fuente o una tabla y la dilatancia de Rowe; el retorno de Mohr-Coulomb de la 008 con κ implícito, solo en la referencia (Rust delega); `VER-CNS-01` fuera (sus parámetros son de la otra formulación); el caso 066 contra la solución de la fuente en forma cerrada. A, el motor (v0.0.102); B, el modelo, el archivo 20 y los resultados (v0.0.103); C, la ventana (v0.0.104); D, el caso 066 y el cierre (v0.0.105) |
| **025** | `025-roca-diaclasada` | 5 | Roca diaclasada y juntas ubicuas. **Cerrada el 2026-12-14 (v0.0.106 a v0.0.109)** por la propietaria (D1–D24 aprobadas): 067 cumple (el peor, 9.2·10⁻¹³ en el punto y 2.1·10⁻¹¹ en la probeta, frente a 10⁻⁶). **Abierta el 2026-12-14 por la propietaria** (D1–D24, para su OK): una matriz (elástica, Mohr-Coulomb o Hoek-Brown) con 1 a 3 familias de planos difuminados, cada una con una propiedad de junta de la 015; el Euler implícito con varias superficies y la búsqueda del conjunto activo de de Souza Neto et al. (2008, Box 16.3), con el retorno de la matriz anidado, solo en la referencia (Rust delega); la caída frágil por mecanismo; el banco con el cortante libre; el postproceso de juntas ubicuas (S06). Sin caso del índice: el caso 067 contra el plano de debilidad de Jaeger, Cook y Zimmerman (2007), §4.9 (con la errata de su Fig. 4.18). A, el motor y el banco (v0.0.106); B, el modelo, el archivo 21, los resultados y el postproceso (v0.0.107); C, la ventana (v0.0.108); D, el caso 067 y el cierre (v0.0.109) |
| **026** | `026-hardening-soil-y-suelos-blandos` | 5 | Hardening Soil; los modelos sin publicación original no entran. **Cerrada el 2026-12-14 (v0.0.110 a v0.0.113)** por la propietaria (D1–D26 aprobadas, los hallazgos aceptados): 068 cumple (el peor, 2.3·10⁻¹² frente a 10⁻⁹ en el punto y 10⁻⁸ en la probeta); los internos de Benz y Hostun, comparaciones con sus hallazgos. **Abierta el 2026-12-14 por la propietaria** (D1–D26, para su OK): solo Hardening Soil, con Schanz (1998) y Benz (2007), conseguidas para ella (el artículo de 1999 no está); el Euler implícito en tensiones principales con el cono, la rotura, el casquete y el corte con sus esquinas y la búsqueda del conjunto activo de la 025, la elasticidad del principio del escalón, solo en la referencia (Rust delega); los tres internos calibrados como describe Benz, o dados; los otros seis modelos del catálogo y las pequeñas deformaciones, fuera; `VER-CNS-01` D4–D5 y los internos de Benz, comparaciones; el caso 068 contra las soluciones cerradas de la fuente. A, el motor (v0.0.110); B, el modelo, el archivo 22 y los resultados (v0.0.111); C, la ventana (v0.0.112); D, el caso 068 y el cierre (v0.0.113) |
| **027** | `027-probabilistico` | 6 | **Cerrada con su ampliación por la propietaria el 2026-12-14.** **Ampliada el 2026-12-14 (v0.0.120 a v0.0.123)**, D27–D38 aprobadas: la correlación en las estimas puntuales (Rosenblueth, Fig. 1), la estadística de los soportes, μ + kσ, la curva de error, la exportación a CSV y guardar las muestras; 069 (D) cumple. **Cerrada el 2026-12-14 (v0.0.114 a v0.0.118)** por la propietaria (D1–D26 aprobadas, los hallazgos aceptados; `Calculated.path` corregido en la v0.0.118): 069 cumple (el peor punto del contorno, 0.42 % frente a 0.5 %; la identidad del base, 2.1·10⁻¹⁴); hallazgos en la spec. **Abierta el 2026-12-14 por la propietaria** (D1–D26, para su OK): las estimas puntuales de Rosenblueth (de T08: el artículo de 1975 no se pudo bajar), Monte Carlo y el hipercubo latino del núcleo, y la sensibilidad; variables propias de material, junta y tensión de campo, con la media del modelo; las muestras sobre copias, en un pool de procesos, sumadas en orden (los mismos bits con cualquier reparto); por fase, la media y la desviación de cada magnitud en los puntos y en los nudos de cada elemento, con el tensor medio y su covarianza, y la probabilidad de plastificación; con SSR, el factor de cada muestra y las dos probabilidades de rotura, cada una con su nombre. A, las variables y el cálculo (v0.0.114); B, el archivo 23, las operaciones y la lectura (v0.0.115); C, la ventana (v0.0.116); D, el caso 069 (Kirsch con la tensión de campo incierta, sobre la malla del 005) y el cierre (v0.0.117) |
| **028** | `028-dinamico` | 7 | **Cerrada por la propietaria el 2026-12-15**, D1–D28 aprobadas. **Hecha el 2026-12-15** (v0.0.124 a v0.0.128): los casos 070 a 074 cumplen todos; RF-5, en parte (sin test dinámico con bulones ni juntas). **Abierta el 2026-12-15 por la propietaria** (D1–D28, para su OK): una sola spec en cinco partes; Newmark implícito como un grupo del `solve_stage` (el hueco que dejó la 019), con su Newton y sus leyes; las fuentes, Zienkiewicz y Taylor (2000) y Jaeger, Cook y Zimmerman (2007), que ya estaban; absorbente, base flexible, campo libre y atado deducidos y comprobados con identidades; frecuencias naturales y espectro; casos 070 a 074 (DYN-01, -02, -08, -10 y -14), escritos antes de medir. A, el motor (v0.0.124); B, los contornos (v0.0.125); C, el modelo, el archivo 25, los resultados y las operaciones (v0.0.126); D, la ventana (v0.0.127); E, los casos y el cierre (v0.0.128) |
| **029** | `029-termico-conduccion` | 7 | **Cerrada por la propietaria el 2026-12-15**, D1–D26 aprobadas. **Hecha el 2026-12-15** (v0.0.130 a v0.0.133): los casos 075 a 077 cumplen. **Abierta el 2026-12-15 por la propietaria** (D1–D26, para su OK): el solver térmico en el motor de este programa (T3, T6, Q4, Q8, axisimetría), sin nada que pedir a OGR-Core; estacionario y transitorio con el método θ (θ = 1 y capacidad consistente por defecto), k anisótropa y en tabla k(T), fuente, temperatura, flujo y convección por fase con las funciones del tiempo de la 028; el balance, las secciones de transferencia y las historias en los puntos de control; las fuentes, Zienkiewicz y Taylor (2000) y Jaeger, Cook y Zimmerman (2007), y lo demás deducido; casos 075 a 077 (THM-01, -03 y -04), escritos antes de medir; el centro de THM-01 es 200 °C exactos (el 200.11 de la ficha, hallazgo). A, el motor (v0.0.130); B, el modelo, el archivo 26, los resultados y las operaciones (v0.0.131); C, la ventana (v0.0.132); D, los casos y el cierre (v0.0.133) |
| **030** | `030-termico-acoplado` | 7 | **Cerrada por la propietaria el 2026-12-15**, D1–D22 aprobadas (con la partición: borradores 033 a 035). **Hecha el 2026-12-15** (v0.0.134 a v0.0.137): los casos 078 a 080 cumplen (el 080, con los errores del prototipo de una dimensión); el factor del SSR no cambia con la dilatación (análisis límite). **Abierta el 2026-12-15 por la propietaria** (D1–D22, para su OK): **partida** (D1): esta es la deformación térmica en el análisis tensional (sólidos y vigas), la única con todas sus fuentes en la carpeta: Zienkiewicz y Taylor (2000) §4.2.4 y §5.2.3, Jaeger, Cook y Zimmerman (2007) §7.8 y Timoshenko y Goodier §135; entra en el motor desplazando la tensión de partida de cada incremento (sin tocar `rust/` ni el núcleo), con la componente fuera del plano; la referencia de temperatura, la de la primera fase; casos 078 (THM-15), 079 (THM-16) y 080 (el cilindro hueco de T&G, 247), escritos antes de medir. Hallazgo: THM-15 da αΔT porque la referencia no pone la deformación térmica fuera del plano; las fuentes dan (1 + ν)αΔT. A, el motor (v0.0.134); B, el modelo, el archivo 27 y los resultados (v0.0.135); C, la ventana (v0.0.136); D, los casos y el cierre (v0.0.137) |
| **031** | `031-xfem` | 7 | **Hecha el 2026-12-15** (v0.0.139 a v0.0.142), a falta del OK de la propietaria a D1–D25: los casos 081 (STR-28, con 100 × 352: el punto medio de los tramos converge más despacio que sus extremos, v0.0.143), 082 (STR-06 y STR-27) y 083 (JNT-23) cumplen. **Abierta el 2026-12-15 por la propietaria** (D1–D24, para su OK): **partida** (D1): la junta XFEM del análisis tensional estático en deformación plana, T3 y T6; el agua, la consolidación con drenes y el dinámico, al borrador 036. Las fuentes, bajadas con su permiso (Belytschko et al. 2001, Daux et al. 2000, Moës et al. 1999 y la tesis de Wells 2001): el Heaviside desplazado escrito como una copia del nudo por trozo de su soporte, con lo que un elemento cortado son puntos normales y ni `rust/` ni el núcleo cambian; el extremo acaba en el último lado cruzado; las astillas con τ = 10⁻⁴; subtriángulos y Newton-Cotes en la junta, como la 015; casos 081 a 083 (los 030 a 032 con la junta cortando los elementos), escritos antes de medir. A, el motor (v0.0.139); B, la malla, el modelo, el archivo 28 y los resultados (v0.0.140); C, la ventana (v0.0.141); D, los casos y el cierre (v0.0.142) |
| **032** | `032-distribucion-y-ayuda` | transversal | Instalador, ayuda, tutoriales y páginas de los casos. **Los instaladores, en pausa por decisión de la propietaria (2026-12-15)** hasta terminar todas las specs. **Hecha el 2026-12-15** (v0.0.144 a v0.0.149), a falta del OK de la propietaria a D1–D22: el `.exe` de Windows comprobado entero en este PC; el `.msi`, con dos comprobaciones por hacer fuera de la app; macOS y Linux, en `release.yml`, sin correr; la ayuda cubre cada entrada de los menús y cada cálculo; tres tutoriales vivos; el registro y las páginas de los casos (los del banco, sin medir en esta versión). **Abierta el 2026-12-15 por la propietaria** (D1–D22, para su OK): los instaladores de la spec 011 de Slip2D (`.exe` y `.msi`, `.pkg`, `.deb` y `.rpm`, sin portátil ni firma) con la etiqueta `vX.Y.Z`; la ayuda dentro del programa y sin red, con cada entrada de los menús de las dos ventanas, cada cálculo con sus fuentes, sus valores por defecto y sus casos, y F1 en los diálogos; tres tutoriales construidos por las operaciones y calculados por un test; el registro de lo que mide cada test de un caso y las páginas generadas con él. A, la base de la publicación (v0.0.144); B, la ayuda (v0.0.145); C, los tutoriales (v0.0.146); D, el registro y las páginas (v0.0.147); E, los instaladores (v0.0.148); F, el cierre (v0.0.149) |
| **037** | `037-interfaz-al-nivel-de-slip2d` | transversal | **Cerrada el 2026-12-16 por la propietaria** (D1–D20 aprobadas; D6 y D12, decididas por ella; v0.0.150 a v0.0.155). Quedan dichos: el repaso de la guía de interfaz, sin hacer; la propuesta a OGR-GUI, por llevar; la deformada no abre las juntas XFEM. La interfaz al nivel de OGR Slip2D. **Abierta el 2026-12-15 por la propietaria, antes de los borradores 033 a 036**, a partir de la auditoría de la interfaz del mismo día (D1–D20, para su OK): el fallo de los interruptores del enganche; lo aprobado en la 006 sin cumplir (exportar y copiar la imagen, los contextuales, varias ventanas, la barra de herramientas y la regla); los atajos de Slip2D; selección y edición de contornos; opciones de visualización, medida y anotaciones; malla deformada, ventana de gráficos y fase de referencia; la tabla de fases y las unidades. A (v0.0.150) a F (v0.0.155) |
| **033** | `033-termico-cambio-de-fase` | 7 | Borrador (de la partición de la 030, D1): calor latente, agua no congelada, Jame-Newman, conductividades de estado (THM-05, -06, -11, -12); ninguna de sus fuentes está en la carpeta |
| **034** | `034-termico-agua-y-calor` | 7 | **Cerrada por la propietaria el 2026-12-16** (v0.0.162 a v0.0.165, D1–D22 aprobadas): la advección del calor por el flujo; casos 088 y 089 |
| **035** | `035-termico-contornos-especiales` | 7 | **Cerrada por la propietaria el 2026-12-16** (v0.0.166 a v0.0.169; D1–D30 aprobadas): la junta que aísla (perfecta o por una conductancia), las rejillas de temperatura y la temperatura estática, el factor n (TM 5-852-6), la convección con h variable, el termosifón con su regla y el balance energético superficial de Saito y Šimůnek (2009) con la radiación del FAO-56; casos 090 (la columna con junta, analítica) y 091 (la columna con el balance, la raíz de su ecuación). Fuera: la nieve, Haynes y Zarling, la vegetación por su altura, la evaporación calculada; THM-10, -13, -14 y EJ-THM-07, -08 no se montan (`spec/pendientes.md`, 035-08 a 035-13) |
| **036** | `036-xfem-agua-y-dinamico` | 7 | **Cerrada por la propietaria el 2026-12-16** (D1–D22 aprobadas). **Hecha el 2026-12-16** (v0.0.170 a v0.0.173): los casos 092 (STR-27 con presión de poro, conforme y XFEM, a 2·10⁻⁹), 093 (la onda de corte a través de una junta, conforme y XFEM, a 2.6·10⁻³ v₀) y 094 (Terzaghi con una junta XFEM impermeable, 0.19 % de q) cumplen. **Abierta el 2026-12-16 por la propietaria** (D1–D22, para su OK), con de Borst (2017) y Wells (2001) de la carpeta: **la presión del agua dentro de las juntas**, conformes y XFEM, la del terreno (de Borst 2017, §3.1), que deja de ser un error; las juntas XFEM con agua, flujo y SSR, con consolidación (impermeables, como las conformes) y con dinámico (la masa de las partes, Wells 2001, ec. 5.23); los drenes, fuera, a una spec del agua. Anomalía encontrada: el térmico separaba las copias de una junta XFEM (036-12), corregida con su OK (v0.0.173). A, el motor (v0.0.170); B, el modelo y lo que se dice (v0.0.171); C, los casos y el cierre (v0.0.172) |
| **038** | `038-robustez-del-motor` | transversal | **Hecha y cerrada el 2026-12-29** (v0.0.184 a v0.0.186; D1–D20 aprobadas; D3 con α = 1500, D5 sin programar y D21–D31, aprobadas el 2026-12-31): el vértice de Mohr-Coulomb con rigidez y cualquier dilatancia, Rust sin pánicos y con sus mutaciones, la rigidez elástica en Rust, el Q8 con 3 × 3, la causa de cada ensayo del SSR y sus avisos, y los fallos de la reproducción REP-01 a REP-05, REP-07 a REP-09 y REP-31. Fuera: REP-06 y 038-01 a 038-10 (`spec/pendientes.md`) |
| **039** | `039-operativo-y-documentacion` | transversal | **Hecha el 2026-12-31** (v0.0.197 y v0.0.198); D1–D17, para la revisión de la propietaria. Los tests que comparan con el reloj, el banco de tiempos que dice con cuántos hilos cargó NumPy, el congelado de los casos sin lo que no usa (127 MB en local), los criterios de la 010, 017, 031 y 032, y un aviso que no detiene el cálculo cuando E cambia más de diez veces dentro de un elemento. El estado de 65 fichas, aprobado por ella y escrito ese día. La 039-01, que quedó fuera, resuelta en la v0.0.200 |
| **040** | `040-interfaz-y-resultados` | transversal | **Hecha el 2027-01-01** (v0.0.202 a v0.0.208); D1–D43, para la revisión de la propietaria. Las unidades del modelo en todos los diálogos, los problemas del modelo en su ventana, los diálogos que caben y no pierden lo escrito, las fases y el cálculo que se sigue, dibujar y transformar con el teclado, y en Interpretar la tensión en una línea, la pérdida de volumen, las historias del flujo y del calor y las juntas XFEM abiertas. Resuelve 33 entradas de `pendientes.md` y deja cuatro (040-01 a 040-04). Su carpeta, en `spec/completed/` |
| **041** | `041-agua-consolidacion-y-termico` | transversal | **Hecha el 2027-01-02** (v0.0.209 a v0.0.212); D1–D19, para la revisión de la propietaria. El agua embalsada, exacta aunque el nivel corte un lado; la grieta que sigue un nivel freático o una piezométrica; la consolidación desacoplada (caso 099, CON-07, frente a Terzaghi), el exceso inicial, el grado U y el término que faltaba con agua compresible; una temperatura lineal en un contorno, y el agua que se hiela desde la retención y desde el flujo; un transitorio sin retención o desde un nivel freático. Resuelve 10 entradas de `pendientes.md` y deja dos (041-02 y 041-03). Su carpeta, en `spec/completed/` |
| **042** | `042-juntas-xfem-leyes-y-modelo` | transversal | **Hecha el 2027-01-02** (v0.0.213 a v0.0.217); D1–D35, revisadas contra sus fuentes por encargo de la propietaria (v0.0.218, que corrige D26 y D30). Un modelo nuevo nace con la superficie del terreno libre, y el factor del SSR avisa si algo la sujeta; los contornos que corren juntos, las divisiones que crecen y el externo automático; los muelles, el cierre de Bandis, el corte directo de una junta y los esfuerzos de un revestimiento en el tiempo; XFEM con elementos infinitos, con temperatura y con los contornos dinámicos, y la junta con resistencia y exceso de agua; G proporcional en Cam-Clay, φ variable en Duncan-Chang, el corte a tracción de Hoek-Brown y las variaciones por tabla. Casos 100 a 103 (el 101, comparación). Resuelve 30 entradas de `pendientes.md` y deja abiertas cuatro (042-02 a 042-05). Su carpeta, en `spec/completed/` |
| **053** | `053-junta-que-se-abre` | transversal | **Cerrada el 2027-01-01** por la propietaria; hecha el 2026-12-31 (v0.0.196); D1–D16 aprobadas el 2026-12-30. Una junta abierta no lleva tracción ni corte y recuerda su hueco; al cerrarse recupera su resistencia. Recoge 015-12. Los casos 095 (el ciclo, a 6.8·10⁻¹⁰), 096 (el bloque que se suelta), 097 (su factor de seguridad, F = 2.211, 1.469 y 1.148 frente a 2.200, 1.462 y 1.146) y 098 (con tracción) cumplen |

Las diferencias finitas y los elementos discretos («Después del FEM») no tienen borrador.

**Hallazgos al redactar los borradores que mueven este plan** (regla 6: se anotan aquí y en el
borrador correspondiente; se deciden al abrir la spec):

- La **tensión gravitatoria con la superficie real del terreno** la piden 118 casos de SSR y no
  tenía sitio: la spec 002 (D3) la mandó a la 004, que no tiene fuente para ella (004, duda 14). La
  009 no la necesita (su D13: los taludes cargan el peso desde cero, como Griffiths y Lane 1999) y
  **pasa a la 010** (decidido con la propietaria el 2026-12-05).
- Los **geosintéticos** (010) necesitan un elemento de tracción y su interfaz, de la fase 3: sin
  ellos la fase 2 desbloquea unos 34 casos, no 41 (P3).
- **SLP-01 y SLP-12** solo tienen un factor de seguridad de equilibrio límite como referencia:
  serían comparaciones. Las referencias analíticas del SSR son SLP-20, -21, -86 y -87 (009).
- La rejilla de presiones del núcleo tiene dos interpoladores, no siete (010).
- Los **escalones automáticos** (007) se apoyan en una regla del catálogo teórico que no tiene
  fuente.
- **STR-06** es una junta discreta (015), no roca diaclasada; la 025 no tiene caso del índice y se cierra con el suyo, el 067 (spec 025, D1).
- Ningún caso necesita los **elementos infinitos** para validarse; los **esfuerzos de soporte**
  hacen falta en la 013–015, no solo en la 016; la 012 trae la instalación de soportes que llegan
  después.
- Las **cargas función del tiempo** (`C-TIEMPO`) hacen falta en la 019 (CON-01, -04, -05, -06), no
  solo en el dinámico.
- El caudal impuesto estacionario es de la 017 (GW-15); la superficie libre del núcleo necesita la
  permeabilidad no saturada, así que GW-04 y GW-16 dependen de la 018.
- Sin spec: drenes, licuefacción (DYN-18) y amortiguamiento histerético (DYN-12).
- **Faltan en `Referencias/Bibliografia` casi todas las fuentes de las fases 2 a 7**: solo sirven
  ya de Souza Neto, Perić y Owen (2008), Zienkiewicz y Taylor (2000) y Jaeger, Cook y Zimmerman
  (2007) en partes concretas. Cada borrador dice cuáles faltan; ninguna del agua, del dinámico, del
  probabilístico ni de XFEM está.

## Decisiones previas a la fase 1

**Tomadas por el propietario el 2026-10-27: las cuatro propuestas.** P1, opción (b): la parte
genérica de la interfaz se extrae, copiándola desde Slip2D sin tocarlo, a una versión nueva de
OGR-Core o a un paquete hermano `ogr-gui`; cuál de los dos se decide en el ADR que abra la *spec* de
la interfaz, y cada versión nueva de OGR-Core sigue necesitando su OK. **Decidido en el ADR-0005
(2026-11-24): las dos**, lo de sin Qt al núcleo y lo de Qt a `ogr-gui`. P2: T6 y T3 en la fase 1. P3:
las presiones hidrostáticas pasan a la fase 2 (la hoja de ruta se actualizó). P4: el bucle global
pasa a Rust en la fase 2, tras medir.

| # | Decisión | Opciones | Propuesta | Por qué importa |
|---|---|---|---|---|
| P1 | **Cómo reutilizar la interfaz de Slip2D.** `ogr_gui` (42 000 líneas; 48 721 medidas en la v0.1.486 al abrir la spec 006), `ogr_api` (9 700; 10 158), `ogr_mcp` (2 900; 2 952) y `ogr_cli` viven en el repositorio de Slip2D, que no se toca | (a) copiarlos a OGR-FEM2D y adaptarlos; (b) extraer lo genérico (lienzo, herramientas, diálogos de proyecto, vista y preferencias, contornos, i18n, trabajos en subproceso, deshacer) a una versión nueva de OGR-Core o a un paquete hermano `ogr-gui`, copiándolo desde Slip2D sin tocarlo, como se hizo con el núcleo; (c) escribirla de nuevo | **(b)**: es la vía del ADR-0002 y evita una tercera copia divergente; pide un ADR y una versión nueva de OGR-Core con tu OK | Es la tarea más grande de la fase 1 y decide si FEM2D y Slip2D comparten aspecto y comportamiento |
| P2 | **Elementos de la fase 1.** La hoja de ruta dice T3/T6/Q4/Q8 | T6 solo; T6 y T3; los cuatro | **T6 como elemento principal y T3 (que ya genera la malla de `ogr-core`)**; Q4 y Q8 cuando haya mallado mapeado (spec de malla) | La regla 9 deja que cada caso fije su elemento: no hace falta el Q8 de la ficha de STR-01 para validarlo |
| P3 | **Agua para el SSR antes de la fase 4.** Los casos de SSR (123 de 274) piden nivel freático, Hu/Ru y agua embalsada, que no son flujo FEM | dejarlo en la fase 4; adelantarlo a la fase 2 | **Adelantar a la fase 2 las presiones hidrostáticas** (nivel freático, Hu, Ru, rejilla, agua embalsada; ya están en `ogr-core`) y dejar en la 4 el flujo FEM, el no drenado y la consolidación | Con eso la fase 2 desbloquea unos 41 casos en lugar de 21 (recuento del índice de casos) |
| P4 | **Cuándo pasa el bucle global a Rust.** Hoy Python ensambla y factoriza: en la malla del caso 002 la factorización (75–94 ms) ya pesa más que la llamada de Rust (5–9 ms) | ahora; en la fase 2, con el SSR (cientos de análisis); más tarde | **En la fase 2**, con una medida A/B de SuperLU frente a `faer` como manda el ADR-0001 | El SSR multiplica el coste del bucle por el número de factores probados |

## Cómo se trabaja (sin cambios)

Una *spec* a la vez, con plan y OK antes de programar; fórmula sin fuente no entra; la referencia en
Python va antes que Rust y es su oráculo; cada fase se cierra con sus casos de validación
(`validacion/casos/`, con `modelo.ogrfem2d` desde la fase 1), su estudio de convergencia y su changelog;
cada tarea terminada se sube con la suite en verde. Las fichas de trabajo de los casos
(`Referencias/Ejemplos/Casos_por_problema/`) se van marcando en su «Seguimiento».

---

## Fase 1 — Primer análisis elástico de principio a fin

**Objetivo:** dibujar un modelo, mallarlo, calcularlo y ver los resultados, todo desde la interfaz,
en elástico. **Casos que la cierran:** STR-01 (Kirsch, ya validado en el motor), STR-04 (carga en
faja sobre semiespacio), STR-09 (cavidad esférica, axisimétrico). **Dudas de S06 que resuelve:** 7
(STR-04: efecto del dominio finito y anomalía del manual), 14 (convenio de signos: ya fijado, falta
aplicarlo en la interfaz).

### Spec 002 — Motor elástico general
- Entrada discreta del motor (regla 11): nudos, elementos, materiales por elemento, tensiones
  iniciales, restricciones, cargas y fases, con un esquema documentado y validado al recibirlo.
- Elementos T6 y T3 en **deformación plana y axisimetría** (fuente: Zienkiewicz y Taylor 2000;
  axisimetría, por localizar el capítulo y comprobarla antes de programarla).
- Restricciones X, Y, XY y desplazamiento impuesto (en totales, D2); cargas nodales, distribuidas
  (uniformes y triangulares, fuerzas nodales consistentes) y puntuales.
- Tensión inicial **constante** (σ1, σ3, σz, ángulo) y **gravitatoria** con K0 constante o variable
  con la profundidad (T06; por material); peso propio.
- Excavación: elementos desactivados en la fase (lo que la spec 001 hacía con la malla sin hueco),
  con la carga de la (2.13b).
- Referencia en Python, variante Rust y su identidad; la variante NumPy no se mantiene más allá de
  la spec 001 (D4).
- Casos: STR-01 con malla general (no el cuarto de corona), STR-04, STR-09. Identidades: sólido
  rígido, prueba de la parcela en axisimetría, equilibrio global de reacciones.

### Spec 003 — Malla
- Discretización de contornos y mallado en dos pasos, como el programa de referencia (*Discretize*
  y *Mesh*), partiendo del generador de `ogr-core`.
- T3 y T6 con los nudos intermedios sobre los arcos (lección de la spec 001); malla graduada,
  uniforme y radial; densificación por ventana o polígono; regiones de material.
- Calidad de malla (criterio por definir con fuente) y comprobación de elementos degenerados.
- Mallado mapeado y cuadriláteros (Q4, Q8) quedan para cuando una spec los pida (P2): la 021,
  cerrada el 2026-12-12.
- Rendimiento: el Delaunay de SciPy en Python; en Rust (`spade`, licencia por comprobar) solo si
  se mide que hace falta.

### Spec 004 — Modelo FEM y proyecto `.ogrfem2d` (ADR-0004)
- Tipos de contorno nuevos: excavación, fase, junta, interfaz estructural (los de equilibrio límite
  no aplican).
- La **fase** como dimensión de todo el modelo (materiales, contornos, cargas, condiciones, más
  adelante soporte y agua); insertar, borrar y renombrar fases.
- *Project Settings*: unidades, deformación plana o axisimetría, fases, solver (tolerancia, número
  máximo de iteraciones, escalones), con los valores por defecto a la vista (regla 12).
- Materiales elásticos (isótropo) con peso y modo de tensión inicial; asignación por región y fase.
- Condiciones de contorno por segmento, vértice o nudo; condición por defecto del contorno externo.
- Abrir el `.ogr` de Slip2D convirtiéndolo, y DXF; deshacer y rehacer (ADR-0004).
- Huella del modelo (ADR-0003) calculada aquí.

### Spec 005 — Resultados (`.h5`) y su interpretación sin interfaz
- Archivo `modelo.h5` con la huella (ADR-0003) y resultados obsoletos marcados como tales, escrito
  aquí (`ogr_fem2d/results/`, spec 005, D8).
- Magnitudes de campo: tensiones cartesianas y principales, σz, media, von Mises, diferencial,
  desplazamientos, deformaciones volumétrica y de corte máximo. Cada una con su definición y su
  fuente. El factor de resistencia (T05), a la spec 008 (spec 005, D4).
- Paso de puntos de integración a nudos para dibujar contornos (fuente: Zienkiewicz y Taylor 2000,
  §14.3–14.4, recuperación por parches, material a material), sin perder los valores en los puntos, que son los que se
  validan.
- Consultas por línea, por contorno de excavación y en todos los nudos, con exportación a tabla;
  evolución por fase.

### Spec 006 — Interfaz, operaciones y cálculo (depende de P1)
- **P1 concretada en el ADR-0005** (2026-11-24): lo genérico sin Qt (registro de operaciones,
  errores, trabajos en subproceso, puente) a una versión nueva de OGR-Core; lo genérico con Qt a un
  paquete hermano `ogr-gui`; la ventana, el lienzo y la interpretación se escriben aquí sobre esas
  piezas, con la estética de Slip2D (`guia-de-interfaz.md`). En cuatro partes, v0.0.12 a v0.0.15:
  **A**, las ediciones del modelo, los cortes, los arcos, el informe y el dibujo de un campo, sin Qt;
  **B**, operaciones, línea de órdenes, servidor MCP y cálculo en subproceso; **C**, el modelador;
  **D**, cálculo e interpretación en la interfaz y el cierre de la fase.
- Operaciones sin Qt para todo lo anterior (y la línea de órdenes y el servidor MCP
  encima, como en Slip2D).
- **Modelador**: los menús en el orden del flujo de trabajo (Archivo, Edición, Vista, Análisis,
  Contornos, Malla, Cargas, Desplazamientos, Soporte, Agua, Estadística, Propiedades, Herramientas,
  Ventana, Ayuda); diálogos de la fase 1 (proyecto, tensión de campo, malla, materiales, asignación,
  desplazamientos, cargas); dibujo del bloque de tensiones de campo.
- **Cálculo** en subproceso cancelable, con cola y progreso por fase, escalón e iteración; registro
  de convergencia.
- **Interpretación**: selector de magnitud, contornos con leyenda, pestañas de fase, consultas y
  gráficos, *Info Viewer*, exportación de valores en nudos.
- Traducción ES/EN de todo texto visible, todo alcanzable desde un menú, ayuda adaptada.
- Los tres casos de la fase con su `modelo.ogrfem2d` y un test que los abre, calcula y compara.

---

## Fase 2 — No linealidad, plasticidad y reducción de resistencia

**Objetivo:** cálculo elastoplástico robusto con criterio de colapso fiable y SSR. **Casos:** STR-05
(Prandtl), STR-02 (ya validado en el motor), STR-03 (Hoek-Brown), SLP-01 (ACADS 1a) y SLP-12 (Arai
y Tagyo), y con P3 los SSR con nivel freático y agua embalsada. **Dudas de S06:** 3 (convergencia de
malla, ya resuelta en la spec 001), 5 (sensibilidad del SRF a la malla), 8 (tolerancia por defecto y
colapso).

### Spec 007 — Tolerancia, colapso y escalones (empieza la fase, enmienda 3 de la constitución)
- Fijar con STR-05 la **tolerancia por defecto** y el **criterio de colapso**: en la reproducción
  P13, con la tolerancia por defecto del programa de referencia, una carga por encima del colapso
  «convergía».
- Escalones automáticos (número de escalones del factor de resistencia, T05) y su reparto, mostrados
  con el resultado (regla 12).
- **Robustez de Newton**: la spec 001 dejó anotado que diverge con ψ = 0° en mallas finas y que la
  partición del incremento no basta; buscar la fuente (longitud de arco: de Souza Neto et al. 2008,
  cap. 4, Box 4.4; búsqueda lineal: la remiten a Crisfield 1991, que hay que conseguir) y validarla
  con el caso que fallaba.
- Fases de carga (STR-05 tiene ocho) y el gráfico de la historia por fase.
- **Tareas terminadas el 2026-11-29** (v0.0.16 y v0.0.17). Lo que salió distinto de lo previsto
  aquí:
  - la búsqueda lineal entró, con Crisfield (1991); la longitud de arco quedó fuera (D5);
  - los escalones automáticos se programaron (Crisfield 1991, ec. 9.40) pero no van por defecto:
    sin un incremento mínimo no terminan. Por defecto, 20 escalones iguales;
  - la robustez con ψ = 0 en mallas finas no se consiguió: es del modelo (pérdida de elipticidad
    con ψ < φ), hallazgo aceptado, y su remedio pasa a la spec 011;
  - el gráfico de la historia por fase es la consulta por fases de la spec 005; lo nuevo es que el
    `.h5` guarda los incrementos de cada fase.

### Spec 008 — Leyes de la fase 2
- Mohr-Coulomb completo: tracción límite, residual y frágil-plástico (MC-RES), dilatancia.
- Drucker-Prager y Hoek-Brown generalizado, cada uno con oráculo en Python, tangente consistente,
  prueba en punto material contra su fuente, identidad con Rust y su caso. *La conversión a GHB pasa
  a la 020 (spec 008, D9, 2026-12-03).*
- Contrato común de ley constitutiva, pensado ya para los modelos de la fase 5. *T00 §4 proponía el
  del modelo de usuario (código externo): no entra (spec 008, D1); el contrato documentado es donde
  se añade una ley en el código.*
- *Añadido al abrirla (2026-12-03)*: el material plástico en el modelo, el archivo, la importación de
  la resistencia de OGR Slip2D, el estado de plastificación y la interfaz; Mohr-Coulomb en
  axisimetría (zapata circular de dSN §8.4.4); el hallazgo de la T13 de la 007.
- El factor de resistencia (T05) de cada ley, que viene de la spec 005 (D4); Mohr-Coulomb en
  invariantes, de Souza Neto, Perić y Owen (2008), ec. (6.119).
- **Cerrada el 2026-12-05 (v0.0.18 a v0.0.25).** Lo que salió distinto de lo previsto
  aquí:
  - **el frágil-plástico no tiene solución única.** La caída a residual se decidía dentro de la
    integración del punto y el resultado dependía del camino de las iteraciones; ahora la marca la
    pone el solver, fuera de las iteraciones, repitiendo el incremento (D5 bis). En un modelo de dos
    dimensiones el resultado frágil depende de la malla, y el programa lo dice junto al resultado;
  - **los huecos frágiles (STR-30 y STR-03) se validan con la simetría axial impuesta**, una franja
    en axisimetría, que es como se comprobaron las soluciones cerradas; con el anillo en deformación
    plana no salen. El frente del modelo es un borde de celda, y refinar más allá de 128 elementos
    no mejora;
  - Hoek-Brown entró también en axisimetría, que no estaba previsto, para el caso de STR-03;
  - las zapatas c–φ y circular tardan de 25 a 45 minutos con su malla y se miden en un banco
    (`validacion/banco.py`), no en la suite;
  - el coste por iteración del Mohr-Coulomb subió un 12 % y se recuperó la mitad: el requisito de
    «el mismo coste» no se cumple del todo;
  - al repasar los requisitos para el cierre aparecieron tres cosas de la parte C, arregladas en la
    v0.0.23: la interpretación y el informe fallaban con Hoek-Brown o con valores residuales; el
    informe no decía ni las leyes ni los puntos plastificados (RF-16); y el factor de resistencia
    de un punto se juzgaba con la marca de su elemento;
  - **las zapatas desde el modelo son tres casos nuevos** (013, 014 y 015), hermanos de los 008,
    009 y 010: el modelo guarda la malla del mallador general, y cambiar la malla de un caso es
    cambiar el caso (spec 004, D4). Con el mismo tamaño, la malla general da menos error que la
    estructurada; en las zapatas en faja las mallas más finas no llegan a la última fase (la
    robustez del solver sobre la meseta de colapso, que es de la spec 011).

### Spec 009 — Reducción de resistencia al corte (SSR)
- Algoritmo, con búsqueda del factor crítico, área de búsqueda y de exclusión (15 casos la piden) y
  aplicación por material.
- Resultados: deformación de corte máxima, vectores de desplazamiento, gráfico del SRF.
- Casos SLP-01 y SLP-12: los mismos que valida Slip2D, que da una comparación independiente (no una
  validación) en el mismo modelo.
- *Revisada y aprobada por la propietaria el 2026-12-05* (D1–D17 de su `spec.md`):
  - la fuente es Griffiths y Lane (1999), conseguida y leída; Dawson et al. (1999) sigue por
    conseguir y no bloquea;
  - **SLP-12 pasa a la 010** (necesita el nivel freático); en su lugar, **SLP-10** (Arai y Tagyo,
    ej. 1, sin agua). **La tensión gravitatoria con la superficie real (`TI-GRAV`) pasa a la 010**;
  - **Hoek-Brown en el SSR queda fuera** hasta conseguir Benz et al. (2008) (D9);
  - la cierran seis casos nuevos, 016 a 021: dos zapatas analíticas, los ejemplos 1 y 3 de
    Griffiths y Lane frente a Bishop y Morgenstern y a Taylor, y SLP-01 y SLP-10 como
    comparaciones; todos con flujo asociado o Tresca (D7: con ψ < φ el factor no es único);
  - cuatro versiones, v0.0.26 a v0.0.29, todas en `main`: no toca `rust/`.
- *Cerrada el 2026-12-06 por la propietaria* (la parte D, en la v0.0.30, porque la v0.0.29 fue el solver de la 011):
  los seis casos cumplen en el banco (016 y 017, analíticos, a menos de +0.83 %; 018 y 019 frente a
  Taylor y a Bishop y Morgenstern, −1.3 % y +0.8 %; 020 y 021, comparaciones, −0.5 % y −3.1 %, con
  OGR Slip2D a −0.2 a −0.4 %). Las mallas de los taludes son la más fina de su estudio (H/20; la
  más gruesa que cumplía aún no tenía F estable, decisión de la propietaria). Con ψ = 0 el SSR no da
  un factor (019: 0.98 frente a 1.35; Tschuchnigg: de 1.58 a 1.14 con la malla), lo que lleva la
  011. Hallazgo de memoria: 16 procesos con una malla fina rompían el conjunto de procesos; ahora
  caben los que caben (núcleo v0.2.22), un conjunto roto sigue con la mitad, y cada proceso usa un
  hilo de BLAS.

### Spec 010 — Presiones intersticiales hidrostáticas (si se aprueba P3)
- Nivel freático y líneas piezométricas, Hu, Ru, rejilla de presiones (los siete interpoladores de
  `ogr-core`), agua embalsada como carga, tensiones efectivas, peso por encima y por debajo del nivel.
- *Desde la revisión de la 009 (2026-12-05)*: la tensión gravitatoria con la superficie real del
  terreno (`TI-GRAV`) y el caso SLP-12 con el SSR.
- Geosintéticos para los terraplenes reforzados (GEOSINT, 12 casos; duda 13: falta la rigidez del
  caso SLP-24).
- *Revisada y aprobada por la propietaria el 2026-12-06* (D1–D17 de su `spec.md`):
  - la presión entra en el motor como la fuerza ∫ Bᵀ m p dV (Zienkiewicz y Taylor 2000, ec. 4.46)
    y el motor trabaja en tensiones efectivas; no toca `rust/`;
  - las reglas del agua del núcleo piden un proyecto de Slip2D: **se pide a OGR-Core una capa sin
    proyecto** (`pedido_ogr_core_agua.md`), que la parte B necesita;
  - **dos interpoladores** en la rejilla (TPS e IDW), sin Chugh; u ≥ 0 hasta la fase 4;
  - `TI-GRAV` con K y Kz por material, en efectivas;
  - la cierran **022, SLP-35** (Spencer 1.60 de Duncan, Wright y Brandon 2014, 3 %) y **023,
    SLP-12** (Bishop 1.138, 5.5 %), asociados, y diez identidades;
  - **los geosintéticos pasan a la 016** (D14); SLP-07 (sin la rejilla), SLP-14 (referencias que
    difieren un 7 %) y SLP-104 (ficha distinta de la fuente) no la cierran;
  - cuatro versiones, v0.0.31 a v0.0.34, todas en `main`; **después, la robustez de la 011**
    (decisión de la propietaria del 2026-12-06).
- *Cerrada el 2026-12-06 por la propietaria (v0.0.31 a v0.0.34)*:
  - los dos casos cumplen en el banco: **022** a −0.39 % de Spencer 1.60, con las dos alturas de agua
    dando el mismo intervalo en todas las mallas; **023** a −1.66 % de Bishop 1.138, con OGR Slip2D a
    −0.08 %;
  - las mallas son la más fina de A (H/20); el dominio hondo del 022 y los ajustes del cálculo no
    mueven F;
  - sin criterio: la curva F–L/H de G&L ej. 5, con el mínimo entre L/H = 0.6 y 0.8, y L/H = 1 igual
    al caso 019 prueba a prueba; SLP-14 con Slip2D al lado;
  - se encontraron, al revisar, dos fichas que no sirven tal cual (SLP-104, distinta de la fuente;
    SLP-07, sin los valores de la rejilla), y el estado inicial que dejaba el esqueleto en tracción,
    que se resolvió con las tensiones iniciales efectivas (decisión de la propietaria);
  - **la siguiente es la robustez de la 011**.

### Spec 011 — Rendimiento y robustez del bucle global (P4)
- Ensamblaje y factorización: SuperLU frente a `faer` con A/B en el mismo proceso (método de la
  T13), paralelismo de la integración (`rayon`) si se mide que compensa.
- Bucle de escalones e iteraciones en Rust si la medida lo pide; la referencia en Python sigue siendo
  el oráculo.
- *Confirmado por la propietaria el 2026-11-28*: va en la fase 2. Desde ese día, el motor por defecto
  del programa es el de Rust (los tiempos de los casos, en la spec 011).
- *Ampliada por la propietaria el 2026-11-29*: lleva también la robustez del bucle con flujo no
  asociado (ψ < φ), que la spec 007 dejó como hallazgo (su RF-8): un término viscoso en el retorno y
  relajación a carga constante. El orden respecto de las specs 008 y 009, por decidir al abrirla.
- *Decidido por la propietaria el 2026-12-05*: **la parte del solver se adelanta** y va entre las
  partes C y D de la 009 (su D17), para medir los casos del SSR con el solver que va a quedar. El
  perfil de una fase plástica (caso 014, 2940 T6, motor Rust) da la factorización de SuperLU en el
  51 % del tiempo, montar la matriz dispersa en el 17 % y la integración en Rust en el 3.5 %: el
  reparto por hilos que compensa es el del solver. Lee el ajuste «Procesadores a usar» de la 009
  (D18), por defecto el 50 %, como OGR Slip2D.
- *Hecha la parte del solver (v0.0.29, 2026-12-06)*: `faer` en la variante de Rust, ×2.5 frente a
  SuperLU y con los casos del banco en su tolerancia; los hilos del solver no compensan (uno por
  defecto). **Lo que le deja la 009**: con ψ = 0 el SSR no da un factor (019 con ψ = 0: 0.98 y 0.96
  según la malla, frente a 1.35; el talud de Tschuchnigg: 1.58, 1.50 y 1.14), así que la robustez con
  flujo no asociado es lo que falta para que el SSR sirva con ψ < φ; y el coste de sus casos en el
  banco con 16 procesos: 016 y 017, 20 s; 018, 312 s (18 426 T6); 019, 54 s; 020, 243 s; 021, 126 s.
- *Abierta la parte de robustez el 2026-12-06, con D13–D26 aprobadas por la propietaria* («ok»):
  el camino regularizado (un término viscoso en el retorno, relajación a carga constante y un
  cierre con las leyes sin viscosidad) entra solo cuando el camino normal no converge. Lo llevan
  Mohr-Coulomb y Drucker-Prager; Hoek-Brown y la caída frágil quedan fuera. Las aristas, sin
  fuente, se marcan como tales. En el SSR, F_hoy ≤ F ≤ F_asociado (Radenkovic, Yu 2006). La meseta
  con flujo asociado entra solo como diagnóstico. Cinco partes: E (v0.0.35) a I (v0.0.39); la F, en
  la rama `dev/011-viscoso`. El título pasa a «Rendimiento y robustez del bucle global».
- *Hechas las partes E a I (v0.0.35 a v0.0.39, 2026-12-07)*, y **cerrada la spec por la propietaria
  el mismo día**. El retorno viscoso, en Python y en Rust, probado en un punto de Gauss contra su fuente
  (Hageman et al. 2021; de Souza Neto 2008; Duretz et al. 2019); el camino en `solve_stage`, con
  κ = 1.25 y 1000 relajaciones del estudio; en el modelo, el archivo (versión 6), las operaciones,
  la interfaz y el resultado; y en el SSR. **El 019 con ψ = 0 da 1.359 con H/20 y 1.350 con H/40**,
  frente a 1.35 de Griffiths y Lane (antes 0.98 y 0.96). Hallazgos: en el talud de Tschuchnigg (φ =
  45°) el camino se para en el retorno al vértice con viscosidad, sin fuente (D16), y su factor sigue
  dependiendo de la malla (1.58, 1.50 y 1.25); el SSR con ψ < φ cuesta hasta 24 veces más, porque
  cada prueba que no converge agota sus relajaciones; la meseta de colapso con flujo asociado (013
  con 0.125 m) queda como hallazgo.

### Spec 020 — Complementos del análisis de taludes por SSR (nueva)
- *Revisada el 2026-12-11 (D1–D22)*: la grieta de tracción es una franja sin resistencia a tracción por encima de un contorno
  `tension_crack` (σt = 0 por punto), con el agua de la grieta como presión intersticial hidrostática (los modos de
  `TensionCrackProperties` del núcleo); el sismo pseudoestático, kh y kv por fase en los ejes del modelo, sobre el peso
  del terreno (no sobre las cargas ni el agua embalsada); la curva potencial, una ley nueva de Mohr (JCZ §4.6) con el
  potencial de Mohr-Coulomb instantáneo (ψi = r φi), reducible exactamente (a/F), solo en la referencia en Python (Rust
  la delega); E y c variables con la profundidad desde una cota o desde la cima del estrato, en cada punto de integración
  (la tabla de materiales por punto, sin tocar `rust/`). La conversión de la curva a Hoek-Brown, que la 008 mandó aquí,
  no se hace: Hoek-Brown no se reduce en el SSR (009, D9). Casos 052 (STR-25, la serie de la capa de Gibson deducida
  aquí), 053 (SLP-101, Loukidis et al. 2003), 054 (SLP-46, Duncan y Wright 2005), 055 (SLP-34/100, Baker 2003) y 056
  (SLP-70, ACADS 1(b), comparación).

---

## Fase 3 — Estructuras, discontinuidades y fases de construcción

**Casos:** STR-07 (túnel revestido), STR-21 (bulones), STR-28 (junta que corta un túnel), STR-06
(roca diaclasada). **Dudas de S06:** 1 (fórmulas de bulones de la ficha, a revisar con
Carranza-Torres 2002), 4 (signo del momento de los revestimientos), 12 (dilatancia en juntas).

- **Spec 012 — Fases de construcción completas**: excavación y relleno por fases, cambio de
  material, *load split* (relajación de la tensión de campo), condiciones y cargas por fase en
  totales, fase de instalación de cada soporte. *Revisada el 2026-12-07 (D1–D13)*: la relajación
  retiene una fracción de la **fuerza de excavación**, no de la tensión de campo (convergencia-
  confinamiento, Alcoverro 2009); las condiciones y cargas por fase ya estaban en la 004; sin
  propiedades por fase (D4); la instalación y la retirada de soportes, a cada spec de soporte con el
  convenio de D5; el caso 024 (Salençon con relajación). *Hecha el 2026-12-07 (v0.0.40 a
  v0.0.43; cerrada el mismo día)*: el caso 024 cumple con la malla del 002 (+0.96 % y −1.19 %
  en ur(a)).
- **Spec 013 — Revestimientos**: viga (Euler-Bernoulli o Timoshenko, por decidir con fuente),
  plastificación por capas (Owen y Hinton, T03), sección compuesta, rótulas y momentos, retirada
  automática; convenio de signos de los esfuerzos fijado antes de programar. *Revisada el 2026-12-07
  (D1–D16)*: Euler-Bernoulli y Timoshenko (Crisfield 1991, cap. 7), Euler-Bernoulli por defecto;
  capas perfectamente plásticas sin residual (Crisfield §7.1.2 y de Souza Neto et al. 2008); sección
  compuesta por compatibilidad; rótulas y extremos; peso propio; sin retirada automática; sin
  axisimetría; los diagramas de esfuerzos de revestimientos se adelantan de la 016; casos 025 (STR-07,
  Schwartz y Einstein 1980) y 026 (STR-16, estática).
- **Spec 014 — Bulones**: los cinco tipos en orden de dificultad (anclado en los extremos y
  totalmente adherido; fricción; *tieback*; cable), patrones, pretensado, resultados (T02).
  *Revisada el 2026-12-07 (D1–D16)*: cuatro tipos con un elemento de barra (Crisfield 1991, cap. 2) atado a la malla con las funciones del elemento y una interfaz simétrica; el cable fuera (sin fuente); la solución de STR-21 deducida aquí y contrastada con el manual, con tres erratas suyas corregidas, y STR-21 como comparación (un bulón atado en un punto es, en 2D, una carga puntual); STR-12 y STR-20 validados con la solución cerrada de la barra con interfaz.
- **Spec 015 — Juntas**: elemento junta (Goodman et al. 1968), criterios Mohr-Coulomb,
  Barton-Bandis e hiperbólico, con dilatancia; redes de juntas (T04: Baecher, Veneziano, Voronoi…);
  interacción bulón-junta (Dight 1982). *Revisada el 2026-12-08 (D1–D17)*: el elemento de espesor nulo
  (Vignollet, May y de Borst 2015) integrado en los nudos (Schellekens y de Borst 1993), la ley de
  Lourenço (1996) sin ablandamiento (corte a tracción, Coulomb con dilatancia, la esquina) y
  Barton-Bandis (Barton y Choubey 1977, tope de 70°); la junta abierta sin tracción y sin factor de
  rigidez; la junta que entra en equilibrio (sin la «deformación inicial» de la referencia); nudos
  partidos por sectores en el mallador; las redes deterministas de juntas paralelas (identidad: JCZ
  12.86); el SSR las reduce por defecto; el hiperbólico, las redes estadísticas y el bulón-junta,
  fuera (sin fuentes); casos 030 (STR-28, dos rigideces), 031 (STR-06 y STR-27, plano de debilidad
  de JCZ 3.28), 032 (JNT-23 con un corte de tensiones uniformes) y 033 (STR-26).
- **Spec 016 — Interfaz estructural, elementos infinitos y resultados de soporte**: interfaz
  estructural, elementos infinitos en el contorno (5 casos; fuente por localizar), gráficos de
  bulones, revestimientos y juntas en la interpretación. *Desde la 010 (su D14, 2026-12-06)*: los
  geosintéticos (GEOSINT; SLP-24 y SLP-48), con el elemento de tracción de la 013. *Revisada el
  2026-12-08 (D1–D18)*: el elemento infinito mapeado de Zienkiewicz y Taylor (2000, §9.13), 1/r y
  elástico, con la reacción del contorno fijo como fuerza constante y el aviso de la carga no
  autoequilibrada; la interfaz como revestimiento sobre una línea que se parte como una junta (con
  una tercera copia de los nudos para el revestimiento entre dos juntas); el enlace axial (holgura y
  tope, de Souza Neto et al. 2008) para el geosintético y la punta del pilote; el pilote con el
  fuste escalado por perímetro/(2S); casos 034 (STR-01 infinito), 035 (STR-07 infinito y con
  deslizamiento, Schwartz y Einstein 1980, 2.3), 036 (STR-31) y 037 (SLP-24, comparación).

## Fase 4 — Agua

**Casos:** GW-03, GW-15, CON-01 y la identidad de Charnyi (GW-04 sale: referencia aproximada, spec 017, D15); GW-14, GW-17, GW-18, GW-23 y CON-09 (spec 018, D17); CON-01, CON-02, CON-04 y CON-05 (spec 019, D17). **Dudas de S06:** 11 (cara de filtración en una infiltración
negativa).

- **Spec 017 — Flujo FEM estacionario** reutilizando el de `ogr-core` (ya validado en Slip2D):
  condiciones de altura, presión nula, caudal, rezume; secciones de descarga; líneas de flujo;
  presiones del flujo en el análisis tensional y en el SSR.
- **Spec 018 — No saturado y transitorio**: funciones de permeabilidad y retención, almacenamiento,
  condiciones dependientes del tiempo.
  *Revisada el 2026-12-09 (D1–D20)*: el flujo estacionario no saturado ya lo trajo la 017 (k(ψ));
  aquí, el tiempo de las fases y el transitorio del núcleo, la retención de van Genuchten sin
  defecto, mv, y la tensión efectiva de Bishop (χ de Bishop, Bolzon, Gudehus y Khalili) como la
  presión χ·p que recibe el motor; la exponencial de Gardner, con la tabla log-lineal del núcleo;
  casos 042 a 046 (GW-14, GW-17, GW-18, GW-23 y CON-09, analíticos) y 047 (SLP-67, comparación).
- **Spec 019 — No drenado y consolidación acoplada** (Biot, T09).
  *Revisada el 2026-12-11 (D1–D20)*: el acoplamiento como una estructura más del sistema, en
  Python para las dos variantes (sin tocar `rust/`); el exceso como incógnita; T6/C3; θ; el no
  drenado como paso acoplado de tiempo nulo; casos 048 (CON-01, Terzaghi), 049 (CON-02,
  Mandel), 050 (CON-04, Hill) y 051 (CON-05, Prandtl con cu = c′ cos φ′), con sus soluciones
  deducidas aquí; CON-03 (Booker), por deducir.

## Fase 5 — Modelos constitutivos avanzados

**Casos:** STR-13, CNS-01. **Dudas de S06:** 9 (definición de N en Cam-Clay modificado), 10
(definición de ν12 en la anisotropía). Una *spec* por familia, cada una con su oráculo en Python:
elasticidad anisótropa; Cam-Clay y Cam-Clay modificado; Duncan-Chang; endurecimiento y
ablandamiento; roca diaclasada; Hardening Soil y los de suelo blando (antes, localizar las
publicaciones originales: el catálogo solo cita manuales comerciales para cuatro de ellos).

## Fase 6 — Probabilístico

Estimas puntuales (Rosenblueth; duda 2: la probabilidad de rotura observada no se reproduce con una
normal), Monte Carlo y LHS reutilizando `ogr_core.statistics`; variables de material, junta y
tensión de campo.

## Fase 7 — Campos especiales

Dinámico (Newmark, Rayleigh, contornos absorbentes y de campo libre), térmico (conducción y después
acoplamientos), XFEM (al final, con la ley de junta ya validada en el elemento convencional).

## Después del FEM

Diferencias finitas explícitas y elementos discretos de partículas y bloques, en la misma
aplicación (S01).

---

## Trabajo transversal (en todas las fases)

- **Validación**: cada fase cierra con sus casos; las fichas de los 274 casos se van marcando; los
  que solo tienen otro programa como referencia se apoyan en la fuente científica o en un cálculo
  independiente (por ejemplo, Slip2D en el SSR).
- **Distribución**: ruedas en la CI (ya está) e instalador congelado por versión, a partir del
  congelado de la spec 001.
- **Documentación**: ayuda de usuario, tutoriales y la página de cada caso de validación.
- **Pendientes del análisis de interfaz** (S06): menús contextuales, *Page Setup*, importación DXF
  real, varias fases en *Staged Material Properties*, juntas ubicuas y animación en la
  interpretación; completarlos al abrir la *spec* que los necesite.
- **Integración de los núcleos de Slip2D y FEM2D**: decisión futura (ADR-0002); no se toca Slip2D
  hasta entonces.

## Orden propuesto

1. Decisiones P1–P4.
2. Fase 1: specs 002 → 003 → 004 → 005 → 006 (la 006 puede empezar en paralelo a la 003 si se
   decide P1 pronto).
3. Fase 2: 007 → 008 → 009 → 010 → 011.
4. Fases 3 a 7 en el orden de la hoja de ruta, revisando este plan al cerrar cada fase.
