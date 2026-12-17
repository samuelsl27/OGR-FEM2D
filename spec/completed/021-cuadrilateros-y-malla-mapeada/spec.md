# Spec 021 — Cuadriláteros y malla mapeada

> **Cerrada el 2026-12-12 por la propietaria**, con D1–D19 aprobadas, los tres hallazgos
> aceptados (el Q4 con ψ = 30° con 64 × 256 y el 060 con h0 = 0.125, fuera de la familia escrita;
> las zapatas con Q8 con las 50 iteraciones por defecto) y «Los RF, uno a uno».
>
> **Hecha el 2026-12-12 (v0.0.83 a v0.0.87)**, pendiente de cerrar por la propietaria. Los casos:
> 057 (STR-01, Kirsch por el programa con malla mapeada de 900 Q8: σθ +0.18 %, u_r 0.057 %), 058
> (STR-02, Salençon: Q8 con 8 × 32 a −0.06 y −0.09 %; Q4 a −0.95 % con 32 × 128 y ψ = 0), 059
> (STR-05, Prandtl con 962 Q8: +1.85 %) y 060 (Cox et al. con 3848 Q8 en axisimetría: +1.44 %), los
> dos últimos en el banco. Mohr-Coulomb abierto con Q4 y Q8 en deformación plana y con Q8 en
> axisimetría. **Tres hallazgos para su OK** (CHANGELOG_v0.0.87): el Q4 con ψ = 30° solo cumple con
> 64 × 256, fuera de la familia escrita; las zapatas con Q8 necesitan las 50 iteraciones por defecto
> del programa, no las 25 de los estudios del 008; y 060 solo cumple con h0 = 0.125, fuera de la
> familia escrita. Lo que queda para su OK: D1–D19, los tres hallazgos y «Los RF, uno a uno».
>
> **Revisada el 2026-12-12 y abierta por la propietaria** («vamos a continuar con el desarrollo de
> la spec 021 … hasta completar la spec»). Las dudas del borrador pasan a decisiones (D1–D19)
> tomadas con el código de la v0.0.82, el núcleo `ogr-core` v0.2.26 y las fuentes de
> `Referencias/Bibliografia` leídas para ello. **Las decisiones van con este documento para su OK**;
> las de fondo, las primeras a revisar: abrirla sin un caso que la exija físicamente (D1), la
> integración 2 × 2 de los dos elementos (D3), la plasticidad abierta solo donde un caso la valida
> (D6), la malla mapeada por funciones de mezcla con cuatro esquinas por región (D8) y lo que se
> niega con cuadriláteros (D12). El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D18):
> **v0.0.83** (A, el motor), **v0.0.84** (B, la malla), **v0.0.85** (C, el modelo, el archivo 16,
> los resultados, las operaciones y el informe), **v0.0.86** (D, la ventana) y **v0.0.87** (E, los
> casos 057 a 060 y el cierre). Lo que sigue a la revisión es el alcance revisado; donde el
> borrador no coincida, mandan las decisiones.

## Revisión del 2026-12-12

### Lo que hay hoy en el código (v0.0.82)

- **El motor** (`engine/`): T3 y T6, en deformación plana y en axisimetría; **un tipo de elemento
  por modelo** (regla `element_kind`). La geometría del elemento es la del elemento
  isoparamétrico de `engine/reference/triangle.py` con las funciones de forma de `element_t3` o
  `element_t6`, en coordenadas de área, con las reglas de la tabla 9.2 de Zienkiewicz y Taylor
  (`quadrature.py`, D1 de la 002).
- **Lo que cruza la interfaz de las variantes no depende del elemento**: por punto de
  integración, los k nudos de su elemento, dN/dx, dN/dy, el peso y N/r
  (`interface.Geometry`). **La variante de Rust lee k de la anchura de `nodes`**: **un Q4
  (k = 4) o un Q8 (k = 8) se integra en Rust sin tocar `rust/`** (la de NumPy, la de la prueba de
  concepto, es solo T6 y no se mantiene)
  (`rust/src/lib.rs`, `triangle.rs`: los bucles van de 0 a k). Lo que sí depende del elemento está
  en Python: las funciones de forma, la regla, los lados (`loads.side_nodes`, el lado k de la
  esquina k a la k + 1 módulo 3), la inversión del mapa (`loads.local_coordinates`), las reglas
  del modelo (`element_kind`, `degenerate_element`, los lados de las juntas y de los infinitos),
  la extrapolación de las juntas (`analysis`, el T6) y el acoplamiento (T6/C3, 019).
