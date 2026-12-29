# La reproducción de los ejemplos, terminada: análisis para las specs 038–052

Fecha: 2026-12-29. Encargo de la propietaria: «con todos los datos extraídos haga un análisis, y complete las spec ya
hechas y si es necesario haga de nuevas». **No se resuelve ninguna spec**: cada una va en su sesión, como dice
`plan-de-cierre.md`.

Los datos están en `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`, que es como se llama ahora la carpeta (antes no
llevaba la fecha delante). Allí:

- `00_INFORME.md` es el resumen.
- `00_NECESIDADES.md` recoge lo que entró en `pendientes.md` el 2026-12-17 como REP-01 a REP-30.
- `_inventario/` tiene los CSV.
- Cada caso tiene su `comparacion.md`.

Lo que calcula el programa de referencia es **comparación, nunca valor esperado** (`AGENTS.md`). Ninguna línea del
repositorio lo nombra.

## 1. Qué hay ahora que no había el 2026-12-17

El lote del programa de referencia terminó el 2026-12-29:

- 681 de 690 modelos están completos.
- Los 9 de EJ-UNS-01 (del 1-1 al 1-9) se cerraron al llegar al tope de 4 h. De ellos solo hay un intervalo del SRF.
- 345 modelos tienen SRF; 84 de ellos, en 51 ejemplos, llevan una nota de diferencia con el manual.
- 75 modelos, en 20 ejemplos, llevan avisos de convergencia.

El 2026-12-17 la mayor parte de esto aún no existía. Los REP-01 a REP-30 siguen valiendo y ya están en sus specs. Lo
nuevo es esto:

| # | Dato | De dónde | Spec |
|---|---|---|---|
| N1 | EJ-UNS-01, el SRF de la referencia según las horas de lluvia (tabla del §2) | `EJ-UNS-01…/comparacion.md` y los CSV del SRF y de sus pruebas en `_inventario/` | 038 (D25, T33), 048 (D8) |
| N2 | En la fase 2 de EJ-UNS-01 (la capa 4 pasa de c = 3000 a 3 kPa) **tampoco la referencia converge limpia**: gasta las 500 iteraciones, con 10,9 m de movimiento, y lo arrastra a las pruebas del SRF. Se ve en los cuatro modelos completos | `_inventario/avisos_convergencia.csv` | 038 (D28, REP-08) |
| N3 | SLP-12: con el tope de 100 iteraciones del modelo, la referencia da 0,99; con 500, 1,10 (manual 1,09). SLP-18: 0,61 con 100 y 1,47 con 500. **Llegar al tope de iteraciones puede pasar por rotura** | `_inventario/diferencias_manual.csv` | 038 (nueva REP-31) |
| N4 | XFM-15: el caso de FEM2D se montó con la E del manual (100 000 kPa). El modelo que se distribuye lleva E = 2,5·10⁷ kPa y ν = 0,25, y con él la referencia desliza con c = 100 kPa. FEM2D no se ha repetido con esos datos | `VER-XFM-15…/comparacion.md` | 038 (D26), 052 |
| N5 | GW-17, caso 1: el modelo distribuido lleva k = 4,9·10⁻⁵, no el 10⁻⁵ del manual. Solo se compara a igual factor de tiempo | `VER-GW-17…/comparacion.md` | 041 (D17), 052 |
| N6 | EJ-THM-01, espesor helado a 30/80/130 días: referencia 0,83 / 2,03 / 3,06 m; FEM2D, con cortina continua, 0,95 / 2,36 / 3,37; publicado 0,7 / 2,0 / 3,0. En el lateral la diferencia es mayor y no se ha investigado | `EJ-THM-01…/comparacion.md` | 041 (D19, 029-04) |
| N7 | THM-01: por simetría, el centro exacto es 200 °C, no los 200,11 del manual. El modelo montado a mano por la interfaz da 200,109; dejó sin condición el tramo de 0,99 a 1 de los laterales (I-75). El caso 075 ya da 200 °C con las esquinas a 500 °C y no cambia | `00_INFORME.md` §2 y §6 | 043 (parte A), 052 |
| N8 | **11 SRF de la referencia en duda** (§3) y 2 que no valen (JNT-03 y JNT-05). Tocan las fichas R, F-B y S del reparto | `_inventario/diferencias_manual.csv`, `<caso>/DIFERENCIAS_CON_EL_MANUAL.md` | 043 (D3, `reparto-fichas.md`), 052 |
| N9 | STR-31: los asientos de la referencia son 1,4–1,7 veces los de FEM2D, con las cargas últimas iguales. Sin investigar | `VER-STR-31…/comparacion.md` | 052 |
| N10 | **75 modelos con avisos de convergencia**, en 106 fases. En 34 de esos modelos la referencia dejó de calcular y copió la última fase a las siguientes: son **170 fases cuyos archivos no son resultados**. CON-02 avisa en 10 de 11 fases con un problema elástico | `_inventario/avisos_convergencia.csv` (columna `fases_sin_calcular`) y `fases_sin_converger.csv` | 043 (regla de uso), 052 |
| N11 | **El manual y el modelo distribuido no siempre coinciden** (N4, N5). Nadie ha revisado todos | `00_INFORME.md` §5 | 052 |
| N12 | El traductor de modelos ha traducido 346 de 396 y calculado 96; nueve taludes quedan a menos del 2 % del SRF de la referencia. Lo que más se repite en sus avisos: la retención obligatoria en los transitorios (26 modelos), que es un hueco de FEM2D (I-60, en la 041); las condiciones de filtración que cambian por fases (26) y el agua embalsada (25), que FEM2D ya tiene y solo le faltan al traductor; la resistencia no saturada φ_b (20), que FEM2D no tiene y está cerrada sin hacer (018-05); el cambio dentro de una fase (22, 018-09, la 048); y las fuerzas sísmicas (15). Lo mirado en el código está en la 041 y la 042 | `_scripts/fea_a_fem2d_avisos.md`, `fea_a_fem2d_resultados.json` | 052; I-60 ya en la 041 |
| N13 | Los modelos 1-2, 1-4 y 1-8 de EJ-UNS-01 no tienen cota superior del SRF | el estado del lote, en la carpeta de datos | 052 |
| N14 | El lote ya no corre: la máquina ya no está cargada por él | — | 043 (RNF de «máquina libre») |

