# v0.0.186 — Spec 038, partes D y E: las medidas y los fallos de la reproducción

Fecha: 2026-12-29.

## Qué hay

- **Por qué falla cada ensayo del SSR, y tres avisos junto al factor** (D21, D25, D28, D31; REP-01, REP-05,
  REP-08, REP-31). Cada ensayo que no converge guarda su causa y su sitio, y se ven en la API y en el informe. Se
  avisa cuando el ensayo que cierra el intervalo agotó las iteraciones, cuando todos se paran en el mismo elemento y
  cuando la fase cambia materiales. El factor no cambia. Un ensayo que falla en su primer incremento ya no hace caer
  el SSR.
- **Validar dice lo mismo que el arranque del cálculo** (D24; REP-04): `project_validate` pasa por la misma
  preparación que `analysis_run`, así que no dice «ready» de un modelo que el cálculo va a rechazar.
- **Un cálculo rechazado dice sus problemas** (D22; REP-02) en lugar de caerse al escribirlos.
- **Los cortes toman la cota exacta** (D23; REP-03): el vértice de dos contornos ya no se guarda con ruido de
  redondeo, y el punto interior de una región se busca lejos de sus lados.
- **Un terreno muy blando bajo una estructura muy rígida converge** (D27; REP-07): sin nada plastificado, un residuo
  que es solo el redondeo de sus fuerzas se da por bueno, y el incremento queda marcado `floor`.
- **El caso 054 se corre con la c = 0 de su ficha** (D8), sin el rodeo de 0,1 kPa.

## Qué se encontró

- **Dónde está el umbral entre un fallo local y un mecanismo: en ninguna fuente leída.** Griffiths y Lane (1999)
  definen la rotura por agotar un tope de iteraciones que pone el usuario, y ni de Souza Neto et al. (2008) ni
  Crisfield (1991) dan un criterio de divergencia con un número. Por eso se avisa y no se juzga.
- **VER-STR-16 no fallaba: era redondeo.** Las fuerzas que se cancelan en sus nudos son 10¹⁰ veces la carga, y su
  error en doble precisión es de 2·10⁻⁶ de la carga, por encima de la tolerancia. Ahora termina en una iteración;
  antes agotaba las iteraciones, con la solución correcta desde la primera.
- **VER-XFM-15 (REP-06) no se resuelve.** No es la esquina de la ley de la junta, como se pensaba: con los datos del
  modelo distribuido termina, y con los del manual, cuyo terreno es 250 veces más blando, se para entre 0,19 y 0,55
  de la fase según la cohesión y la rigidez de la junta. Sigue abierto, con lo medido.
- **VER-STR-03 (D30) no se para en el vértice.** El Hoek-Brown frágil con m_g = 0 avanza hasta un 82,5 % de la fase y
  se detiene mientras los puntos caen a su resistencia residual. Es otro problema, y queda abierto (038-07).
- **El caso 054 vuelve a la cohesión de su ficha, c = 0** (D8). Llevaba 0,1 kPa desde la v0.0.82, porque sin rigidez
  en el vértice había colapsos falsos. Con c = 0: F = 0,789, 0,934, 1,057 y 1,139 para 0,75, 0,90, 1,03 y 1,13
  (+5,2, +3,7, +2,6 y +0,8 %). La variante a sigue pasando por su error aceptado (5,5 %), y ninguna tolerancia cambia.
  Con H/20 la a da 0,781 (+4,2 %), a un 1 % de H/10; con c = 0 y sin la rigidez del vértice daba 0,19.

### Los modelos de la reproducción, otra vez (T33; comparación, no validación)

| Modelo | F de FEM2D | Qué pasa |
|---|---|---|
| VER-SLP-24 | 0,945 | acotado; con F = 1 la fase no termina: la rigidez se queda sin inversa |
| VER-SLP-68, caso 2 | 2,211 | acotado; cierra la búsqueda lineal, sin aviso de fallo local |
| VER-SLP-12 | 1,141 | el mismo intervalo, [1,141, 1,148], con 50 y con 200 iteraciones |
| VER-SLP-31, r = 0 (dos modelos) | ninguno | todos los ensayos fallan en el mismo punto, y ahora se avisa de fallo local |
| VER-SLP-31, d = 1 kPa y r = 0,5 | 0,938 | acotado; con F = 1 falla en ese mismo punto |
| VER-SLP-31, d = 0 y r = 1 | ninguno | ningún ensayo converge |
| VER-SLP-46, perfil 2 (cinco modelos) | ninguno | ningún ensayo converge, con c de 0 a 50 psf y ψ = 0 |
| EJ-UNS-01, fase 2 | 1,125 | avisa de que la fase cambia materiales; no se compara, la referencia tampoco converge limpia ahí |
| EJ-UNS-01, fase 3 (34 h) | 2,414 | la referencia, ≥ 1,30 |
| EJ-UNS-01, fase 6 (103 h) | 2,625 | la referencia, 1,50–1,60; avisa de que un ensayo que cierra el intervalo agotó las iteraciones |
| EJ-UNS-01, fase 14 (271 h) | 2,438 | la referencia, 1,15 |