- **La plasticidad solo con lo validado**: la regla `plasticity_not_validated` abre cada ley con
  el elemento y el análisis de los casos que la validaron (Mohr-Coulomb y Hoek-Brown con T6 en los
  dos análisis; Drucker-Prager y la curva potencial con T6 en deformación plana).
- **La malla** (003): la graduada y la uniforme del refinamiento de Delaunay del núcleo
  (triángulos), el T6 por promoción (`mesh/quadratic.py`), la malla radial de un hueco
  (`mesh/radial.py`, D8 de la 003: una rejilla polar **partida en triángulos**), y para el motor y
  los casos, el cuarto de corona (`engine/mesh_radial.py`) y el rectángulo graduado
  (`engine/mesh_structured.py`), **también partidos en triángulos**. El paso 1 (`discretize.py`)
  ya da los nudos de cada segmento con sus divisiones forzadas (D10 de la 003): es lo que necesita
  una malla mapeada.
- **Lo que recorre los elementos fuera del motor** supone triángulos en muchos sitios: el mapa de
  contornos (`mesher.boundary_map`), la recuperación (`results/recovery.py`, SPR con lados de
  triángulo), el dibujo (`results/drawing.py`, la subdivisión en coordenadas de área), la
  localización (`results/locate.py`, `queries.py`), el agua (`model/water.py`), el campo inicial
  (`model/field.py`), la grieta (`model/cracks.py`), las cargas de lado (`model/loads.py`), las
  juntas y las interfaces (`mesh/joints.py`, `interfaces.py`), los infinitos, los bulones y los
  revestimientos (`model/infinite.py`, `bolts.py`, `liners.py`), el flujo (`model/flow.py`, el T6
  partido en cuatro T3 para el núcleo) y el lienzo (`gui/canvas/view.py`).
- El archivo va por la **versión 15**; `mesh_settings.nodes_per_element` admite 3 y 6.

### El núcleo (`ogr_core` v0.2.26) y OGR Slip2D

- `ogr_core.fem` (`generator`, `mesh`, `refine`, `seepage`): triángulos de tres nudos, para la
  filtración y el refinamiento. **Nada de cuadriláteros ni de mallas mapeadas.** OGR Slip2D
  tampoco los tiene (malla de triángulos para su flujo).
- **Nada que pedir a OGR-Core** (D19): los elementos son del motor y la malla mapeada de este
  programa; el flujo del núcleo sigue en triángulos, y con cuadriláteros se niega (D12).

### Las fuentes

| Qué | Fuente | Dónde |
|---|---|---|
| Funciones de forma del cuadrilátero bilineal, N_i = ¼(1 + ξ0)(1 + η0), ξ0 = ξ ξi | Zienkiewicz y Taylor (2000), §8.6, ec. (8.22) | pág. 173 (PDF 189) |
| El serendípito cuadrático (Q8): esquinas ¼(1 + ξ0)(1 + η0)(ξ0 + η0 − 1); lados ½(1 − ξ²)(1 + η0) y ½(1 + ξ0)(1 − η²); el orden 1, 2, 3, 4 en las esquinas y 5 (1-2), 6 (2-3), 7 (3-4), 8 (4-1) en los lados | Zienkiewicz y Taylor (2000), §8.6, ec. (8.23) y fig. 8.10 | págs. 174–175 (PDF 190–191) |
| Gauss-Legendre: abscisas y pesos (n = 2: ±1/√3, 1); la regla producto sobre el cuadrado, ec. (9.40); exacta hasta el grado 2n − 1 en cada dirección | Zienkiewicz y Taylor (2000), §9.8.2–9.9, tabla 9.1 | págs. 219–221 (PDF 235–237) |
| El orden de integración sin pérdida de convergencia: cuadriláteros parabólicos con 2 × 2; la singularidad por integración (un Q8 solo con 2 × 2: 13 incógnitas > 12 relaciones; dos ya no; el Q4 con un punto, singular) | Zienkiewicz y Taylor (2000), §9.11.2–9.11.3, fig. 9.14 | págs. 224–226 (PDF 240–242) |
| La prueba de la parcela (A, B, C) y la del elemento solo; el modo de energía nula del Q8 con 2 × 2, que desaparece al ensamblar | Zienkiewicz y Taylor (2000), §10.3–10.4, figs. 10.2, 10.4 y 10.5 | págs. 253–256 (PDF 269–272) |
| El elemento curvo: jacobiano sin cambio de signo; el nudo intermedio en la mitad central del lado | Zienkiewicz y Taylor (2000), §9.2, fig. 9.6 | págs. 205–206 (PDF 221–222), como en la 003 |
| **La malla por mapeo con funciones de mezcla** (Gordon y Hall): P = Pξ + Pη − PξPη con la interpolación lineal N1 = (1 − ξ)/2, N2 = (1 + ξ)/2 entre los lados; reproduce exactamente los cuatro lados | Zienkiewicz y Taylor (2000), §9.12, ecs. (9.45)–(9.49), figs. 9.15–9.16 | págs. 226–229 (PDF 242–245) |
| El Q4 con 2 × 2 «usualmente»; el **Q8 con 2 × 2 (reducida) casi siempre en plasticidad en deformación plana y axisimetría** con flujo isócoro, por el bloqueo volumétrico | de Souza Neto, Perić y Owen (2008), §4.1.3 | págs. 91–93 (PDF 116–118) |
| El bloqueo volumétrico de los elementos de bajo orden con flujo plástico isócoro; en pequeñas deformaciones el Q8 con cuatro puntos da soluciones satisfactorias | de Souza Neto, Perić y Owen (2008), cap. 15, introducción | págs. 647–648 (PDF 672–673) |
| El Q8 con integración reducida (cuatro puntos) en el SSR de taludes | Griffiths y Lane (1999) | pág. 388 (PDF 3) |
| La recuperación SPR con el polinomio del desplazamiento del elemento, ec. (14.28); las parcelas de cuadriláteros de 4 y 8 nudos y los nudos que determinan; los puntos de Gauss como puntos de muestreo | Zienkiewicz y Taylor (2000), §14.2–14.4, ecs. (14.28)–(14.31), figs. 14.6 y 14.8 | págs. 374–379 (PDF 390–395) |