## 2. EJ-UNS-01: el SRF de la referencia según las horas de lluvia (N1)

Comparación, no valor esperado. Lo publicado (Pradhan 2022) es F ≈ 1,0 a las 271 h.

| Horas | SRF | Horas | SRF |
|---:|---|---:|---|
| 0 | 1,70–1,80 | 175 | 1,50–1,70 |
| 34 | ≥ 1,30 | 185 | ≥ 1,30 |
| 42 | 1,50–1,60 | 200 | 1,30–1,40 |
| 96 | ≥ 1,50 | 216 | 1,44 |
| 103 | 1,50–1,60 | 224 | 1,24 |
| 167 | 1,70–1,90 | 260 | 1,40 |
| | | 271 | 1,15 |

- Los nueve cerrados por el tope de 4 h usaron una tolerancia de 0,005 en vez de 0,001, y por eso salen algo altos. El de
  216 h es el único completo con la tolerancia del modelo.
- FEM2D, en su versión v4 del montaje, da 2,41 / 2,63 / 2,44 a las 34 / 103 / 271 h. El SSR se para en el vértice con
  ψ = 0 de la capa somera y no forma mecanismo de talud.
- Esto es lo que la 038 (D25, T33) tiene que bajar, y la comparación que la 048 (D8) pedía.

## 3. Los 11 SRF de la referencia en duda (N8)

El valor publicado manda. Mientras no se sepa la causa, no se usa ninguno de los dos.

| Caso | Publicado | Referencia | Qué se sabe |
|---|---:|---:|---|
| SLP-18 (1) | 1,34 | 1,47 | con 500 iteraciones; con las 100 del modelo, 0,61. Equilibrio límite: 1,38 |
| SLP-28 (H = 61 m) | 1,64 | 1,40 | igual con 100 y con 500 iteraciones; al pasarlo el desplazamiento salta |
| SLP-28 (H = 62 m) | 1,55 | 1,41 | lo mismo |
| SLP-29 (arcilla) | 0,99 | 0,525 | lo mismo; el manual intercambia títulos (índice) |
| SLP-51 | 1,00 | 0,83 | equilibrio límite 0,91–0,92; Leshchinsky y Han, 1,01 |
| SLP-64 (casos 7 a 11) | 1,70 / 0,99 / 1,30 / 1,09 / 1,46 | 1,57 / 0,91 / 1,20 / 0,995 / 1,36 | siempre 7–9 % por debajo; Teoman et al. dan valores iguales o por encima de lo publicado |
| JNT-14 | 0,89 | 1,02 | sin la mejora de convergencia; otro programa de bloques da 0,90 |

JNT-03 y JNT-05 no tienen valor calculado, porque sin la mejora de convergencia el cálculo no vale. Los «equilibrio
límite» y «otro programa» son números de las notas de la reproducción; aquí no se nombra el programa.

