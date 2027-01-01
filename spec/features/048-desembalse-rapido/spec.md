# Spec 048 — Desembalse rápido

> **Nota (2027-01-01)**: la 040 ya puso la unidad de tiempo del proyecto (018-15, v0.0.202). D9 de aquí queda resuelta: ya no hay que escribir
> segundos en la ventana.

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla.
>
> Recoge **una entrada** de `spec/pendientes.md`, la de su tabla en `spec/plan-de-cierre.md`, §1:
> [010-08](../../pendientes.md#p-010-08), el desembalse rápido y el exceso de presión por carga, «con el
> transitorio (018) y la consolidación (019) en vez de las funciones de equilibrio límite del núcleo», con
> VER-SLP-120 como caso.
>
> Añade lo que la reproducción de los ejemplos del programa de referencia (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`,
> fuera del repositorio; su `00_NECESIDADES.md`, §5, e I-89 de `_interfaz/hallazgos_fem2d.md`) dice de
> [018-09](../../pendientes.md#p-018-09): **la lluvia como función del tiempo**. EJ-UNS-01 da una lluvia horaria
> de 273 puntos hasta las 271 h; hoy se monta con una fase por tramo y la media del tramo.
>
> **Lo que la bloquea**: el punto 4 del pedido a OGR-Core (`spec/pedidos/pedido-ogr-core-2026-12-17.md`,
> 018-09), **las condiciones de flujo que cambian con el tiempo dentro de una fase**. Sin enviar. La spec se abre
> cuando el núcleo lo dé en una etiqueta y FEM2D la fije, en un commit propio (AGENTS.md, «Un núcleo y varios
> programas»). Mientras, nada de lo que depende de eso se adelanta: una opción que no mueve el número no se añade
> (regla 7).
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: D8 lleva ya la comparación de EJ-UNS-01 que
> pedía (el SRF de la referencia según las horas de lluvia), la ruta de los datos es la nueva y las versiones se
> numeran al abrir la spec (D10). Lo nuevo es propuesta, como el resto del borrador.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **El transitorio** (018, D2): las condiciones del flujo **cambian solo de una fase a otra** (`model.FlowCondition`,
  un valor por fase). `model/flow._transient_flows` llama al núcleo una vez por fase, con **una**
  `TransientStage(time=duración, bcs=…)` y el `initial_head` del final de la anterior. Dentro de una fase, las
  condiciones son constantes.
- **Las funciones del tiempo existen** (`model.TimeFunction`, tabla o armónica, spec 028). Multiplican las cargas
  del dinámico y las condiciones térmicas (`engine/reference/thermal._at`, 029, D8), **no las del flujo**.
- **El desembalse instantáneo ya se hace**: el caso **047** (SLP-67, la presa de Huang y Jia) lo monta con fases con
  tiempo, el embalse como carga por fase (010, D4) y el SSR en cada instante (018, D11). Es una comparación: del
  −6 al −14 % en los instantes del transitorio. **SLP-120 es la misma presa** con otras cotas.
- **El exceso por carga en elementos finitos es el no drenado de la 019** (D6): un instante no drenado o una fase de
  consolidación. Lo que nombra 010-08 del núcleo (`drawdown_levels`, `drawdown_envelopes`,
  `excess_pore_pressure`) es de equilibrio límite (revisión de la 019) y no se usa aquí.
  - En una fase de consolidación las cargas son lineales en el tiempo (019, D5), así que el embalse que se retira
    a lo largo de una fase ya se puede dar. Los contornos drenantes son los de altura de la fase (019, D8).
  - El transitorio de la 018 y la consolidación no van en el mismo modelo (019, D5; 019-06, cerrada).
  - El SSR no va sobre una fase acoplada; sí sobre una estática posterior, con el exceso congelado (019, D14).
- **La resistencia no saturada con φb** (018-05) está cerrada sin hacer: el caso 3 de SLP-120 (φb = 37°) no se
  puede montar.
- **La cara del paramento tras el desembalse**: en el 047, «presión nula en ese terreno y cara de rezume en el
  paramento» desde la fase siguiente. Con una altura que baja **dentro** de una fase, los nudos que quedan por
  encima del nivel tendrían que pasar a cara de rezume en mitad de la fase. **El punto 4 del pedido no lo dice.**
- **La infiltración** (`SegmentBC`, por fase) es la condición de la lluvia de EJ-UNS-01 (I-89).

### Las fuentes

- **VER-SLP-120** (ficha en `Referencias/Ejemplos/Casos_por_problema/VER-SLP`): los FS por instante de Huang y Jia
  (2008), de equilibrio límite y numéricos, **a través del manual** del programa de referencia. Huang y Jia no está
  en la carpeta ni en las listas A o B del plan de cierre (§4): el caso es una comparación. La ficha no documenta la
  velocidad del desembalse, la retención, la permeabilidad ni el almacenamiento.
- **Terzaghi**, a través de `spec/completed/019-…/comprobaciones/terzaghi.py`: la columna con un cambio en escalón
  de la altura en su cara. Para una altura que baja a velocidad constante, la solución sale por superposición de
  Duhamel de la del escalón: **por deducir en T1**.
- **Potts y Zdravković (1999)**, §10.6.6, la condición de «precipitación» (mirada aquí, págs. 318–319, PDF 168):
  una lluvia de intensidad dada que pasa a presión impuesta si el agua se encharca. Lo cualitativo de cómo se trata
  la lluvia; no da una solución con la que comparar.

### Decisiones

**Alcance y bloqueo**

- **D1. Dos condiciones que cambian dentro de una fase, con un mismo mecanismo**:
  - **la altura del embalse que baja** en el paramento (el desembalse a una velocidad), y
  - **la infiltración que varía** (la lluvia de EJ-UNS-01).
  - El exceso por carga en elementos finitos es la 019 (D6 abajo): no hace falta nada nuevo para él.
- **D2. Lo que la bloquea**: el punto 4 del pedido a OGR-Core. Hasta que llegue no se hace nada de D3–D5.
  - **Propuesta para ese punto** (para la propietaria, antes de enviarlo): añadir que **una altura impuesta que
    baja por debajo de la cota de un nudo convierte ese nudo en cara de rezume** en ese paso. Sin eso, el
    desembalse dentro de una fase deja agua «impuesta» por encima del nivel.

**Cuando llegue el núcleo**

- **D3. Una función del tiempo en las condiciones del flujo**, como en el calor (029, D8): una condición de
  altura total o de infiltración puede llevar una función del modelo (`TimeFunction`) que **multiplica su valor de
  la fase**. El tiempo es el absoluto del transitorio, como en el calor.
  - Un desembalse de 24 a 7 m en T horas es una tabla. La lluvia de EJ-UNS-01, una tabla de 273 puntos.
  - El valor de la fase sin función, como hoy: un modelo sin funciones da los mismos bits.
  - Solo en un flujo transitorio. En un estacionario se niega con su motivo (no hay tiempo).
- **D4. El embalse como carga** sigue siendo el de la superficie de cada fase (010, D4). El análisis tensional se
  hace en los instantes del final de cada fase.
  - El resultado **avisa** si el nivel del embalse de una fase no coincide con la altura impuesta en el paramento en
    ese instante. Los dos datos los da el usuario y deben decir lo mismo.
  - *Alternativa*: que la carga del embalse salga de la condición de altura. Ata dos cosas que hoy son
    independientes.
- **D5. Regla 12**: con el resultado, la función de cada condición y su valor al final de cada fase; y, si el núcleo
  lo da, cuántos nudos pasaron a cara de rezume en la fase.

**El exceso por carga**

- **D6. El desembalse acoplado** (la mitad «exceso de presión por carga» de 010-08) es lo que ya hace la 019: el
  embalse se retira como carga lineal en una fase de consolidación, con el paramento drenante. Después, el SSR va
  sobre una fase estática con el exceso congelado (019, D14).
  - T1 comprueba que eso funciona hoy en la presa del 047.
  - Si funciona, entra como **una identidad y un ejemplo**, sin código nuevo. La identidad: con k = 0 y agua
    incompresible, una columna edométrica descargada sin drenaje tiene Δpₑ = Δσ_v, la deducción de la 019 (D17).
  - *Alternativa*: dejarlo fuera y cerrar esa mitad de 010-08 como «ya está en la 019».

**Los casos**

- **D7. La validación** (regla 1):
  - **f ≡ 1 = hoy**, bit a bit;
  - **una función en escalones** con los saltos en los límites de las fases = el mismo modelo partido en fases;
  - **la columna de Terzaghi con la altura de su cara que baja a velocidad constante**, contra la superposición de
    Duhamel (T1);
  - **el balance**: el agua que entra con una infiltración f(t) es ∫ q f(t) dt por la longitud, y lo cierra el
    balance del núcleo.
- **D8. Las comparaciones** (no validaciones):
  - **SLP-120, caso 2** (φb = 0), con la velocidad del desembalse elegida aquí y dicha (la ficha no la da);
  - el caso 3, fuera (φb, 018-05 cerrada);
  - **EJ-UNS-01** con la lluvia horaria. Su SSR espera además a la spec 038 (016-01, REP-05).
    - *Completado el 2026-12-29 (sin aprobar)*: la comparación ya existe. Es el SRF de la referencia en los 13
      instantes de lluvia, en la sección «Completado con la reproducción terminada», abajo.
  - Si SLP-120 casi repite el 047, se decide al abrirla si va como caso propio o como una variante del 047 (regla 9:
    otro caso, no otra malla del mismo).
- **D9. Las unidades de tiempo** (horas en SLP-120 y EJ-UNS-01) son de la spec 040 (018-15). Mientras, segundos.

**La forma**

- **D10. Versiones**: dos, **v0.0.N** (A, el modelo, la traducción al núcleo, el archivo y la ventana) y
  **v0.0.N+1** (B, los casos y el cierre).
  - Las versiones se numeran al abrir la spec: N es la siguiente a la que tenga `main` ese día (regla del
    2026-12-29).
  - El archivo sube una versión: la función de cada condición del flujo.
- **D11. Si OGR-Core no lo acepta**, hay una vía en FEM2D: partir cada fase en una etapa del núcleo por paso de
  tiempo, con las condiciones del final del paso.
  - Con Euler implícito, que evalúa las condiciones al final del paso, daría el mismo esquema. T1 comprobaría que
    con condiciones constantes son los mismos bits.
  - Pero puede leerse como rodear el núcleo (AGENTS.md: «aquí no se rodea»), y cada etapa reinicia lo que el núcleo
    reinicie.
  - **No se hace sin el OK de la propietaria.** Si no lo da, 010-08 se cierra como limitación dicha, con el
    desembalse instantáneo del 047.
- **D12. Lo que no se toca**: OGR-Core (se le pide), OGR-GUI y OGR Slip2D. φb sigue cerrada.

## Completado con la reproducción terminada (2026-12-29, sin aprobar)

> El lote del programa de referencia terminó el 2026-12-29. El análisis está en
> `spec/analisis-reproduccion-2026-12-29.md` (N1 de su §1 toca esta spec). Los datos, fuera del repositorio, en
> `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`. Lo que calcula el programa de referencia es **comparación,
> nunca valor esperado** (AGENTS.md).
>
> Los apartados «Lo que hay hoy en el código» son de la v0.0.178. Quien abra la spec los vuelve a mirar. Entre medias
> solo han entrado la v0.0.180 y la v0.0.181, que fija `ogr-core` v0.2.36. El punto 4 del pedido a OGR-Core
> (`TransientStage` con un solo `bcs` por etapa) **sigue haciendo falta en la v0.2.36** (análisis, §4).

### EJ-UNS-01: el SRF de la referencia según las horas de lluvia (D8)

Fuente: `EJ-UNS-01-concentrated-rainfall-slope-stability/comparacion.md`, `_inventario/srf_rs2.csv` y
`_inventario/pruebas_srf.csv`. Lo publicado (Pradhan 2022, por el manual) es F ≈ 1,0 a las 271 h.

| Horas | SRF de la referencia | Horas | SRF de la referencia |
|---:|---|---:|---|
| 0 | 1,70–1,80 | 175 | 1,50–1,70 |
| 34 | ≥ 1,30 | 185 | ≥ 1,30 |
| 42 | 1,50–1,60 | 200 | 1,30–1,40 |
| 96 | ≥ 1,50 | 216 | 1,44 |
| 103 | 1,50–1,60 | 224 | 1,24 |
| 167 | 1,70–1,90 | 260 | 1,40 |
| | | 271 | 1,15 |

- **Los intervalos y las tolerancias**:
  - Nueve modelos (de 0 a 200 h) se cerraron al llegar al tope de 4 h de cálculo y solo dan un intervalo.
  - Un «≥» es el mayor SRF probado, sin cota superior.
  - Doce de los trece se calcularon con la tolerancia del SSR a 0,005 en vez de 0,001, y salen algo altos. El de
    216 h es el único completo con la tolerancia del modelo.
- **La lluvia**: los 13 instantes son los finales de tramo con los que hoy se monta EJ-UNS-01, una fase por tramo con
  la media de la lluvia horaria. Con D3, la lluvia pasa a ser la función de 273 puntos. Las fases se quedan en esos
  13 instantes, porque el SSR va al final de una fase (D4), pero dentro de cada una la lluvia sigue a la función.
- **FEM2D** (montaje v4, con la media por tramo) da 2,41 / 2,63 / 2,44 a las 34 / 103 / 271 h. Su SSR se para en el
  vértice con ψ = 0 de la capa somera, sin mecanismo de talud. Eso es de la 038 (su D25 y su T33), que tiene que bajar
  esta misma tabla.
- **Lo que mide esta spec**: la 048 no puede atribuir a la lluvia horaria ninguna diferencia con la tabla mientras la
  038 no esté cerrada. Lo que sí mide sin ella es cuánto cambia el campo de presiones (la franja somera mojada a las
  271 h) entre la media por tramo y la función del tiempo.
- **El inicio desde el nivel freático** (018-08) es otra aproximación del montaje. Lo resuelve la 041 (D18; D-C del
  análisis, §7, decidido el 2026-12-29).

### SLP-120, caso 2: el SRF de la referencia por instante (D8)

Fuente: `_inventario/srf_rs2.csv` y `VER-SLP-120…/DIFERENCIAS_CON_EL_MANUAL.md`. Es el modelo que se distribuye,
calculado por el programa de referencia. Comparación, como D8 ya decía.

| Instante | Inicial | 60 h | 70 h | 75 h | 80 h | 85 h | 90 h | 100 h | 300 h | 600 h | 1000 h | 1500 h |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SRF | 1,71 | 1,77 | 1,78 | 1,79 | 1,79 | 1,80 | 1,81 | 1,82 | 2,04 | 2,17 | 2,25 | 2,29 |

- A las 300 h y a las 600 h el manual da 2,06 y 2,19. El dictamen de la reproducción es «manda el cálculo».
- Cómo da la referencia la velocidad del desembalse en ese modelo no se ha mirado. T8 lo mira antes de elegir la
  velocidad propia, para que la comparación sea con el mismo desembalse.

## Contexto y objetivo

En una presa, el embalse que baja deprisa deja el agua dentro del cuerpo de la presa y el talud de aguas arriba
pierde estabilidad: es el caso de proyecto del desembalse rápido. Hoy el programa lo hace instantáneo, con fases.
Para darlo a una velocidad, y para dar una lluvia real hora a hora, las condiciones del flujo tienen que cambiar
dentro de una fase. Eso lo resuelve el núcleo.

## Usuarios / actores

El ingeniero de presas y de taludes con lluvia; el agente vía MCP.

## Historias de usuario

- H1: Como ingeniero de presas quiero desembalsar a una velocidad dada y ver el factor de seguridad del paramento en
  cada instante.
- H2: Como ingeniero de taludes quiero dar la lluvia medida hora a hora sin partir el cálculo en una fase por hora.

## Requisitos funcionales (EARS)

- RF-1: CUANDO una condición de altura o de infiltración lleva una función del tiempo, EL SISTEMA la aplica en cada
  paso del transitorio, dentro de la fase (D3).
- RF-2: SI el flujo es estacionario, ENTONCES EL SISTEMA niega la función con su motivo (D3).
- RF-3: CUANDO la altura impuesta en un nudo baja de su cota, EL SISTEMA lo trata como cara de rezume (D2, si el
  núcleo lo da).
- RF-4: SI el nivel del embalse de una fase no coincide con la altura impuesta en el paramento en ese instante,
  ENTONCES EL SISTEMA lo avisa (D4).
- RF-5: EL SISTEMA dice con el resultado la función de cada condición y su valor al final de cada fase (D5).

## Validación numérica

- f ≡ 1 = hoy, bit a bit; la función en escalones = las fases partidas (D7).
- La columna de Terzaghi con la cara que baja a velocidad constante, contra Duhamel (por deducir en T1).
- El balance del agua de una infiltración f(t).
- SLP-120 caso 2 y EJ-UNS-01: **comparaciones** (D8), nunca validaciones (AGENTS.md).

## Requisitos no funcionales

- Un modelo sin funciones en el flujo da los mismos bits que hoy.
- La lluvia de EJ-UNS-01 (273 puntos) en un transitorio de cinco años más 271 h, en un tiempo razonable (se mide).

## Casos límite

- Una función que se hace negativa en una altura total: se niega (una altura total negativa no es un dato físico
  del embalse; T1 decide si se niega o se avisa).
- Una infiltración negativa (evaporación de EJ-UNS-01): se admite, como hoy.
- El nivel que baja por debajo del pie del paramento: todos sus nudos, cara de rezume.
- Una función definida solo en una parte del transitorio: fuera de sus puntos, la regla de `TimeFunction` (028).

## Fuera de alcance

- φb y la resistencia no saturada (018-05, cerrada).
- Las funciones de equilibrio límite del núcleo.
- El transitorio y la consolidación en el mismo modelo (019-06, cerrada).
- El dominio del flujo que cambia con el tiempo (018-10, cerrada).
- Las unidades de tiempo (018-15, spec 040).

## Criterios de finalización

- [ ] El núcleo con las condiciones que cambian dentro de una fase, fijado en un commit propio
- [ ] Todos los RF con su test en verde
- [ ] Las identidades y la columna de Duhamel dentro de tolerancia; SLP-120 caso 2 medido como comparación
- [ ] Todo texto nuevo con traducción española
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; 010-08 (y 018-09, si se resuelve aquí), marcadas
- [ ] Toda acción nueva en un menú
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] **D1–D12**, para su OK. Las de fondo: D2 (ampliar el punto 4 del pedido) y D11 (la vía
  sin el núcleo).
- [NECESITA ACLARACIÓN] **¿Se amplía el punto 4 del pedido a OGR-Core** con la cara de rezume de una altura que
  baja (D2) antes de enviarlo? *Recomiendo*: sí; sin eso el desembalse dentro de una fase no es físico.
- [NECESITA ACLARACIÓN] **¿Se busca Huang y Jia (2008)?** No está en las listas A ni B. *Recomiendo*: no. El caso
  sería una comparación igual (es un resultado numérico).
- [NECESITA ACLARACIÓN] **Si OGR-Core no acepta el punto 4**, ¿la vía de D11 o cerrar 010-08 como limitación?
  *Recomiendo*: preguntar antes al núcleo, como aprobó el plan. Si dice que no, cerrar.