**Erratas y observaciones**: de Souza Neto et al. (2008), ec. (4.42), da N2 = ¼(1 − ξ + η − ξη),
que vale 1 en (−1, 1), y N4 = ¼(1 + ξ − η − ξη), en (1, −1), mientras su fig. 4.5 numera 2 en
(1, −1) y 4 en (−1, 1): las dos están cambiadas respecto de la figura. Aquí manda Zienkiewicz y
Taylor, ec. (8.22), que no depende de una numeración. **No están** Hughes (1980, B-bar), Nagtegaal,
Parks y Rice (1974, el bloqueo), Gordon y Hall (1973) ni Hinton y Campbell (1974): lo que hace
falta de ellos lo da Zienkiewicz y Taylor.

### Las fichas releídas

- **Ningún caso lo exige por la física** (la duda 1 del borrador, comprobada): STR-13 y STR-29 son
  un solo Q8 axisimétrico con un estado homogéneo (un triaxial de Cam-Clay y uno de Duncan-Chang,
  specs 023 y 022): el estado homogéneo lo da exacto cualquier elemento que pase la prueba de la
  parcela (Zienkiewicz y Taylor, §10.3), y los T6 la pasan. DYN-08 y DYN-09 (fase 7) reparten la
  masa en los mismos nudos con dos triángulos por cuadrado. CON-07 (sin referencia) y GW-09
  (aproximada y otro programa) no validan un elemento.
- **Los que nombran el elemento y ya están validados con T6**: STR-01 (Q8; casos 001, 005 y 034),
  STR-02 (Q4; 002 y 024), STR-05 (T6 y Q8; 008 y 013), STR-07 y STR-21 (Q4; 025, 035 y 029),
  STR-30 y STR-03 (Q4; 011 y 012). De Souza Neto et al. (2008) validan sus zapatas con Q8: el caso
  008 anota «menos del 1 % con 135 Q8» (su §8.4.3) y el 010 (Cox, §8.4.4) necesitó 7696 T6 y 45
  minutos para el 3 % (va en el banco).
- **La reproducción P02** (S06, duda 4 del borrador): con la malla radial de 840 elementos del
  programa de referencia, Q4 −11.1 % y Q8 −1.9 % en u_r(a) de STR-02. Es lo que dio ese programa
  con su malla, no un valor esperado: dice que con malla gruesa el elemento importa.
- **El diálogo D02**: el programa de referencia ofrece T3, T6, Q4 y Q8 con todas sus mallas y
  hace cuadriláteros también en la radial. Sin una fuente de mallado no estructurado de
  cuadriláteros, aquí los cuadriláteros van solo en las mallas estructuradas (D8, D9).

### Decisiones