## 4. Lo que ha caducado en los borradores del 2026-12-17

- **Ruta**: `Referencias/Ejemplos/Reproduccion_RS2` es ahora `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`. Sale en
  `pendientes.md`, `plan-de-cierre.md` y las specs 038–043, 045, 047 y 048. Se cambia en esta versión.
- **El nombre de la carpeta lleva el del programa comercial**, y aparece en un repositorio público. Hasta ahora se
  aceptaba como la única cita permitida (la ruta). **Lo decide la propietaria (D-A del §6).**
- **Versiones de la 038**: sus partes A–D se numeraban de la v0.0.179 a la v0.0.182, pero las v0.0.179 a v0.0.182 ya
  están usadas (esta es la v0.0.182). Regla nueva para todos los borradores: **las versiones se numeran al abrir la
  spec**, a partir de la que tenga `main` ese día. Los borradores dicen «v0.0.N, v0.0.N+1…».
- **Núcleo**: FEM2D y Slip2D fijan los dos `ogr-core` **v0.2.36** (FEM2D desde la v0.0.181). La 040, la 041, la 049 y el
  pedido a OGR-Core decían v0.2.26; la 049 decía además que Slip2D fijaba la v0.2.30.
- **Pedido a OGR-Core** (sin enviar): en la v0.2.36 siguen haciendo falta el punto 4 (`TransientStage` sigue con un
  solo `bcs` por etapa) y el 11 bis (`_write_json` sigue sin tratar lo que no se puede serializar). Los demás puntos
  hay que mirarlos de nuevo al enviarlo.
