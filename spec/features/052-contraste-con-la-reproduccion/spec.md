# Spec 052 — Contraste con la reproducción

> **Borrador del 2026-12-29**, preparado en la sesión del análisis de la reproducción para la sesión que la resuelva;
> sus decisiones van para el OK de la propietaria al abrirla. Sale de `spec/analisis-reproduccion-2026-12-29.md`,
> §5 y §6. Recoge **ocho entradas** de `spec/pendientes.md`:
> [REP-32](../../pendientes.md#p-rep-32), [REP-33](../../pendientes.md#p-rep-33),
> [REP-34](../../pendientes.md#p-rep-34), [REP-35](../../pendientes.md#p-rep-35),
> [REP-36](../../pendientes.md#p-rep-36), [REP-37](../../pendientes.md#p-rep-37),
> [REP-38](../../pendientes.md#p-rep-38) y [REP-39](../../pendientes.md#p-rep-39).
>
> Los datos están fuera del repositorio, en `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2` (la «carpeta de
> datos»): `00_INFORME.md` (§2, §5 y §7), `_inventario/` (`diferencias_manual.csv`, `avisos_convergencia.csv`,
> `fases_sin_converger.csv`, `anulados_sin_converger.csv`), `_scripts/fea_a_fem2d_avisos.md` y el `comparacion.md`
> de cada caso.
>
> **Es una spec de investigar, no de programar**: busca la causa de las diferencias entre FEM2D, el programa de
> referencia y lo publicado, **sin tocar el motor**. Lo que el programa de referencia calcula es comparación,
> **nunca valor esperado** (AGENTS.md, «Documentación de referencia»). **Se abre antes de cerrar la 043** (043, D31):
> sus conclusiones deciden qué fichas del reparto de la 043 pasan de «en duda» a «con caso».
>
> **Si va como spec propia o dentro de la 043 lo decide la propietaria** (D2; la D-B del análisis, §7).

## Revisión del 2026-12-29

### Lo que dicen los datos

- **REP-32, los SRF en duda** (`_inventario/diferencias_manual.csv`; análisis, §3). De los 84 modelos con nota, 11
  quedan «En duda» y 2 «El cálculo no vale» (`00_INFORME.md`, §5). Publicado frente a la referencia:

  | Caso | Publicado | Referencia | Lo que dice la nota |
  |---|---:|---:|---|
  | SLP-18 (1) | 1,34 | 1,47 | con 500 iteraciones por escalón; con las 100 del modelo distribuido, 0,61. Un programa de equilibrio límite da 1,38 con Bishop y Spencer |
  | SLP-28 (H = 61 m) | 1,64 | 1,40 | igual con 100 y 500 iteraciones; al pasarlo, el desplazamiento salta. Otra versión distribuida con la misma H, c y φ (otra malla, tolerancia 0,001 y otra resistencia residual a tracción) da 1,63. Un programa de equilibrio límite da 1,616; Ng y Shi, 1,636 |
  | SLP-28 (H = 62 m) | 1,55 | 1,41 | lo mismo; la otra versión da 1,51. Equilibrio límite 1,535; Ng y Shi, 1,527 |
  | SLP-29 (arcilla) | 0,99 | 0,525 | igual con 100 y 500 iteraciones; el desplazamiento salta. Un programa de equilibrio límite y Tandjiria dan 0,93–0,98. El manual intercambia títulos (índice de fichas) |
  | SLP-51 | 1,00 | 0,83 | un programa de equilibrio límite da 0,91–0,92; Leshchinsky y Han, 1,01 |
  | SLP-64, casos 7 a 11 | 1,70 / 0,99 / 1,30 / 1,09 / 1,46 | 1,57 / 0,91 / 1,20 / 0,995 / 1,36 | siempre del 7 al 9 % por debajo. Teoman et al. dan 1,79 / 1,13 / 1,30 / 1,08 / 1,51 |
  | JNT-14 | 0,89 | 1,02 | sin la mejora de convergencia; otro programa de bloques da 0,90 |
  | JNT-03 y JNT-05 | 1,12 y 1,65 | sin valor | no convergen en ninguna prueba, ni con SRF 0,01 (tolerancia de 1e-8) |

  Los números de «equilibrio límite» y «otro programa» son de las notas de la reproducción, no de una fuente
  publicada: son comparaciones.
- **REP-33, los avisos de convergencia** (`_inventario/avisos_convergencia.csv`; `00_INFORME.md`, §5). 75 modelos
  de 20 ejemplos y 106 fases, sin contar las pruebas del SRF:
  - 14 fases no aplican toda la carga, 74 gastan todas las iteraciones en el último escalón y 18 solo avisan en
    escalones intermedios;
  - en 34 modelos el programa dejó de calcular y copió los valores a las fases siguientes: **170 fases copiadas**,
    en la columna `fases_sin_calcular`. No son resultados (043, D30);
  - **49 de las 106 son de ensayos de carga hasta la rotura** (STR-18, 19, 22, 23, 24, 27 y 32), donde dejar de
    converger puede ser la propia rotura;
  - **CON-02 avisa en 10 de sus 11 fases**, con un problema del manual elástico. En todas gasta las 500
    iteraciones, y la tolerancia alcanzada va de 9,7·10⁻⁵ a 1,3·10⁹ con 0,001 pedida
    (`VER-CON-02…/AVISOS_DE_CONVERGENCIA.md`). Es el primero que hay que mirar;
  - el resto: CNS-01 (12), STR-06 (9), JNT-16 (7), STR-31 (6), EJ-UNS-01 (4), EJ-EXC-01 (2), GW-11 (2), GW-05,
    GW-06, GW-09, STR-05 y STR-15 (1 cada uno). Cuentas sacadas del CSV.
- **REP-34, STR-31** (`VER-STR-31…/comparacion.md`): las cargas últimas casi coinciden (sin punta, FEM2D 273 kN y
  la referencia unos 284, analítica 271,4; con punta, 497,5 y 498, analítica 493,4). **Los asientos no**: a 270 kN,
  FEM2D 0,0301 mm y la referencia 0,0451; la lectura de la figura del manual era ≈ 0,045. La referencia da de 1,4 a
  1,7 veces el asiento de FEM2D. Sus seis fases con aviso son las últimas de cada modelo (8 a 11 de 11 sin punta;
  11 y 12 de 12 con punta).
- **REP-35, THM-01** (`VER-THM-01…/comparacion.md`; `00_INFORME.md`, §2 y §6): el centro exacto es 200 °C por
  simetría. El modelo montado a mano por la interfaz (`fem2d/VER-THM-01_placa_esquinas.ogrfem2d`) da 200,109 con
  1265 nudos (200,009 con 461). La interfaz rechazaba las dos condiciones en la esquina (I-75), y el montaje dejó
  sin condición el tramo de 0,99 a 1 de los laterales. Que la diferencia venga de ahí es probable y está sin
  comprobar.
- **REP-36, XFM-15** (`VER-XFM-15…/comparacion.md`): FEM2D se montó con E = 100 000 kPa y ν = 0,4, los del manual.
  El modelo distribuido lleva E = 2,5·10⁷ kPa y ν = 0,25, y con él la referencia desliza con c = 100 kPa, mientras
  que en FEM2D esa junta no desliza. Con deslizamiento (c = 10 kPa), la teoría del caso 093 (v_t = min(v_i, c/Z))
  da 0,038 m/s en la cabeza y FEM2D, de 0,046 a 0,048. El deslizamiento que no termina es REP-06, de la 038.
- **REP-37, el manual frente al modelo distribuido** (`00_INFORME.md`, §5). *Decidido el 2026-12-29 por encargo de la propietaria.* Se suma un
  tercero, STR-03: el material de sus elementos infinitos lleva E = 6777,9 MPa y ν = 0,21, frente al medio
  homogéneo del manual, con E = 10 GPa y ν = 0,25 (D-C del análisis, I-19). Antes se habían visto dos, GW-17 (k = 4,9·10⁻⁵
  en el modelo y 10⁻⁵ en el manual) y XFM-15 (E y ν). **No se ha revisado el resto.**
- **REP-38, el traductor** (`00_INFORME.md`, §1; `_scripts/fea_a_fem2d_avisos.md`): 346 de 396 modelos traducidos y
  96 calculados; nueve taludes a menos del 2 % del SRF de la referencia. Lo que bloquea la traducción se repite
  (análisis, N12): la retención obligatoria en los transitorios (26 modelos, I-60), las condiciones de filtración
  que cambian por fases (26), el agua embalsada (25), la resistencia no saturada φ_b (20) y las fuerzas sísmicas
  (15).
- **REP-39, EJ-UNS-01** (el estado del lote en la raíz de la carpeta de datos, «Cerrados por el tope de cálculo»;
  `_inventario/anulados_sin_converger.csv`): los nueve modelos cerrados a las 4 h solo dan un intervalo del SRF; en
  el 1-2 (≥ 1,3), el 1-4 (≥ 1,5) y el 1-8 (≥ 1,3) la cota superior está «no probado». Repetirlos necesita la
  licencia del programa de referencia.

### Lo que hay hoy en el repositorio (v0.0.182)

- **Los casos de la suite que tocan estas fichas** (`validacion/casos/`, `"ficha"` de cada `esperado.json`): 036
  (STR-31, cargas últimas analíticas), 043 (GW-17, Terzaghi), 049 (CON-02, Mandel), 075 (THM-01, el centro a 200
  exactos con las esquinas a 500 °C, medido a 3·10⁻¹² en la spec 029), 092 (STR-27) y 093 (la teoría de la junta
  que desliza). Su referencia es analítica: **nada de esta spec los cambia** (regla 9).
- **Las fichas en duda no tienen caso**: en `043-validacion-y-banco/reparto-fichas.md` van marcadas con
  «SRF de la referencia en duda (REP-32)» o «sin valor calculado (REP-32)», y esperan a esta spec (043, D3).
- **XFM-15** va como E-038 en el reparto: no termina deslizando (REP-06).
- **El traductor y sus resultados** están en la carpeta de datos (`_scripts/fea_a_fem2d.py` y
  `fea_a_fem2d_resultados.json`), no en el repositorio. Su `fea_a_fem2d_LEEME.md` todavía da la ruta antigua de la
  carpeta.

### Decisiones

**Alcance**

- **D1. Las ocho entradas, en cuatro partes**, todas sin tocar el motor:
  - **A, leer y clasificar, sin calcular**: REP-32 (las notas y las fuentes), REP-33 (los avisos) y REP-37 (el
    manual frente al modelo).
  - **B, corridas de FEM2D con lo que hay**: REP-35 (THM-01), REP-36 (XFM-15) y REP-34 (STR-31).
  - **C, el traductor**: REP-38, con la máquina libre.
  - **D, con la licencia del programa de referencia**: REP-39, y repetir JNT-03 y JNT-05 si la A lo pide. **Solo con
    el OK de la propietaria, pedido antes** (D9).
- **D2. Spec propia, o dentro de la 043** (la D-B del análisis, §7). **Decide la propietaria.**
  - **Recomiendo spec propia**: la 043 ya tiene 31 decisiones, y la 038 corrige fallos mientras que esto los busca
    (análisis, §6).
  - *Alternativa*: sus REP entran en la 043 como una parte F, y la 043 rehace su D31 y su plan.

**Las reglas**

- **D3. Lo que calcula el programa de referencia es comparación, nunca valor esperado** (AGENTS.md).
  - El valor publicado manda. Mientras no se sepa la causa de una diferencia, no se usa ninguno de los dos
    (análisis, §3).
  - Lo que digan las notas de «un programa de equilibrio límite» u «otro programa» es también comparación.
  - Ningún caso de la suite cambia por esta spec (regla 9), y ninguna cifra de la reproducción entra en un
    `esperado.json` como valor esperado.
- **D4. Sin tocar el motor, la interfaz ni el núcleo.**
  - Si sale un fallo del motor, va como **entrada nueva para la 038** en `pendientes.md`, con lo encontrado y la
    evidencia, reportado antes (regla 6); uno de interfaz, a la 040 o la 042. Aquí no se arregla.
  - Las corridas se hacen con scripts en `comprobaciones/` que leen los modelos y escriben sus salidas `.txt`, como
    la 018 y la 022. Nada de eso entra en la suite.
  - OGR-Core, OGR-GUI y OGR Slip2D no se tocan.
- **D5. Las fases copiadas nunca se usan** (043, D30): antes de leer una fase de un modelo de la referencia, se
  mira que no esté en `fases_sin_calcular` de `avisos_convergencia.csv`. Una fase con aviso que no se copió se usa
  solo después de clasificar su aviso (D7).

**Parte A, leer y clasificar**

- **D6. Cada SRF en duda, con una conclusión escrita** (REP-32). Para cada uno de los once y para JNT-03 y JNT-05:
  - la nota del CSV y el `DIFERENCIAS_CON_EL_MANUAL.md` del caso;
  - los datos del modelo distribuido frente al manual (D8);
  - la fuente publicada, si está en `Bibliografia` o en la lista B del plan de cierre (Leshchinsky y Han (2004)
    está en la B, por 016-03). Si no está, se dice y no se busca (043, D5);
  - las pistas que ya dan las notas: en SLP-28, la otra versión distribuida que se acerca al manual (otra malla,
    otra tolerancia, otra resistencia residual a tracción); en SLP-18, el tope de iteraciones (REP-31, de la 038);
    en SLP-29, los títulos intercambiados del manual;
  - si el traductor ya calculó ese modelo en FEM2D, su SRF, como otra comparación.
  - **La conclusión es una de cuatro**: la causa está en el programa de referencia (sus ajustes, su tope); en los
    datos (el manual y el modelo no coinciden); en el valor publicado (una errata, otro método); o «sin causa
    encontrada». Con ella, la ficha lleva una propuesta de código para el reparto de la 043.
  - JNT-03 y JNT-05 no tienen número de la referencia: sin la licencia, su conclusión es «sin valor calculado», y la
    ficha sigue con su código (S-func).
- **D7. Los avisos de convergencia, clasificados por modelo** (REP-33).
  - **CON-02 primero**: un problema elástico no debería gastar 500 iteraciones. Se lee su modelo (los ajustes del
    cálculo, la tolerancia, los materiales) y se dice si sus resultados valen como comparación. El caso 049 no
    cambia: su referencia es Mandel.
  - **Los ensayos hasta la rotura** (STR-18, 19, 22, 23, 24, 27 y 32, 49 fases): si la carga donde deja de converger
    es la de rotura publicada, el aviso es la rotura y se dice así.
  - **El resto** (47 fases), uno a uno.
  - El producto: una tabla por modelo con «se puede usar como comparación hasta la fase N» o «no se usa», y su
    motivo.
- **D8. El manual frente al modelo distribuido** (REP-37): para cada caso que la 043 o esta spec vaya a usar como
  comparación, los datos que su `datos.md` lee del manual frente a los del modelo distribuido (materiales, cargas,
  contornos). Las diferencias van a una tabla; no se revisan los 690 modelos, solo los que se usan.

**Parte B, corridas de FEM2D**

- **D9. THM-01 con las esquinas a 500 °C** (REP-35): el modelo de la interfaz de la reproducción, con las esquinas
  superiores a 500 °C como el manual, puestas como en el 075 (dos condiciones en sus vértices que mandan sobre las de
  los lados). Si da 200 °C dentro del error de su malla, la diferencia queda explicada por el tramo sin condición; si
  no, se reporta (regla 6). El 075 no cambia.
- **D10. XFM-15 con la E y la ν del modelo distribuido** (REP-36): el modelo de FEM2D de la reproducción con
  E = 2,5·10⁷ kPa y ν = 0,25, sin deslizamiento y con c = 100 kPa. Se dice si la junta desliza, como en la
  referencia. Si no termina, es REP-06 (038) y se anota, no se rodea.
- **D11. Los asientos de STR-31** (REP-34): por qué la referencia da de 1,4 a 1,7 veces el asiento de FEM2D.
  - Primero, los datos de los dos modelos frente al manual (D8), y si la fase de 270 kN de la referencia tiene aviso
    (D7).
  - Después, lo que mueve el asiento en FEM2D con la misma carga, una cosa cada vez, **escrito antes de medir**.
  - Si la causa es un fallo de FEM2D, entrada nueva para la 038 (D4). El 036 valida las cargas últimas, no el
    asiento, y no cambia.

**Parte C, el traductor**

- **D12. Los bloqueos del traductor, por función de FEM2D** (REP-38): agrupar los 50 modelos sin traducir y los 250
  traducidos sin calcular por lo que les falta (`fea_a_fem2d_avisos.md`), y decir de cada grupo si la función ya
  está en FEM2D, en una spec abierta (I-60, en la 041) o en ninguna.
  - Lo que falte y no esté en ninguna spec, como entrada nueva en `pendientes.md`, para la propietaria.
  - Seguir calculando lo traducido, con la máquina libre, solo para los modelos que sirvan a D6 o a la 043.
  - Lo que el traductor calcule es comparación (D3), y el traductor sigue fuera del repositorio.

**Parte D, con licencia**

- **D13. La cota superior de EJ-UNS-01 1-2, 1-4 y 1-8** (REP-39): **antes de nada se avisa a la propietaria**, que
  decide la licencia y el tiempo de máquina. Si dice que sí, se quita la línea del modelo de
  `anulados_sin_converger.csv` y se repite con más tiempo (`00_INFORME.md`, §7). Si dice que no, REP-39 se cierra
  con el intervalo que hay.

**La forma**

- **D14. El producto**, en `conclusiones.md` de esta carpeta:
  - una conclusión por caso (D6, D9, D10, D11, D13) y la tabla de avisos (D7);
  - para cada ficha en duda de la 043, el código que propone (C, S-prog, S-ref…), para que la 043 lo aplique (su
    T31b);
  - las entradas nuevas para la 038 (u otra spec), si sale un fallo.
- **D15. Versiones**: una por parte, numeradas al abrir la spec a partir de la que tenga `main` ese día (v0.0.N,
  v0.0.N+1…; el 2026-12-29, `main` está en la v0.0.182). Cada una con su changelog, que registra qué se encontró.
  La D, solo si la propietaria da el OK de D13.

## Contexto y objetivo

La reproducción de los ejemplos del programa de referencia terminó el 2026-12-29 con diferencias sin explicar: once
SRF que se apartan de lo publicado, 106 fases con avisos de convergencia, asientos que no coinciden, dos modelos que no
casan con su manual. Mientras no se sepa por qué, ninguno de esos números sirve, ni siquiera como comparación, y las
fichas de la 043 que dependen de ellos no se pueden cerrar. Esta spec busca las causas, sin tocar el motor, y deja
cada ficha con una conclusión.

## Usuarios / actores

La propietaria, que decide el reparto de la 043, la licencia (D13) y si esto va como spec propia (D2). Quien resuelve
la 043, que necesita saber qué comparaciones valen. Quien mantiene el motor, que recibe como entradas para la 038 los
fallos que salgan.

## Historias de usuario

- H1: Como propietaria quiero saber por qué cada SRF en duda se aparta de lo publicado, para decidir qué fichas pasan
  a caso.
- H2: Como quien resuelve la 043 quiero una lista de los modelos de la referencia que valen como comparación y hasta
  qué fase.
- H3: Como quien mantiene el motor quiero que un fallo de FEM2D que salga del contraste llegue como entrada de la
  038, con su evidencia.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA tiene en `conclusiones.md` una conclusión por cada SRF en duda y por JNT-03 y JNT-05, de las
  cuatro de D6, con su fuente (D6).
- RF-2: EL SISTEMA tiene la tabla de los 75 modelos con avisos, cada uno con «se usa hasta la fase N» o «no se usa» y
  su motivo, empezando por CON-02 (D7).
- RF-3: CUANDO se use un modelo de la referencia como comparación, sus datos frente al manual están en la tabla de D8.
- RF-4: EL SISTEMA tiene medido THM-01 con las esquinas a 500 °C (D9), XFM-15 con la E y la ν del modelo (D10) y el
  estudio de los asientos de STR-31 (D11), cada uno con su salida en `comprobaciones/`.
- RF-5: EL SISTEMA tiene los bloqueos del traductor agrupados por función, con la spec que los cubre o «ninguna»
  (D12).
- RF-6: SI una conclusión encuentra un fallo del motor, ENTONCES EL SISTEMA lo deja como entrada nueva para la 038 en
  `pendientes.md`, sin corregirlo aquí (D4).
- RF-7: SI se usa una fase de un modelo de la referencia, ENTONCES no es ninguna de las 170 copiadas (D5).

## Validación numérica

No se valida nada nuevo: es una spec de comparación.
- Los valores esperados siguen siendo los publicados o los analíticos: THM-01, 200 °C por simetría (el 075); STR-31,
  las cargas últimas analíticas (el 036); XFM-15, v_t = min(v_i, c/Z) (el 093); los SRF publicados de cada ficha.
- Lo del programa de referencia, lo del traductor y lo de las notas («un programa de equilibrio límite», «otro
  programa») son comparaciones (D3).

## Requisitos no funcionales

- **La máquina libre** solo para la parte C (el traductor; los taludes de la referencia tardaban de 2 a 25 min cada
  uno, el estado del lote en la carpeta de datos). La A no calcula; la B son modelos pequeños.
- Ningún nombre de programa comercial en el repositorio: se dice «el programa de referencia», «un programa de
  equilibrio límite» u «otro programa». La única excepción es la ruta de la carpeta de datos.
- Nada de esta spec añade texto visible ni acciones de menú.

## Casos límite

- Un SRF en duda cuya causa no se encuentra: «sin causa encontrada», y la ficha sigue sin caso en la 043.
- Una fase con aviso que es la propia rotura (los ensayos hasta la rotura): se usa hasta la última fase que converge,
  dicho.
- Un modelo distribuido que no coincide con su manual: la comparación se hace con los datos del modelo, y se dice.
- Una corrida de FEM2D que no termina (XFM-15 deslizando): se anota con su motivo, es de la 038, y no se repite con
  otro ajuste para hacerla terminar.
- La propietaria dice que no a la licencia: REP-39 se cierra con el intervalo que hay; JNT-03 y JNT-05, sin valor.

## Fuera de alcance

- Corregir el motor: el SSR que cuenta el tope de iteraciones como rotura (REP-31), el deslizamiento de XFM-15 que no
  termina (REP-06) y lo que salga de aquí van a la 038.
- La interfaz: I-75 (las dos condiciones en la esquina) y los demás hallazgos de interfaz, en la 040 y la 042.
- Validar fichas: lo hace la 043 con lo que esta spec concluya.
- Las comparaciones de EJ-UNS-01, EJ-THM-01 y GW-17 que piden la 038, la 041 y la 048 (análisis, N1, N5, N6).
- Las funciones que bloquean el traductor: aquí solo se agrupan (D12).
- Revisar los 690 modelos frente a su manual: solo los que se usan (D8).

## Criterios de finalización

- [ ] `conclusiones.md` con RF-1, RF-2, RF-3 y RF-5
- [ ] Las corridas de RF-4 con su salida en `comprobaciones/`
- [ ] El código propuesto para cada ficha en duda, pasado a la 043
- [ ] Los fallos que salgan, como entradas para la 038 (u otra spec) en `pendientes.md`
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; REP-32 a REP-39, marcadas
- [ ] Ningún nombre comercial en el repositorio (`grep`)
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- ~~D2: ¿spec propia o dentro de la 043?~~ *Decidido el 2026-12-29 por encargo de la propietaria.* Spec propia, abierta antes de cerrar la 043
  (D-B del análisis, §7).
- [NECESITA ACLARACIÓN] D13: ¿se usa la licencia del programa de referencia para la cota superior de EJ-UNS-01 1-2,
  1-4 y 1-8, y para repetir JNT-03 y JNT-05 si la A lo pide?
- [NECESITA ACLARACIÓN] D12: ¿se sigue calculando con el traductor más allá de los modelos que sirvan a D6 y a la 043?