| # | Duda | Decisión | Por qué |
|---|---|---|---|
| D1 | 1. ¿Un caso que la exija? | **Ninguno por la física** (arriba). **Se abre por decisión de la propietaria (2026-12-12)**, que sustituye al primer criterio de finalización. Lo que la justifica: el elemento de las fichas de STR-01, -02 y -05; el Q8 con integración reducida de las fuentes de plasticidad (de Souza Neto et al. 2008; Griffiths y Lane 1999), que converge con muchos menos elementos (el 010 con T6 va al banco); y las mallas estructuradas (`MALLA-GRAD`, 37 casos del índice). La cierran los casos 057 a 060 (D17) | La regla 9 deja a cada caso su elemento; abrirla es decisión suya |
| D2 | — : los elementos | **Q4 y Q8 isoparamétricos**: el Q4 de la ec. (8.22) y el **serendípito** de ocho nudos de la ec. (8.23) de Zienkiewicz y Taylor (2000). Orden: las cuatro esquinas en sentido antihorario y, en el Q8, el nudo del lado k (de la esquina k a la k + 1, módulo 4) en el lugar 4 + k (fig. 8.10). El de nueve nudos (Lagrange), fuera: mejor con distorsión (§9.7), pero ninguna ficha lo pide | La fuente; el convenio de los lados de los triángulos (lado k de la esquina k a la k + 1) |
| D3 | — : la integración | **Gauss-Legendre 2 × 2 en los dos** (tabla 9.1, ec. 9.40): en el Q4 es la normal (exacta en el elemento sin distorsionar); en el Q8 es la **reducida**, la de las fuentes de plasticidad (de Souza Neto et al., §4.1.3; Griffiths y Lane), suficiente para no perder el orden de convergencia (§9.11.2). La de 3 × 3 no se ofrece (regla 7: nadie la pide). El modo de energía nula del Q8 solo (fig. 10.5) se prueba: un Q8 con el mínimo de apoyos es singular y dos no (fig. 9.14). Los puntos son interiores: en axisimetría ninguno cae en el eje (D1 de la 002) | §9.11, fig. 9.14; de Souza Neto et al. |
| D4 | 2. Mezcla de elementos | **Un tipo por modelo**: T3, T6, Q4 o Q8. Sin mezcla (la interfaz de las variantes pasa k fijo por llamada). Rust, sin cambios: recibe dN/dx, dN/dy, el peso y N/r por punto (la variante de NumPy, la de la prueba de concepto, sigue solo con T6) | Lo que hay; sin un caso que pida la mezcla |
| D5 | — : axisimetría | Las mismas reglas: B con la fila de ε_θ = u/r (ec. 5.6) y el peso por 2πr, como el T6 | §5.2; los puntos de Gauss son interiores |
| D6 | — : plasticidad | **La regla `plasticity_not_validated` se abre solo donde un caso de esta spec valide** (como en la 008): Mohr-Coulomb con Q8 en deformación plana (casos 058 y 059) y en axisimetría (060), y con Q4 en deformación plana (058), **si sus casos cumplen**. Drucker-Prager, Hoek-Brown y la curva potencial siguen solo con T6. **Sin B-bar ni otra mejora del Q4** (Hughes 1980 no está): con flujo isócoro (ψ = 0 o φ = 0) el Q4 con 2 × 2 puede bloquearse (de Souza Neto et al., cap. 15); si el caso 058 lo muestra, es un hallazgo y la regla lo dice | Regla 8 y la práctica de la 008 |
| D7 | — : calidad (RF-3) | **det J > 0 en todo el elemento**, como el T6 (§9.2). Q4: det J es lineal en ξ y en η (el término ξη se cancela), así que su mínimo sobre el cuadrado está en una esquina: se comprueba exacto en las cuatro (equivale a un cuadrilátero convexo). Q8: en los nudos, los puntos de Gauss y una rejilla de 9 × 9 en (ξ, η): **un mínimo muestreado, no exacto**, y se dice | §9.2; cálculo elemental para el Q4 |
| D8 | 3. Malla mapeada | **Una clase de malla nueva, `mapped`**, por las funciones de mezcla de Zienkiewicz y Taylor (2000), §9.12: (a) cada región tiene **cuatro esquinas**, los puntos de su contorno donde gira (no lo son los puntos entre dos segmentos rectos alineados; un arco cuenta como lado) y ningún hueco; (b) los nudos de cada lado son los del paso 1 (`discretize`), con las divisiones forzadas de sus segmentos o, sin ellas, ceil(L/h) con el tamaño `size` de los ajustes; (c) **los lados opuestos con las mismas divisiones**: los lados de un solo segmento se igualan solos (al mayor de su cadena de lados opuestos, o a la forzada de la cadena; dos forzadas distintas, un error), los de varios segmentos tienen que casar ya, y si no **se dice** qué región y qué lados (RF-2); (d) el interior por la ec. (9.49) discreta, con el índice del nudo como parámetro de cada lado (nuestra elección: reproduce los nudos del contorno y, en un cuadrilátero de lados rectos con divisiones iguales, el mapa bilineal); (e) Q4 y Q8 de las celdas; **T3 y T6 partiendo cada celda por su diagonal más corta** (la duda 3: entra aquí); el nudo intermedio del Q8 y del T6, en el centro del lado o en el arco (D4 de la 003). Las ventanas y las juntas, con cuadriláteros, se niegan; con T3 y T6 la malla mapeada vale para todo lo que vale una de triángulos | §9.12; sin fuente de mallado no estructurado de cuadriláteros, solo mallas estructuradas |
| D9 | — : las otras mallas | **Q4 y Q8 en la malla radial** de la 003 (cada celda polar es un cuadrilátero, sin diagonal; los lados de r constante, en el arco), en el cuarto de corona y en el rectángulo de los tests y los casos (`engine/mesh_radial.py`, `engine/mesh_structured.py`). La graduada y la uniforme siguen siendo de triángulos: pedir Q4 o Q8 con ellas se niega | D02: la radial da cuadriláteros; sin fuente para las otras |
| D10 | — : cargas | Las cargas de lado con las funciones del lado (dos o tres nudos, las de hoy) en los lados del cuadrilátero; las de masa con la regla del elemento; la carga puntual, con el mapa invertido por Newton desde (0, 0) y dentro si |ξ|, |η| ≤ 1 (al redondeo) | Lo de la 002, generalizado |
| D11 | — : resultados | La SPR de la 005 con **el polinomio del desplazamiento del elemento** (ec. 14.28): [1, x, y, xy] en el Q4 y [1, x, y, x², xy, y², x²y, xy²] en el Q8; las parcelas en las esquinas interiores, que determinan la esquina y los nudos de los lados que salen de ella (fig. 14.8); en los triángulos, **los mismos bits** (el método no cambia de número). El dibujo subdivide el cuadrado de referencia; la localización invierte el mapa del cuadrilátero | §14.4 |
| D12 | — : lo que se niega con cuadriláteros | **Se niegan, cada cosa con su regla y su frase**: las juntas, las interfaces estructurales, los pilotes y los geosintéticos (la malla parte nudos de triángulos, `mesh/joints.py`); los elementos infinitos; los bulones; los revestimientos; el flujo por elementos finitos y sus presiones (`fem`, el núcleo en triángulos); la consolidación (ya se niega: T6/C3, D3 de la 019). En el motor se niegan las juntas, los infinitos y los bulones con Q4 o Q8 (las vigas y los enlaces no dependen del elemento). Con la malla mapeada de T3 o T6, nada de esto se niega | Ningún caso de la spec los usa con cuadriláteros; cada uno, cuando un caso lo pida |
| D13 | — : lo que sí va | El peso, la tensión inicial (constante y gravitatoria, por estratos), las fases (excavación, relleno, cambio de material, relajación), las cargas, el agua hidrostática y las piezométricas (010), la grieta y el sismo (020), las propiedades variables (020), el SSR (009) y el camino regularizado (011): lo que solo pide puntos de integración, esquinas o lados | Lo que no depende del tipo de elemento, generalizado |
| D14 | — : el archivo | El `.ogrfem2d` pasa a la **versión 16** (lee la 15): `mesh_settings.nodes_per_element` admite 4 y 8, `kind` admite `mapped`, y la malla guardada, elementos de 4 y 8 nudos. Sin campos nuevos: el cambio de versión es para que un programa anterior diga «ábrelo con uno posterior» y no un error de la malla | Como cada spec que amplía el archivo |
| D15 | — : operaciones e informe | `mesh_settings` admite los elementos y la clase nuevos; el catálogo y el informe dicen el elemento y la regla (**«2 × 2, reducida»** en el Q8, regla 12) y, en una malla mapeada, las divisiones de cada lado y el tamaño | Reglas 3 y 12 |
| D16 | — : la ventana | En el diálogo de la malla, la clase «Mapeada» (con su tamaño) y los elementos Q4 y Q8; el lienzo dibuja los cuadriláteros (con el lado curvo del Q8) y los contornos de resultados sobre ellos; las negativas de D12 en la lista de problemas, con su frase y su traducción | Reglas 2 y 3 |
| D17 | Validación | **057, STR-01** (Kirsch, Jaeger, Cook y Zimmerman 2007, §8.4) **a través del programa**: el cuadrado de 100 m con el hueco de 1 m del caso 005 en bloques de cuatro lados, malla mapeada de Q8, 0.5 %; **058, STR-02** (Salençon 1969, la solución del caso 002): el cuarto de corona con **Q4 y con Q8**, ψ = 0 y ψ = 30°, 2 %; **059, STR-05** (Prandtl, la zapata del caso 008) con Q8: 2 % y la meseta; **060** (Cox et al. 1961, por de Souza Neto et al. §8.4.4, la zapata circular del 010) con Q8 en axisimetría: 3 % y la meseta. La malla de cada uno, por su estudio (regla 9), las tolerancias, las de sus casos hermanos, escritas antes de medir (T0b). Identidades en la suite: la prueba de la parcela (A y C) de Q4 y Q8, rectos y distorsionados, en deformación plana y en axisimetría; el Q8 solo singular y dos no; la regla de Gauss exacta hasta su grado; las fuerzas de una carga de lado y de masa contra su integral; la malla mapeada de un cuadrilátero recto = el mapa bilineal; los nudos del arco en el círculo; las tres variantes iguales | Una referencia externa por elemento y análisis donde se abre la plasticidad |
| D18 | Partes y versiones | **Cinco partes en `main`** (no se toca `rust/`): **A, v0.0.83**, el motor (los elementos, la regla, las cargas, las reglas del modelo, la parcela); **B, v0.0.84**, la malla (la mapeada, la radial, la calidad, el mapa de contornos); **C, v0.0.85**, el modelo, el archivo 16, la recuperación, el dibujo, las operaciones y el informe; **D, v0.0.86**, la ventana; **E, v0.0.87**, los casos 057 a 060 y el cierre | Como la 017 a la 020 |
| D19 | — : el núcleo | **Nada que pedir a OGR-Core**: ni elementos ni malla mapeada son del núcleo; el flujo del núcleo sigue con triángulos (D12) | RF-8 del proyecto |