- **En VER-SLP-12 el tope de iteraciones no decide el factor**: con 50 y con 200 sale lo mismo, y el ensayo que cierra
  el intervalo se para por la búsqueda lineal. El programa de referencia da ahí 0,99 con 100 y 1,10 con 500.
  VER-SLP-17 no se ha comparado: no hay modelo suyo en FEM2D.
- **EJ-UNS-01 sigue sin bajar con la lluvia**: 2,41, 2,63 y 2,44 a las 34, 103 y 271 h, lo mismo que antes de la spec,
  y del orden del doble de la referencia. El aviso de fallo local no salta: los ensayos se paran por la búsqueda
  lineal, que no señala un elemento. Que no salte no prueba que haya un mecanismo de talud. La lluvia es todavía la
  media de cada tramo (048) y el inicio, sin nivel freático (041).
- **VER-SLP-46 y VER-SLP-31 siguen sin factor**, salvo la 31 con cohesión y dilatancia (d = 1 kPa, r = 0,5). En la 46 el
  vértice ya no se niega, pero el cálculo se para antes de cargar todo el peso. Falta el camino regularizado en el
  vértice (011-01), que espera su fuente. En la 31, la curva potencial tiene su propio vértice, que esta versión no
  toca (D4).

- **El banco se cae al escribir el resultado del caso 056**, de antes de esta spec (v0.0.82): el factor sale bien,
  [1,5625, 1,5645] frente a 1,584, y el fallo está en la línea de la comparación con el equilibrio límite. Se anota
  sin corregirlo (038-10; regla 6).

### Las medidas (D14, D16)

- **100 capas en un revestimiento** (013-07): 0,41 s de los 0,81 del cálculo del túnel del caso 025; con 10 capas,
  0,13 de 0,50.
- **Una red de miles de juntas** (015-14):

  | Juntas | T6 | Dibujarlas | Mallar | Calcular |
  |---:|---:|---:|---:|---:|
  | 105 | sin anotar | 0,7 s | 0,3 s | 0,2 s |
  | 1040 | 4332 | 11,6 s | 5,5 s | 2,2 s |
  | 2070 | 8701 | 40,7 s | 16,2 s | 4,1 s |
  | 4970 | 20 781 | 269 s | 94,5 s | 11,4 s |

  Calcular cuesta lo que la malla. Lo que crece con el cuadrado del número de juntas, o más, es dibujarlas y mallar
  (038-08). La de 4970 se midió con otras cargas en el equipo.
- **La memoria de un SSR fino** (011-13): 0,5 GB por proceso con 4000 T6 y 0,9 GB con los 7696 del caso 010, casi
  proporcional. El conjunto de procesos ya se recorta solo con esa medida. Una malla más fina, con el equipo cargado,
  se quedó sin memoria, y eso cierra el proceso: Rust no lo da como un pánico (038-09 en `spec/pendientes.md`).
- **Las dos pruebas del 019 con ψ = 0 y H/40** (011-09), 1,35156 y 1,35938, **siguen sin converger, y no era el
  vértice**. Con su rigidez ya puesta se paran al 45 y al 45,6 % de la carga: se agota la búsqueda lineal, y el camino
  regularizado no relaja en sus 1000 incrementos. Ningún punto se niega. En 1,35156 la sobretensión acaba en 8·10⁻⁴ y
  aún bajando: puede ser el tope de relajaciones y no el colapso, como ya se vio con H/20
  (`docs/motor/convergencia.md`). En 1,35938 acaba en 1,8·10⁻³ y subiendo: esa sí parece por encima del colapso. El
  intervalo del caso no cambia. Costaron 70 y 86 minutos.

Se repiten con `comprobaciones/medidas_coste.py` y `prueba_019_h40.py`, en la carpeta de la spec.

## Tests

`tests/test_failed_trials_v0186.py` (9 tests), `test_start_refusals_v0186.py` (9), `test_cut_sliver_v0186.py` (4) y
`test_soft_ground_v0186.py` (3: la viga empotrada y apoyada contra su solución, q L⁴/(192 E I), sobre un
terreno que no la sujeta). **Mutaciones**: catorce, y trece hacen fallar un test. La que pasa pedía la misma
condición por otro camino (la rigidez elástica ya implica que no hay puntos plásticos), y se ha quitado.

## Suite y banco

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **3035/3041**, sin fugas ni tramos muertos. Los
seis que fallaron miden el reloj o cancelan un cálculo con un plazo de 5 s, y se corrió con el banco y los cálculos
de otras sesiones al lado (importar el programa tardaba 20 s):

- `test_gui_interpret_v0015::test_case_005` y `test_gui_canvas_v0014::test_case_005`;
- `test_the_operations_calculation_and_its_log`;
- los tres de cancelar un cálculo, en `test_api_analysis_v0013` y `test_gui_compute_v0015`.

Repetidos solos después, con el equipo más libre, **los seis pasan**. Los dos de cancelación que se probaron también
con la v0.0.185 fallaban igual en ella con esa carga. Tras la suite solo cambiaron textos.

El banco (`validacion/banco.py`), con el motor de esta versión: **los 19 casos dentro de su tolerancia**, la variante a del 054 con su error aceptado. El banco lo
dice de 18 y cuenta el 056 como que no cumple, porque se cae al escribirlo (038-10): su intervalo se ha comprobado a
mano (−1,4 y −1,2 % de 1,584).
