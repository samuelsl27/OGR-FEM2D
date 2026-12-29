# Spec 043 — Validación y banco, y el reparto de las fichas

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. **Completado con la reproducción terminada (2026-12-29, sin
> aprobar)**, con N7, N8, N10 y N14 de `spec/analisis-reproduccion-2026-12-29.md`: el apartado «Lo que añade la
> reproducción terminada», D3, D7, D28 y las nuevas D30 y D31. Es la sexta de las specs nuevas del plan de cierre
> (`spec/plan-de-cierre.md`, §1). Recoge 21 entradas de `spec/pendientes.md`:
> [001-06](../../pendientes.md#p-001-06), [002-05](../../pendientes.md#p-002-05),
> [007-05](../../pendientes.md#p-007-05), [010-05](../../pendientes.md#p-010-05),
> [013-04](../../pendientes.md#p-013-04), [016-02](../../pendientes.md#p-016-02),
> [017-05](../../pendientes.md#p-017-05), [018-13](../../pendientes.md#p-018-13),
> [020-05](../../pendientes.md#p-020-05), [021-01](../../pendientes.md#p-021-01),
> [021-10](../../pendientes.md#p-021-10), [022-01](../../pendientes.md#p-022-01),
> [023-02](../../pendientes.md#p-023-02), [025-07](../../pendientes.md#p-025-07),
> [025-08](../../pendientes.md#p-025-08), [028-12](../../pendientes.md#p-028-12),
> [032-06](../../pendientes.md#p-032-06), [032-07](../../pendientes.md#p-032-07),
> [032-08](../../pendientes.md#p-032-08), [033-18](../../pendientes.md#p-033-18) y
> [035-07](../../pendientes.md#p-035-07).
>
> Además recoge:
> - **el reparto de las 201 fichas sin caso** (`pendientes.md`, §«Fichas»), con el criterio de la §2.c del plan,
>   aprobado («Sí, así»). La propuesta ficha a ficha está en [`reparto-fichas.md`](reparto-fichas.md);
> - **lo que dice de la validación la reproducción de los ejemplos del programa de referencia**
>   (`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, fuera del repositorio), en su `00_NECESIDADES.md`, §7.
>
> No le toca ningún REP: los de la reproducción van a la 038, la 040, la 041, la 042 y, los REP-32 a REP-39, a la
> 052. **Necesita la máquina libre** (RNF).
>
> *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **la 052 (contraste con la reproducción) se
> abre antes de cerrar la 043**, porque sus conclusiones deciden qué fichas del reparto pasan de «en duda» a «con
> caso» (`spec/analisis-reproduccion-2026-12-29.md`, §6; aquí, D31).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **Los casos**: 94 carpetas en `validacion/casos/` (001 a 094) y la plantilla.
  - `tests/test_validation_cases_v001.py` los recorre todos.
  - Su `PENDING` tiene tres, cada uno con su motivo: 037, 063 y 064 ([032-08](../../pendientes.md#p-032-08)).
- **El banco** (`validacion/banco.py --lista`) nombra 19 casos: 009, 010, 013 a 023, 053 a 056, 059 y 060. Son los de
  [032-07](../../pendientes.md#p-032-07).
  - El registro (`validacion/registro.py`) y las páginas (`validacion/paginas.py`) existen desde la v0.0.147.
  - Sin el banco corrido, las páginas de esos 19 dicen «no medido en esta versión».
  - Un caso en `PENDING` sale igual: no hay veredicto para «hallazgo aceptado».
- **El caso 037 nombra el programa comercial** ([032-06](../../pendientes.md#p-032-06)): `grep` encuentra tres líneas
  en `caso.md` y cuatro en `esperado.json`. La entrada hablaba de «una clave». Su página está retenida
  (`validacion/README.md`).
- **Lo validado por elemento** está en `VALIDATED` (`engine/model.py`). Fuera de eso, la regla
  `plasticity_not_validated` rechaza el modelo.
  - Mohr-Coulomb: T6 en los dos análisis, Q4 en deformación plana y Q8 en las dos. **Falta Q4 en axisimetría.**
  - Drucker-Prager: solo T6 en deformación plana. Hoek-Brown: T6 en las dos. La curva potencial: T6 en deformación
    plana.
  - Cam-Clay, el endurecimiento y Hardening Soil: **ya T6 y Q8 en las dos** (023 D16, 024 D12, 026 D14).
    **Hallazgo**: [021-01](../../pendientes.md#p-021-01) los da como abiertos «por herencia con T6 y Q8». Lo que les
    falta es T3 y Q4 ([023-02](../../pendientes.md#p-023-02), y 024-03, cerrada hacia aquí).
  - La roca diaclasada: T6 y Q8 en deformación plana, y su matriz pasa las reglas de su propia ley (`_law_problems`).
    Por eso una matriz de Hoek-Brown en Q8 se rechaza hoy ([025-07](../../pendientes.md#p-025-07)).
- **Los escalones**: `Stage.steps = 20` por defecto (`engine/model.py`). El 002 con ψ = 0 va con 20 iguales (007,
  D3).
- **El dominio de un caso con sismo** ([020-05](../../pendientes.md#p-020-05)): `validacion/README.md`, «Reglas», no
  dice nada.
- **El 047** ([018-13](../../pendientes.md#p-018-13)) no está en `PENDING`, aunque la entrada lo diga en su título.
  - `tests/test_case_047_v0072.py` comprueba sus modelos con su malla (T6 de 4 m).
  - Sus SSR se midieron fuera (`spec/completed/018-…/comprobaciones/ssr_047.txt`).
- **El 041** ([017-05](../../pendientes.md#p-017-05)) se mide en `tests/test_cases_038_041_v0066.py`: F = 1.145
  frente a 1.138 de Duncan y Wright. OGR Slip2D no se midió.
- **El 086** ([033-18](../../pendientes.md#p-033-18)) es una identidad de las ecuaciones de Côté y Konrad (2005) a
  1e-10. Nada lo compara con los ensayos de Kersten (1949).
- **[035-07](../../pendientes.md#p-035-07) está hecha en parte** (hallazgo):
  - el kelvin está en un único sitio, `engine/reference/climate.py` (`KELVIN = 273.15`, 035 D16);
  - el termosifón que se apaga tiene sus tests en `tests/test_boundaries_v0166.py`
    (`test_it_stops_when_the_air_is_warm` y `…_not_warmer_by_its_difference`);
  - falta el transitorio largo: cancelarlo y medir su `modelo.h5`;
  - la nieve depende de 035-08, que se cerró sin fuente.
- **DYN-03 y DYN-09 ya son identidades en la suite** (spec 028, D26), sin carpeta de caso.

### Lo que dice la reproducción (su §7)

- **Casos ya en la suite que la reproducción comprobó por la interfaz**:
  - STR-01, 02, 04, 05, 07, 08, 09, 13, 16, 21, 25, 28 y 31;
  - CON-01 y 05; DYN-01 y 10; GW-03, 04, 15 y 17; JNT-23;
  - SLP-01, 12 y 36; THM-01, 05, 07 y 15.

  Aportan la comprobación por la interfaz y los hallazgos que ya son REP. Dos matices:
  - **cuatro de esos casos son comparaciones**, no validaciones: SLP-01 (020), SLP-12 (023), SLP-36 (041) y STR-21
    (029);
  - **GW-04 no tiene caso propio**: el 040 (Charnyi) lo sustituye (017, D15).
- **Candidato nuevo**: EJ-SEE-01 (abajo, «EJ-SEE-01: la fuente de su teoría»).
- **No validables todavía**, por los fallos del motor de la 038: SLP-24, SLP-46, SLP-31, SLP-68 con sismo, EJ-UNS-01
  y XFM-15 deslizando.
  - **Hallazgo**: cuatro de ellos ya tienen caso. SLP-68 está en el 053, SLP-46 en el 054 (con el rodeo de
    c = 0.1 kPa) y SLP-31 en el 055, los tres en el banco; SLP-24 está en el 037, en `PENDING`.
  - Lo que falla son **los modelos del programa de referencia traducidos**, que no son los casos: otra geometría,
    c′ de 1 a 2 kPa, la curva potencial con r = 0, kh = 0.3.
  - La 038 (D8) devuelve el 054 a c = 0.

### Lo que añade la reproducción terminada (2026-12-29)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* El lote del programa de referencia terminó el
2026-12-29 (`00_INFORME.md` de la carpeta de datos, §1; `spec/analisis-reproduccion-2026-12-29.md`, §1). A la 043
le tocan cuatro datos nuevos:

- **N7, THM-01: el centro exacto es 200 °C**, por simetría: al sumar los cuatro giros del problema,
  (500 + 3·100)/4 = 200 (`00_INFORME.md`, §2 y §6; `VER-THM-01…/comparacion.md`). El 200,11 del manual no es el valor
  exacto: la serie, sumada con suficientes términos, da 200,0000.
  - **El caso 075 ya lo dice** (hallazgo de esta revisión): su `caso.md` da «el centro, 200 °C exactos» y llama al
    200.11 de la ficha «un hallazgo del manual». Monta las esquinas superiores a 500 °C, con dos condiciones en sus
    vértices que mandan sobre las de los lados, y mide el centro a 200 con 3·10⁻¹⁴ (A, 8 T3) y 3·10⁻¹² (B, 800 T6)
    (spec 029, T10, v0.0.133; `tests/test_cases_075_077_v0133.py`).
  - **El 200,109 es del modelo montado a mano por la interfaz** en la reproducción
    (`fem2d/VER-THM-01_placa_esquinas.ogrfem2d`, T6 con 1265 nudos; con 461 nudos dio 200,009). Como la interfaz
    rechazaba las dos condiciones en la esquina (I-75), se cortaron los laterales en y = 0,99 y el tramo de 0,99 a 1
    quedó sin condición. Que la diferencia venga de ahí es **probable, sin comprobar**.
  - Para la 043: **el 075 no cambia** (regla 9) y THM-01 entra en D7 como comprobado por la interfaz. Repetir el
    modelo de la interfaz con las esquinas a 500 °C es [REP-35](../../pendientes.md#p-rep-35), de la 052.
- **N8, 11 SRF de la referencia en duda y 2 sin valor calculado** (`_inventario/diferencias_manual.csv`, dictamen
  «En duda» y «El cálculo no vale»; análisis, §3):
  - en duda: SLP-18 (1), SLP-28 (H = 61 y 62 m), SLP-29 (arcilla), SLP-51, SLP-64 (casos 7 a 11) y JNT-14;
  - sin valor calculado: JNT-03 y JNT-05 («no converge en ninguna prueba, ni con SRF 0,01», con tolerancia de 1e-8);
  - el valor publicado manda; mientras no se sepa la causa, **no se usa ninguno de los dos**. Averiguarla es
    [REP-32](../../pendientes.md#p-rep-32), de la 052. En `reparto-fichas.md` van marcadas, y D3 dice qué hacer con
    ellas.
- **N10, 170 fases copiadas** (`00_INFORME.md`, §5): en 34 de los 75 modelos con avisos de convergencia, el programa
  de referencia dejó de calcular y copió la última fase a las siguientes. Esas 170 fases tienen archivos y capturas,
  pero **no son resultados**. Es una regla de uso para la 043 (D30); sus causas, [REP-33](../../pendientes.md#p-rep-33),
  van a la 052.
- **N14, el lote ya no corre**: el programa de referencia no tiene nada en marcha (`00_INFORME.md`, §7). El requisito
  de la máquina libre ya no depende de él (RNF).

### EJ-SEE-01: la fuente de su teoría

- **Su `datos.md` no da ninguna fuente.** El caso I no se compara con una solución. El manual rotula el ángulo entre
  una línea de corriente y una equipotencial en un punto de su figura: es el resultado del programa de referencia, y
  serviría como comparación.
- **El «máximo teórico»** 90° + atan((1 − r)/(2√r)), con r = K2/K1, está en su `comparacion.md` como «cálculo
  propio» de la reproducción, sin fuente.
  - En la bibliografía no hay ninguna que lo traiga: no están ni Bear (1972) ni Streeter (1948).
  - Es una identidad de la ley de Darcy con K anisótropa (q = −K∇h). Comprueba la salida de la velocidad, no el
    campo.
  - La anisotropía con el tensor girado **ya tiene su identidad en la suite**: el campo lineal exacto de
    `tests/test_flow_solve_v0063.py`.
- **El caso II** (la presa con dren chimenea, de Cedergren) tiene cotas ilegibles y no se tradujo.
- Con el criterio de la §2.c, la función está, pero no hay referencia externa (D6).

### Las fuentes

- **Ya en `Bibliografia`**:
  - Timoshenko y Goodier, §121, ecs. (197)–(198), págs. 358–359: la esfera hueca de Lamé, la fuente del caso 003. Con
    el radio exterior al infinito da el medio infinito de [002-05](../../pendientes.md#p-002-05). La copia es
    escaneada (`04_…`).
  - Schwartz y Einstein (1980), apéndice A: la ec. (A.24b) de [013-04](../../pendientes.md#p-013-04) **por leer en
    T1**. El índice la localiza («A.24, el…»), y se lee renderizando la página (página = PDF − 16).
  - Kersten (1949), `13_Termico_y_cambio_de_fase`: **sin leer a fondo**. Los suelos de VER-THM-11 están en las
    págs. del PDF 5–20, 48, 72–74, 81, 97–98, 113 y 120, y en sus tablas I, II, V y VII–IX
    ([033-18](../../pendientes.md#p-033-18)).
  - Potts y Zdravković (1999), *Theory*: leídos §5.7.4 y el ap. IX.1.6. **Qué problema de contorno con Cam-Clay
    trae, y si da un número externo o el de su propio programa, por leer en T1**
    ([023-02](../../pendientes.md#p-023-02)).
- **No están**:
  - Chopra (1995), para DYN-04 y DYN-05 ([028-12](../../pendientes.md#p-028-12)). El índice de la bibliografía la
    lista como «sin conseguir ni buscar», y no está en las listas A y B del plan de cierre;
  - Kontoe, Pelecanos y Potts (2013), para [020-05](../../pendientes.md#p-020-05): leída solo por su resumen, y la
    entrada la da como opcional;
  - un criterio de independencia de escalones ([001-06](../../pendientes.md#p-001-06)). No está en de Souza Neto
    et al. (2008) ni en Crisfield (1991) (007, D4). Ninguna fuente nueva en la bibliografía lo trae;
  - las fuentes de las fichas, una por una, en `reparto-fichas.md`.
- **Hallazgo del reparto**: 017-04 cerró «sin fuente» GW-01 y SLP-37, -40 y -114. Pero Harr (1990) y Duncan y Wright
  (2005), las fuentes que piden, están en la lista B por 017-02, 017-03 y 020-09.
- **Hallazgo del plan**: su §2.c dice que el reparto «se prepara para la spec 042». En cambio, su §1 y `pendientes.md`
  lo ponen en la 043. Aquí va en la 043.

### Decisiones

**Alcance**

- **D1. Las 21 entradas, el reparto y lo de la reproducción, en cinco partes.**
  - **A, sin máquina**: 032-06, 032-08, 020-05, 010-05 y 013-04; el reparto (D2–D5); la reproducción (D6–D8).
  - **B, casos nuevos y comparaciones**: 002-05, 025-08, 033-18 y 028-12.
  - **C, cuadriláteros**: 021-01, 025-07, 021-10 y 023-02.
  - **D, con la máquina libre**: 032-07, 001-06 con 007-05, 022-01, 018-13, 017-05 y 035-07.
  - **E, después de la 038**: 016-02 y los «no validables todavía».
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: D30 (las fases copiadas) vale para todas
    las partes; las fichas en duda de D3 se cierran en la E, después de la conclusión de la 052 (D31).
  - **Dos que podrían ser de otra spec**:
    - 035-07 es térmico (041) u operativo (039). Se queda aquí porque lo que falta es una medida con la máquina
      libre;
    - el `BrokenProcessPool` de 017-05 es robustez: si es memoria, es la 011-13 de la 038 (su D14).

**El reparto de las fichas**

- **D2. El criterio de la §2.c, ficha a ficha.** La propuesta está en `reparto-fichas.md`, con un código por ficha.
  - **T1 lee cada ficha marcada R, C o F** antes de decidir; las demás llevan ya el motivo de una entrada cerrada o
    con plan.
  - Las fichas están fuera del repositorio. Al cerrar la spec, el resultado va a `pendientes.md`, §«Fichas», como
    una columna «Reparto» en cada tabla de familia. Al «Seguimiento» de cada ficha va como propuesta para que la
    propietaria lo copie, como en 011-14 (spec 039).
  - *Alternativa*: dejar el reparto solo en `reparto-fichas.md`, sin tocar `pendientes.md`.
- **D3. Un SSR frente a un factor de equilibrio límite publicado** (las 51 fichas R, casi todas de taludes).
  - **Hay precedente**: un Spencer o un Bishop publicado en un libro o un artículo que se tiene cuenta como
    «publicada» (022 y 054, Duncan y Wright; 055, Baker; 053, Loukidis, con las cotas del análisis límite).
  - En cambio, son «comparación» el árbitro de ACADS (020, Giam y Donald) y los valores del programa de referencia o
    de su programa de equilibrio límite.
  - **Recomiendo**: una R pasa a C solo si su fuente publicada (el artículo o el libro, no el manual) está en la
    bibliografía o llega por la lista B. Si no, «sin caso: sin fuente».
  - *Alternativa*: todo SSR frente a equilibrio límite es una comparación. Las 51 pasarían a S-prog.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **las fichas con un SRF de la referencia en
    duda o sin valor calculado esperan a la 052** ([REP-32](../../pendientes.md#p-rep-32)). Son SLP-18, SLP-28,
    SLP-29, SLP-51, SLP-64, JNT-03, JNT-05 y JNT-14, marcadas en `reparto-fichas.md` con «SRF de la referencia en
    duda (REP-32)» o «sin valor calculado (REP-32)».
    - Ninguna pasa a C, ni se usa su SRF de la referencia como comparación, hasta que la 052 dé su conclusión.
    - Las R y la F-B (SLP-18, 28, 29 y 51) siguen con D3 cuando la 052 termine; las parejas SLP-84 y SLP-89 esperan
      con la suya (D4).
    - En las que ya van «sin caso» (SLP-64, S-ref; JNT-03, 05 y 14, S-func), la espera solo afecta a si el número
      de la referencia se puede citar como comparación.
- **D4. Las parejas de fichas** (el índice: «basta un modelo comparado con las dos»): un solo caso por pareja. Si una
  de las dos ya tiene caso, la otra es D.
- **D5. Las fuentes que faltan y no están en las listas A y B**: Chopra (1995), Davis et al. (1980), Merifield et al.
  (1999), Meyerhof (1957) y las de las fichas F.
  - **Recomiendo no buscarlas**, como decidió la §4 del plan para el resto, y dejar sus fichas «sin caso: sin
    fuente».
  - *Alternativa*: añadir Chopra (1995) a la lista B. Desbloquearía DYN-04 y DYN-05, los dos con solución analítica.

**La reproducción**

- **D6. EJ-SEE-01, sin caso.**
  - Su teoría es una identidad de la ley de Darcy que no valida el campo, y la anisotropía ya tiene la suya en la
    suite.
  - El valor del manual es el resultado del programa de referencia.
  - *Alternativa*: un caso de tipo «identidad», con la deducción del ángulo máximo escrita en `comprobaciones/` y la
    dirección tomada de la velocidad de cada elemento, no de diferencias finitas de h.
- **D7. Los casos de la suite que la reproducción comprobó por la interfaz no cambian** (regla 9).
  - Sus hallazgos de interfaz ya son REP de la 038 y la 040.
  - A cada ficha va una línea de «Seguimiento» propuesta («comprobado por la interfaz el 2026-12-17; hallazgos
    I-NN»), junto con 011-14 (spec 039).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: **THM-01 (el 075) tampoco cambia** (N7).
    Su caso ya da 200 °C exactos y monta las esquinas a 500 °C; el 200,109 es del modelo de la interfaz con el tramo
    de 0,99 a 1 sin condición. Su línea de «Seguimiento» propuesta añade I-75 y que la diferencia está sin
    comprobar ([REP-35](../../pendientes.md#p-rep-35), 052).
- **D8. Los «no validables todavía» esperan a la 038** y van en la parte E.
  - Se repiten los modelos de las carpetas `fem2d/` de la reproducción, **como comparaciones**. Lo que calcule el
    programa de referencia nunca es un valor esperado (AGENTS.md).
  - Los casos 037, 053, 054 y 055 siguen como están. El 054 cambia solo por la 038, D8.
  - EJ-UNS-01 espera además a la 048 (la lluvia como función del tiempo, 018-09).
  - XFM-15 solo tiene otro programa como referencia: a lo sumo, una comparación.
  - Lo medido va al changelog y, como propuesta, al «Seguimiento» de cada ficha. Un caso nuevo solo con una
    referencia publicada (EJ-UNS-01 trae una numérica publicada, que se lee en T1).

**Parte A, sin máquina**

- **D9. El 037 deja de nombrar el programa comercial** (032-06): «el programa de referencia» en `caso.md` y en la
  clave de `esperado.json`, sin cambiar ninguna cifra.
  - El test que lee la clave se ajusta a la vez.
  - Con eso, la página deja de estar retenida.
  - Un test nuevo comprueba que ningún archivo de `validacion/casos/` nombra un producto comercial (la lista, la de
    `paginas.py`).
- **D10. Un veredicto «hallazgo aceptado» en el registro** (032-08).
  - Un caso en `PENDING` con su motivo sale en su página como «hallazgo aceptado: motivo», y no como «no medido».
  - El 037 sigue así hasta la parte E.
  - *Alternativa*: un campo de estado en el `esperado.json` de cada uno. Recomiendo no tocar los casos.
- **D11. La regla del dominio con sismo** (020-05), en `validacion/README.md`, «Reglas»: «un caso con sismo
  pseudoestático mide la extensión de su dominio, porque la fuerza de masa actúa también en el terreno lejano, o
  toma la de su fuente, como el 053».
  - No hace falta Kontoe et al. (2013).
- **D12. SLP-104** (010-05):
  - el texto para corregir su ficha (φ′ = 25° y no 35°; psf; el 2.71 es Bishop en un círculo dado; USACE 2003,
    fig. 4-2), como propuesta para la propietaria;
  - la ficha, «sin caso»;
  - T1 comprueba qué casos cerrados ya cubren PESO-SAT y AGUA-EXT (el 022 cubre el agua embalsada). Solo si
    ninguno cubre PESO-SAT, se busca otro en el reparto.
- **D13. El momento del 025** (013-04): un script en `comprobaciones/` calcula M con la curvatura (u″ + u)/R² de la
  ec. (A.24b), a partir de los desplazamientos del anillo del caso.
  - Si da el −12.6 % de la fuente, la hipótesis queda comprobada y se dice en el changelog.
  - La decisión de la 013 (M es informativo) no cambia, ni el caso.

**Parte B, casos nuevos y comparaciones**

- **D14. Un caso nuevo para la cavidad esférica a lo largo del radio** (002-05), en axisimetría, contra Lamé en medio
  infinito.
  - El contorno, mucho más lejos que los 21 m del 003. La solución de la esfera hueca da en forma cerrada cuánto se
    aparta el contorno finito del infinito. Con ella se elige el radio exterior **antes de medir**, para que ese
    desvío sea una fracción pequeña de la tolerancia (protocolo escrito, como 007 D1).
  - Se compara σR, σt y uR de R = a a 5 m. La malla, fijada por su estudio (regla 9).
  - El 003 no cambia.
- **D15. La junta difuminada frente a la discreta** (025-08), una comparación interna, no una validación (tipo
  `comparacion`).
  - En la columna del 031 y del 067: la misma geometría, una vez con la junta de la 015 y otra con la roca
    diaclasada de la 025, con el mismo plano.
  - Se comparan el pico y la curva, con un criterio escrito antes de medir.
  - En la suite si es barato; si no, en el banco.
- **D16. El 086 frente a los ensayos de Kersten** (033-18), una comparación nueva (caso 0NN de tipo `comparacion`),
  sin tocar el 086.
  - Los datos de un ensayo son externos, pero la fórmula de Côté y Konrad es un ajuste a ensayos. Por eso la
    tolerancia es la dispersión que diga la fuente, escrita antes de medir.
  - Si Kersten no da los datos de forma legible, se cierra con lo leído.
- **D17. DYN-05, -06 y -07** (028-12):
  - **DYN-05** (y DYN-04, que pide la misma fuente): con D5, sin caso. Si la propietaria elige la alternativa de D5,
    su caso, con la solución modal de Chopra (1995);
  - **DYN-06**: sin caso (solo otro programa);
  - **DYN-07**: sin caso. Su periodo no sale de sus datos (hallazgo de la 028), y una «comparación aproximada de 1
    GDL» sin datos coherentes no compara nada;
  - **DYN-03**, candidata del reparto (C): su carpeta de caso, con la identidad que ya está en la suite. Antes, T1
    confirma la fuente de su fórmula, porque la ficha cita el manual de otro programa.

**Parte C, cuadriláteros**

- **D18. Abrir un par (ley, elemento, análisis) solo con un caso que lo valide** (021-01, regla 8). Son casos nuevos,
  en malla mapeada, porque cambiar la malla es cambiar el caso:
  - **Mohr-Coulomb con Q4 en axisimetría**: la zapata circular de Cox (como el 060, con Q4);
  - **Drucker-Prager con Q4 y Q8**: la zapata c–φ con su ajuste de deformación plana (como el 009 y el 059);
  - **Hoek-Brown con Q4 y Q8**: el hueco frágil del 012, como el 058 con Salençon;
  - **la curva potencial con Q8**: solo si cabe en el banco. El 055 tarda una hora en T6. Si no cabe, se queda en
    T6, dicho;
  - **después, 025-07**: la roca diaclasada con matriz de Hoek-Brown en Q8, con la identidad del punto y la probeta
    de la 025 (D16).
- **D19. Las fichas que nombran Q4 o Q8** (021-10): ninguna lo necesita por la física (021). Se marcan así en el
  reparto, salvo las que cubran los casos de D18.
- **D20. T3 y Q4 para Cam-Clay** (023-02, y la parte de 024-03 cerrada hacia aquí):
  - **Q4**, con la identidad del banco (el punto frente a la probeta, como 023 D16);
  - **T3, no**: con el flujo isócoro del estado crítico, el T3 puede bloquearse, y sin un caso de contorno no hay
    prueba de que no lo haga (023);
  - **el caso de contorno de Potts y Zdravković (1999), solo si da un número externo**. Si su número es el de su
    programa, es una comparación y no abre nada (regla 1). Se lee en T1.
  - *Alternativa*: abrir también T3, con un caso de contorno que demuestre que no se bloquea.

**Parte D, con la máquina libre**

- **D21. El banco** (032-07): `validacion/banco.py --jobs 8` con el registro, las páginas regeneradas y lo medido en
  el changelog.
  - Una vez, antes de la versión de la parte D, y sin otra suite en marcha.
  - 033-02, cerrada como duplicado, queda resuelta con esto.
- **D22. Los escalones del 002 con ψ = 0** (001-06, 007-05): el 002 con su malla y 40, 80, 160 y 320 escalones
  iguales.
  - Si u_R del peor nudo converge, el límite se dice como hallazgo. El 002 sigue con sus 20 (regla 9).
  - 001-06 se cierra como limitación dicha («cada caso fija sus escalones»): no hay fuente que dé un criterio.
  - *Alternativa*: subir los escalones del 002. Cambiaría el caso.
- **D23. Las zapatas 063 y 064** (022-01): las corridas largas que la 022 no esperó (063 con r = 3 y 4 y cuatro
  escalones; 064 con r = 4) y la hipótesis de K0 de la entrada.
  - Si una malla de su familia cumple el criterio, la propietaria decide fijarla.
  - Si no, quedan como hallazgo aceptado con el veredicto de D10.
- **D24. El estudio de malla del 047** (018-13), T6 de 4, 2 y 1 m, con su protocolo escrito antes de medir.
  - Su SSR pasa al banco, como comparación.
  - La diferencia del 6 al 14 % con la fuente queda como hallazgo: Huang y Jia no publican ks, θ(ψ) ni Ss.
- **D25. El 041** (017-05):
  - el F de OGR Slip2D en el mismo modelo, medido con su servidor MCP, sin tocar Slip2D;
  - reproducir el `BrokenProcessPool` con la malla de 8 ft. Si es memoria, va a la 038 (011-13, su D14); aquí no se
    arregla.
- **D26. El transitorio largo** (035-07): un modelo como THM-14, con 4 años.
  - Se mide que se cancela y el tamaño de su `modelo.h5`.
  - El kelvin y el termosifón, ya hechos, se marcan con su test.
  - La nieve se cierra con 035-08.

**Parte E, después de la 038**

- **D27. El SSR del 037** (016-02), con la 038 cerrada.
  - Se mide como comparación con los círculos A y B de OGR Slip2D (Spencer, 1.231 y 1.222).
  - Si domina la cara a 39° del relleno, más que φ′ = 35° (F ≈ 0.86), se cierra como hallazgo.
  - Medido, el 037 sale de `PENDING`.
  - Con él, D8.

**La forma**

- **D28. Versiones**: una por parte, de la A a la E (versión al abrirla). La E solo con la 038 cerrada.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: regla nueva para todos los borradores,
    **las versiones se numeran al abrir la spec, a partir de la que tenga `main` ese día** (análisis, §4). Las partes
    van como v0.0.N (A), v0.0.N+1 (B), v0.0.N+2 (C), v0.0.N+3 (D) y v0.0.N+4 (E); el 2026-12-29, `main` está en la
    v0.0.182.
- **D29. Lo que no se toca**:
  - OGR-Core, OGR-GUI y OGR Slip2D. A Slip2D solo se le pide un número por su servidor MCP (D25, D27);
  - las fichas, que están fuera del repositorio: aquí solo van propuestas;
  - un caso no se toca para que pase un cambio, y una malla nueva es un caso nuevo.

**Lo que añade la reproducción terminada**

*Completado con la reproducción terminada (2026-12-29, sin aprobar).*

- **D30. Las fases que el programa de referencia copió no son resultados** (N10) y no se usan como contraste, ni en
  esta spec ni en las comparaciones de D8.
  - Son 170 fases de 34 modelos: el programa dejó de calcular en una fase que no convergió y copió sus valores a las
    siguientes (`00_INFORME.md`, §5). Sus archivos y capturas existen, pero no dicen nada.
  - La lista, en `_inventario/` de la carpeta de datos: `avisos_convergencia.csv` (columna `fases_sin_calcular`, las
    fases copiadas de cada modelo) y `fases_sin_converger.csv` (la fase donde se paró cada uno). Los 9 modelos de
    EJ-UNS-01 cortados por el tope de 4 h, en `anulados_sin_converger.csv`, tampoco tienen resultados: solo un
    intervalo del SRF.
  - Una fase con avisos que no se copió tampoco se usa sin mirar antes su causa, que es de la 052
    ([REP-33](../../pendientes.md#p-rep-33)).
- **D31. La 052 se abre antes de cerrar la 043** (análisis, §6).
  - Las fichas en duda de D3 no se cierran en esta spec sin la conclusión de la 052. Las que la 052 deje listas
    pasan de «en duda» a C, y se tratan aquí si la 043 sigue abierta.
  - Si la 052 encuentra un fallo del motor, va a la 038 como entrada nueva, y la ficha queda con E-038.
  - Si la propietaria decide meter los REP de la 052 en esta spec (D-B del análisis, §7), entran como una parte F, y
    este apartado y el plan se rehacen.

## Contexto y objetivo

La validación es lo más valioso del repositorio, y está a medias por tres lados:
- diecinueve casos del banco no se han medido en la versión actual;
- tres casos están en `PENDING` sin decir que son hallazgos aceptados;
- y de las 274 fichas, 201 no tienen caso ni un motivo escrito para no tenerlo.

Además, varios casos se quedaron en «para cuando haya tiempo de máquina» (las zapatas de Duncan-Chang, los escalones
del 002, el 047, el 041), y la plasticidad con cuadriláteros está abierta solo en parte. Esta spec lo cierra:
- mide lo que falta;
- abre lo que un caso valide;
- y deja cada ficha con su destino.

## Usuarios / actores

La propietaria, que aprueba el reparto y copia el «Seguimiento» a las fichas. El ingeniero, que lee en la página de
un caso si cumple, si es una comparación o si es un hallazgo aceptado. Quien mantiene el motor, que necesita saber
qué leyes y elementos están validados.

## Historias de usuario

- H1: Como propietaria quiero saber de cada ficha si será un caso o por qué no, para cerrar el índice.
- H2: Como ingeniero quiero que la página de cada caso diga lo medido en la versión que uso, y si es un hallazgo
  aceptado o una comparación.
- H3: Como ingeniero quiero usar Drucker-Prager, Hoek-Brown y Mohr-Coulomb con cuadriláteros donde un caso lo valide.
- H4: Como quien mantiene el motor quiero saber si los escalones del 002 convergen, y por qué no cumplen las zapatas
  063 y 064.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA guarda en `spec/pendientes.md`, §«Fichas», el reparto aprobado de cada una de las 201 fichas: un
  caso, una spec o una fuente que espera, o «sin caso: motivo» (D2).
- RF-2: MIENTRAS un caso esté en `PENDING` como hallazgo aceptado, EL SISTEMA lo dice en su página con su motivo, y no
  como «no medido» (D10).
- RF-3: CUANDO el banco se corre con el registro, EL SISTEMA da la página de cada uno de los 19 casos con su veredicto
  (D21).
- RF-4: SI un archivo de `validacion/casos/` nombra un producto comercial, ENTONCES un test falla (D9).
- RF-5: EL SISTEMA admite un par (ley, elemento, análisis) de plasticidad solo si un caso lo valida, y lo dice en la
  regla `plasticity_not_validated` (D18, D20).
- RF-6: EL SISTEMA tiene un caso de la cavidad esférica en medio infinito, a lo largo del radio, dentro de su
  tolerancia (D14).
- RF-7: Cada comparación nueva (D15, D16, D24, D25, D27) se declara `comparacion` en su `esperado.json`, y su página
  lo dice.

## Validación numérica

- **La cavidad esférica** (D14): Lamé en medio infinito, Timoshenko y Goodier §121, ecs. (197)–(198), con el radio
  exterior al infinito. Analítica.
- **Los cuadriláteros** (D18): la misma referencia de cada caso de T6 del que salen. Prandtl (009, 059), Cox et al.
  (010, 060), Hoek y Brown (1980) y Park y Kim (2006) (012), y Salençon (058). Analíticas.
- **025-07**: la identidad del punto y la probeta (025, D16), con la matriz validada antes por D18.
- **Cam-Clay con Q4** (D20): la identidad del banco (023, D16). Un caso de contorno, solo con un número externo.
- **DYN-03** (D17): la frecuencia del primer modo y la respuesta de 1 GDL, si T1 confirma su fuente.
- **Lo que no es validación**, y se dice:
  - la difuminada frente a la discreta (D15), los ensayos de Kersten (D16), el 047 (D24), el 041 frente a OGR
    Slip2D (D25) y el 037 (D27) son comparaciones;
  - lo que se repita de la reproducción (D8) es una comparación, nunca un valor esperado;
  - los escalones del 002 (D22) y las zapatas 063 y 064 (D23) son estudios de casos que ya existen, contra su
    referencia de siempre.

## Requisitos no funcionales

- **La máquina libre**, para toda la parte D y la E: nada en paralelo con otra suite, con el banco o con el lote de la
  reproducción (que el 2026-12-17 sigue en marcha).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: el lote terminó el 2026-12-29 y ya no
    corre (N14). La máquina libre ya no depende de él: basta con que no haya otra suite ni el banco en marcha.
  - El banco son horas.
  - Cada zapata de la 022 tarda más de 30 min.
  - El 002 con 320 escalones, el estudio del 047, el 041 con 8 ft y el transitorio de 4 años, también largos.
  - Lo que tarda cada cosa va al changelog.
- Un caso nuevo tiene su malla fijada por un estudio con el protocolo escrito antes de medir (regla 9).
- Todo texto visible nuevo (el veredicto «hallazgo aceptado»), con su traducción (regla 2).

## Casos límite

- Una ficha que es pareja de otra con caso: D, sin caso propio (D4).
- Un caso en `PENDING` que pasa a medirse (el 037 en la parte E): sale de `PENDING` y de su veredicto de hallazgo.
- Una corrida del banco que no termina: se anota como no medida, con el motivo, y no se repite con otra malla.
- Una fuente de la lista B que llega durante la spec: su ficha pasa de F-B a C y se trata aquí si la spec sigue
  abierta; si no, va a una nueva.
- Una referencia que resulta ser el resultado de otro programa (Potts y Zdravković, D20; las R de D3): comparación, y
  no abre nada.

## Fuera de alcance

- Los fallos del motor que impiden validar (016-01, REP-05, REP-06): spec 038.
- La lluvia como función del tiempo (018-09): spec 048, que espera a OGR-Core.
- La consolidación desacoplada, que haría de CON-07 un caso: spec 041.
- El estado de las fichas en `00_INDICE.md` y su «Seguimiento» (011-14, 022-02): spec 039. Aquí se preparan las
  líneas, y la 039 las junta.
- Buscar fuentes fuera de las listas A y B (D5).
- Cambiar la malla o los escalones de un caso que existe (regla 9).
- *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: investigar las diferencias con la
  reproducción, REP-32 a REP-39 (los SRF en duda, los avisos de convergencia, STR-31, THM-01 con las esquinas a
  500 °C, XFM-15, el manual frente al modelo, el traductor y EJ-UNS-01): spec 052 (D31).

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El banco corrido con el registro y sus páginas regeneradas
- [ ] Los casos nuevos (D14, D15, D16, D18, y DYN-03 si sale) dentro de su tolerancia, o su hallazgo reportado
- [ ] El reparto de las 201 fichas, aprobado y en `pendientes.md`
- [ ] Todo texto nuevo con traducción española
- [ ] La 052 abierta, y sus conclusiones sobre las fichas en duda de D3, aplicadas al reparto (D31; completado con la
  reproducción terminada, 2026-12-29, sin aprobar)
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; las 21 entradas, marcadas
- [ ] Toda acción nueva en un menú (no se prevé ninguna)
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D3: ¿un Spencer o un Bishop publicado en un libro que se tiene es referencia externa para el
  SSR, como en el 022, el 054 y el 055? Decide el destino de 51 fichas.
- [NECESITA ACLARACIÓN] D5: ¿se añade Chopra (1995) a la lista B? Es la única fuente que desbloquea dos fichas con
  solución analítica (DYN-04 y DYN-05).
- [NECESITA ACLARACIÓN] D6: ¿EJ-SEE-01 sin caso, o un caso de identidad con la deducción propia dicha como tal?
- ~~Las tres entradas cerradas que la reproducción pide reabrir (018-08, 029-04, 016-07 con 016-11)~~. *Decidido el 2026-12-29 por encargo de la propietaria.*
  Va a la 041 el inicio desde un nivel freático (D18). 029-04 sigue cerrada, y EJ-THM-01 se mide con los tubos como
  huecos (041, T24), como comparación: no cambia de S-fuente. I-19 queda fuera (D-C del análisis, §7).
- ~~D31: ¿la 052 como spec propia o dentro de esta?~~ *Decidido el 2026-12-29 por encargo de la propietaria.* Spec propia, abierta antes de cerrar
  esta (D-B del análisis, §7).