### Consecuencias en el resto del proyecto

- **El plan de desarrollo**: la fila de la 021 (abierta, sin fase) y la decisión P2 («Q4 y Q8
  cuando haya mallado mapeado»), cumplida.
- **Las specs 022 y 023**: sus ensayos de un elemento (STR-29, STR-13) pueden usar un Q8, pero un
  Q8 solo con 2 × 2 tiene un modo de energía nula (D3): o T6, o dos Q8, o la regla de 3 × 3 si un
  caso la pide.
- **OGR-Core**: nada.

## Antes de abrirla: reevaluar esta spec

*(Todos hechos el 2026-12-12: lo encontrado, en «Revisión del 2026-12-12».)*

- [x] Contrastarla con el código de este programa y con las specs cerradas desde el 2026-11-23.
- [x] Mirar qué tienen ya OGR Slip2D y `ogr_core` en la etiqueta fijada.
- [x] Leer y comprobar las fuentes de «Validación numérica» y de «Fuentes por conseguir».
- [x] Releer las fichas de los casos que la cierran y su «Seguimiento».
- [x] Convertir las «Dudas abiertas» en decisiones propuestas (D1–D19).

## Depende de

- Spec 002 (motor, cuadraturas, axisimetría), 003 (mallador, discretización), 005 (recuperación y
  dibujo), 008 (las leyes plásticas que se abren con cuadriláteros) y los casos 001, 002, 005, 008 y
  010, de los que salen los nuevos.