- Los apartados «Lo que hay hoy en el código» son de la v0.0.178. Quien abra cada spec los vuelve a mirar. Entre medias
  solo han entrado la v0.0.180 (sin institución en Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (núcleo
  v0.2.36).

## 5. Entradas nuevas en `pendientes.md` (REP-31 a REP-39)

| Id | Qué | Spec |
|---|---|---|
| REP-31 | El SSR puede contar como rotura llegar al tope de iteraciones (N3): decir si una prueba falla por el tope o por divergencia, y no tomar el tope como rotura sin avisar | 038 |
| REP-32 | Los 11 SRF de la referencia en duda (N8): averiguar la causa antes de usar ninguno | 052 |
| REP-33 | Las causas de los avisos de convergencia de la referencia (N10), empezando por CON-02; las 170 fases copiadas no se usan como contraste | 052 |
| REP-34 | STR-31: asientos de la referencia 1,4–1,7 veces los de FEM2D (N9) | 052 |
| REP-35 | THM-01: comprobar que el 200,109 del montaje a mano viene del tramo sin condición (N7) | 052 |
| REP-36 | XFM-15 en FEM2D con la E y la ν del modelo distribuido (N4) | 052 (y la 038, D26, para el deslizamiento) |
| REP-37 | Revisar qué datos del manual no coinciden con los del modelo distribuido (N5, N11) | 052 |
| REP-38 | El traductor: los 50 modelos sin traducir y los 250 sin calcular; agrupar lo que bloquea por función de FEM2D (N12) | 052 |
| REP-39 | EJ-UNS-01: la cota superior del SRF en los modelos 1-2, 1-4 y 1-8 (N13) | 052 (necesita la licencia del programa de referencia) |

## 6. Spec nueva: la 052, contraste con la reproducción

Lo de REP-32 a REP-39 es **investigar**, sin tocar el motor. Busca la causa de las diferencias y deja casos listos para
la 043. Por qué no entra en otra:

- La 043, la de validación, ya tiene 29 decisiones.
- La 038, la del motor, corrige fallos, mientras que esto los busca.

Por eso va en una spec propia, la **052**, que se abre **antes de cerrar la 043**: sus conclusiones deciden qué fichas
del reparto pasan de «en duda» a «con caso».

## 7. Lo que decide la propietaria

- **D-A**: el nombre de la carpeta `2026_12_17_Reproduccion_RS2` dentro del repositorio público. Opciones:
  - seguir citándolo como hasta ahora, como la única cita permitida;
  - citarlo como «la carpeta de la reproducción (2026-12-17)» y dejar la ruta exacta solo en `00_LEEME.md`, fuera del
    repositorio.
- **D-B**: abrir la 052 como spec propia, o meter sus REP en la 043.
- **D-C**: lo que el §6 de `00_NECESIDADES.md` ya le dejaba:
  - **018-08**, el campo inicial del flujo, que EJ-UNS-01 pide;
  - **029-04**, la convección en un nudo, que EJ-THM-01 pide y cuya diferencia N6 ya está medida;
  - **I-19**, el material propio de los elementos infinitos.

### Las decisiones (2026-12-29)

La propietaria pidió decidir las tres con criterio geotécnico y con lo visto del programa de referencia. *Decidido el 2026-12-29 por encargo de la propietaria.*
Ella puede cambiar cualquiera.

- **D-A: se sigue citando la ruta como hasta ahora**, como la única cita permitida, y sin el nombre en el texto.
  - La regla de los nombres comerciales protege el código, la documentación y los casos. El test
    `test_no_vendor_names_v0144` los vigila y deja fuera a propósito `spec/` y `docs/changelog/`: son registros de
    trabajo que dicen lo que hizo el programa de referencia al reproducirlo, y no se distribuyen.
  - La historia pública ya la tiene: quitarla de los 60 sitios de hoy no la borra y rompe el camino a la carpeta, que es lo que hace comprobable cada dato.
  - No se renombra la carpeta: la usan los guiones de la reproducción, que van con rutas relativas a ella.
- **D-B: la 052 va como spec propia**, abierta antes de cerrar la 043 (su D31).
  - Las dos no son del mismo tipo. La 043 añade casos con una referencia externa y su tolerancia (regla 1). La 052
    juzga si la referencia vale: si el SRF del programa de referencia es un mecanismo o una parada del cálculo
    (REP-31, REP-32), y si el modelo distribuido es el del manual (REP-37).
  - Mezclarlas metería en un caso de validación lo que todavía es una duda sobre la referencia. Además, la 043 ya es
    la más grande de las abiertas, y cada spec se resuelve en una sesión.
- **D-C**:
  - **018-08: el inicio desde un nivel freático entra en la 041 (D18, T23); el campo por material sigue cerrado.**
    - Es la condición inicial que manda la física: sin flujo, la carga total es la misma en todo el dominio. Por
      encima del nivel, la presión es hidrostática negativa. Cualquier otro campo de partida, como la succión nula
      o la uniforme, mueve agua desde el primer instante sin que nada la empuje. El test de T23 es esa identidad.
    - El programa de referencia parte así en EJ-UNS-01: una fase estática con el nivel y cinco años de transitorio.
      FEM2D lo aproximó con una fase estacionaria. En ese caso el efecto final es pequeño porque el nivel drena por
      la base en los cinco años, pero en un transitorio corto, como una lluvia sobre un nivel alto, no lo sería.
    - No pide nada al núcleo: `solve_transient(…, initial_head=…)` ya recibe una carga por nudo. El campo **por
      material** sí es del núcleo, y ningún caso lo pide.
  - **029-04: la convección en un nudo sigue cerrada; EJ-THM-01 se mide con los tubos dibujados como huecos (041,
    D19, T24).**
    - Un tubo de 2D en un nudo es un sumidero lineal. Alrededor, la temperatura va con ln r: la del nudo depende
      del tamaño de los elementos que lo rodean y no es la de la pared del tubo. Corregirlo pide un radio
      equivalente ligado a la malla, que no tiene fuente en la bibliografía, y la convección h P (T∞ − T) usaría
      esa temperatura equivocada.
    - El hueco con la convección en su contorno da la geometría y el intercambio verdaderos. Eso ya se puede hacer;
      lo hace pesado I-85, de la 040.
    - N6 va en la dirección que se espera: la cortina continua no deja suelo caliente entre los tubos, y en la clave
      hiela un 10–16 % más que la referencia. La diferencia del lateral, mayor y sin investigar, es justo la que
      los tubos separados pueden explicar. Medirlo con los huecos responde la pregunta sin abrir nada.
  - **I-19: el material propio de los elementos infinitos queda fuera, sin entrada nueva.**
    - Un elemento infinito no es un material más: aproxima cómo se apaga la solución en el mismo medio continuado
      hasta el infinito, con la forma C₁/r + C₂/r² + … (Zienkiewicz y Taylor 2000, §9.13). Darle otro material
      describe otro problema.
    - De los tres modelos del programa de referencia con elementos infinitos, en STR-07 su material es el del
      terreno. En STR-03 lleva E = 6777,9 MPa y ν = 0,21, mientras que el manual da un medio infinito homogéneo con
      E = 10 GPa y ν = 0,25. Es un dato del modelo distribuido que no casa con el manual, y va a REP-37 (052), no
      a una función de FEM2D.
    - STR-03 ya se valida con contorno lejano (016-11), y la diferencia grande de esa comparación es del retorno
      de Hoek-Brown frágil no dilatante (su `comparacion.md`), no del contorno.