## Contexto y objetivo

La hoja de ruta ponía T3, T6, Q4 y Q8 en la fase 1; la decisión P2 dejó T6 y T3 y aplazó los
cuadriláteros y el mallado mapeado hasta que una spec los pidiera. Esta spec trae los dos
cuadriláteros isoparamétricos (Q4 y Q8) en deformación plana y en axisimetría, con la integración
de las fuentes de plasticidad, una malla mapeada de regiones de cuatro lados (que también da
triángulos) y los cuadriláteros en la malla radial, y los valida con cuatro casos de los que ya se
validaron con T6.

**Qué casos los piden** (recuento del índice, `00_INDICE.md`): `EL-Q4`, 14 casos (STR-02, -03,
-07, -15, -21, -30; CON-10, -11; DYN-05 a -09; GW-09) y `EL-Q8`, 9 (STR-01, -05, -08, -11, -13,
-18, -19, -29; CON-07). Ninguno lo necesita por la física (revisión, arriba).

## Usuarios / actores

- **El ingeniero** que quiere una malla estructurada (un terraplén, una columna, una probeta, un
  túnel en bloques); **los casos de validación** que se cierran con el elemento de su ficha;
  **el motor**, que admite dos elementos más.

## Historias de usuario

- H1: Como ingeniero quiero mallar un modelo de regiones de cuatro lados con una malla mapeada,
  con divisiones por lado, de cuadriláteros o de triángulos.
- H2: Como ingeniero quiero calcular con Q4 o Q8, en deformación plana o en axisimetría, y que la
  plasticidad solo se me permita donde está validada.
- H3: Como ingeniero quiero ver los resultados de una malla de cuadriláteros como los de una de
  triángulos (contornos, consultas, tablas).

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA calcula Q4 y Q8 en deformación plana y en axisimetría con Gauss 2 × 2 (D2, D3,
  D5), en la referencia en Python y en Rust, con los mismos números (la de NumPy es la de la prueba
  de concepto, solo T6, y no se mantiene).
- RF-2: CUANDO la malla es `mapped`, EL SISTEMA malla cada región de cuatro esquinas por funciones
  de mezcla con los nudos de sus lados (D8), y SI una región no tiene cuatro esquinas, tiene huecos
  o sus lados opuestos no casan, ENTONCES lo dice con la región y los lados.
- RF-3: EL SISTEMA comprueba que det J > 0 en todo cuadrilátero (exacto en el Q4, muestreado en el
  Q8, D7) y no entrega una malla que no lo cumpla.
- RF-4: EL SISTEMA rechaza la mezcla de tipos de elemento en un modelo (D4).
- RF-5: EL SISTEMA da Q4 y Q8 en la malla radial, el cuarto de corona y el rectángulo, y los
  rechaza con la graduada y la uniforme (D9).
- RF-6: EL SISTEMA aplica cargas de lado, de masa y puntuales sobre cuadriláteros con sus fuerzas
  consistentes (D10).
- RF-7: EL SISTEMA recupera, dibuja y consulta los resultados de una malla de cuadriláteros (D11).
- RF-8: SI un modelo con Q4 o Q8 tiene juntas, interfaces, pilotes, geosintéticos, infinitos,
  bulones, revestimientos, flujo por elementos finitos o consolidación, ENTONCES EL SISTEMA lo
  niega con su regla (D12); SI tiene una ley plástica sin caso con ese elemento y análisis,
  ENTONCES lo niega con `plasticity_not_validated` (D6).
- RF-9: EL SISTEMA guarda y abre los modelos con cuadriláteros y malla mapeada (archivo 16, D14),
  y los dice en el informe y con el resultado (D15).
- RF-10: Todo lo anterior es alcanzable desde los menús de la ventana (D16).

## Validación numérica

| Caso | Fuente científica | Qué se compara |
|---|---|---|
| 057 (STR-01) | Kirsch (1898), en Jaeger, Cook y Zimmerman (2007), §8.4, ecs. (8.90)–(8.92) | σθ en los puntos de Gauss del primer anillo y u_r en los nudos de la pared, 0.5 %, con la malla mapeada de Q8 del programa |
| 058 (STR-02) | Salençon (1969), la solución del caso 002 (spec 001, D8) | u_r(a), 2 %, y R0, con Q4 y con Q8, ψ = 0 y ψ = 30° |
| 059 (STR-05) | Prandtl (1921), por de Souza Neto et al. (2008), §7.5.4 | P_lim = (2 + π) c, 2 %, y la meseta, con Q8 |
| 060 | Cox, Eason y Hopkins (1961), por de Souza Neto et al. (2008), §8.4.4 | P_lim = 20.1 c, 3 %, y la meseta, con Q8 en axisimetría |
| Identidades | Zienkiewicz y Taylor (2000), §9.8–9.12 y §10.3–10.4 | Parcela A y C (deformación plana y axisimetría, rectos y distorsionados); Q8 solo singular; Gauss exacto; cargas contra su integral; la malla mapeada de un cuadrilátero recto; variantes idénticas |

## Fuentes por conseguir

- Ninguna imprescindible. Hughes (1980, B-bar), Nagtegaal, Parks y Rice (1974) y Gordon y Hall
  (1973) completarían D6 y D8; lo que se usa de ellos está en Zienkiewicz y Taylor (2000).

## Requisitos no funcionales

- Un caso ya validado no cambia de elemento (regla 9): los casos nuevos son 057 a 060.
- Un modelo de triángulos da **los mismos bits** que antes (la suite entera).
- Sin dependencias nuevas; sin tocar `rust/` ni OGR-Core.

## Casos límite

- Cuadrilátero cóncavo o casi triangular: det J ≤ 0 en una esquina, rechazado (D7).
- Nudo intermedio del Q8 sobre un arco: en el arco; si el arco gira demasiado para la celda, el
  jacobiano lo rechaza (D7).
- Región de cuatro lados con un lado curvo: válida (D8). Un círculo de cuatro arcos: cuatro
  esquinas a 180°, celdas degeneradas en ellas, rechazado por el jacobiano (se malla con un núcleo
  cuadrado y cuatro bloques).
- Malla mapeada junto a una no estructurada: no hay mezcla; una malla es de una clase (D8).
- Un Q8 solo con el mínimo de apoyos: matriz singular, y el solver lo dice (D3).

## Fuera de alcance

- Elementos de nueve nudos, de orden superior o incompatibles; B-bar y otras mejoras del Q4;
  la regla de 3 × 3; el refinamiento adaptativo.
- Cuadriláteros en la malla graduada o uniforme (mallado no estructurado de cuadriláteros).
- La mezcla de triángulos y cuadriláteros.
- Con cuadriláteros: juntas, interfaces, pilotes, geosintéticos, infinitos, bulones,
  revestimientos, flujo por elementos finitos y consolidación (D12).
- La razón de crecimiento por segmento en la malla mapeada (graduar con bloques, de momento).

## Criterios de finalización

- [x] La propietaria la abre (D1, 2026-12-12), en lugar de «un caso que lo exige»
- [x] Decisiones D1–D19 aprobadas por la propietaria (2026-12-12)
- [x] Todos los RF con su test en verde, y la regla 7 en cada ajuste nuevo
- [x] Los casos 057 a 060 dentro de la tolerancia fijada antes de medir, con su estudio de malla
  (tres ampliaciones después de medir, aceptadas por la propietaria el 2026-12-12: CHANGELOG_v0.0.87)
- [x] Changelog con lo encontrado

## Los RF, uno a uno (2026-12-12)

| RF | Estado | Dónde |
|---|---|---|
| RF-1 | Hecho: Q4 y Q8 con 2 × 2 en los dos análisis, la referencia y Rust iguales (NumPy, la de la prueba de concepto, no) | `element_q4.py`, `element_q8.py`, `quadrature.GAUSS_2X2`; `test_quadrilaterals_v0083` (la parcela, el modo singular, Rust) |
| RF-2 | Hecho: la malla mapeada, con las esquinas, la igualación de las divisiones y sus negativas con la región y los lados | `mesh/mapped.py`; `test_mapped_mesh_v0084` |
| RF-3 | Hecho: det J > 0, exacto en el Q4 (esquinas) y muestreado en el Q8 (nudos, Gauss y 9 × 9) | `mesh/checks.py`, `engine/model.py`; `test_mapped_mesh_v0084`, `test_quadrilaterals_v0083` |
| RF-4 | Hecho: un tipo por modelo | `element_kind`; `test_quadrilaterals_v0083` |
| RF-5 | Hecho: radial, cuarto de corona y rectángulo con Q4 y Q8; graduada y uniforme, negados | `mesh/radial.py`, `engine/mesh_radial.py`, `engine/mesh_structured.py`, `geometry.ELEMENTS` |
| RF-6 | Hecho: lado, masa y puntual contra su integral | `loads.py`; `test_quadrilaterals_v0083` |
| RF-7 | Hecho: SPR con el polinomio del elemento, dibujo, consultas | `results/`; `test_quadrilaterals_model_v0085` |
| RF-8 | Hecho: la regla `quadrilaterals` del modelo y las del motor (juntas, infinitos, bulones); `plasticity_not_validated` por la tabla `VALIDATED` | `model/model.py`, `engine/model.py`; `test_quadrilaterals_model_v0085`, `test_quadrilaterals_v0083` |
| RF-9 | Hecho: el archivo 16, el informe, las operaciones | `ogr_file.py`, `report/info.py`, `api/ops/mesh.py`; `test_quadrilaterals_model_v0085` |
| RF-10 | Hecho: Malla > Ajustes de la malla | `gui/dialogs/mesh_setup.py`; `test_gui_quadrilaterals_v0086` |

## Dudas abiertas

Las cuatro del borrador, resueltas en las decisiones: la 1 en D1, la 2 en D4, la 3 en D8 (la malla
mapeada de triángulos entra aquí) y la 4 en la revisión (P02 no es un valor esperado).
