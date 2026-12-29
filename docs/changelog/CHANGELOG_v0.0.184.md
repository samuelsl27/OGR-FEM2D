# v0.0.184 — Spec 038, parte A: el vértice de Mohr-Coulomb con cualquier dilatancia

Fecha: 2026-12-29.

## Qué hay

- **El retorno al vértice de Mohr-Coulomb se hace con cualquier ψ**, también con ψ = 0 y φ > 0, en la
  referencia, en NumPy y en Rust (D2): p = c cot φ (de Souza Neto, Perić y Owen 2008, Ecs. 8.81–8.83;
  Clausen 2007, §5.1.3). Hasta ahora ese punto se rechazaba y el análisis se paraba. Se sigue rechazando con
  φ = 0, que no tiene vértice, y con el término viscoso (spec 011, D16).
- **El vértice lleva rigidez en las iteraciones**: la de Koiter dividida por α = 1500 (Clausen 2007, Ecs. 8.5,
  8.6 y 8.8). Cambia las iteraciones, no la solución.
- **Los puntos en el vértice sin dilatancia se cuentan y se dicen** (D1, RF-4): son puntos que cambian de
  volumen aunque su ley diga ψ = 0. El número va con la fase en el `.h5`, en la API (`results_open`), en la
  ventana de resultados y en el informe.
- La documentación del motor: `docs/motor/convergencia.md` («El vértice de Mohr-Coulomb»), `leyes.md` y
  `ensayos.md`.
- La spec, adaptada al código de hoy; el plan y las tareas, reescritos.

## Qué se encontró

- **α = 1500 y no el 15 000 aprobado** (D3): con 15 000 el muro reforzado del caso 037 (φ = ψ = 45°, c = 0,
  sin geosintético) se para en 0,825 de su carga y con 1500 llega al final, y el caso 054 con c = 0 gasta
  menos iteraciones con 1500 en 5 de las 6 pruebas medidas. Donde los dos convergen, la solución es la misma.
- **La esquina de las juntas (D5) no lleva esa rigidez.** Medida en los modelos que la pedían, ninguno pasa a
  converger, y uno empeora. Lo que falla en el 037 con geosintético no es la esquina: la membrana, entre dos
  juntas que deslizan, se queda sin rigidez.
- **Con c = 0 y ψ = 0 el vértice ya no se rechaza, pero el análisis no llega al final** (0,26 de la carga en
  la reproducción del caso SLP-46, antes 0).
- El anillo del caso 002 con ψ = 0 en 16 × 64 se para donde antes (0,85): antes por una tangente singular y
  ahora por no converger. Eso es del flujo no asociado, no del vértice.
- El ensayo STR-06 por desplazamiento impuesto da la meseta de Jaeger con buzamientos de 60, 50, 45 y 40°.
  Con 30° no: ahí manda la roca con ψ = 0, y baja a 0,84–0,90 o agota la búsqueda lineal.

Las medidas: `spec/completed/038-robustez-del-motor/comprobaciones/medidas_t1.txt`; se repiten con
`estudio_vertice.py`, en la misma carpeta.

## Tests

`tests/test_apex_v0184.py`: 6 tests (el anillo que daba una tangente singular; las iteraciones cambian y la
solución no; la cuenta, con y sin la marca del residual; el archivo, la API y el informe; STR-06 contra
Jaeger). Mutaciones comprobadas, y cada una hace fallar alguno: α × 10¹²; la cuenta sin su ψ = 0; la cuenta
fuera del archivo; el punto marcado con su ley de pico.

Cambian los tests que fijaban el rechazo del vértice con ψ = 0: ahora comprueban el retorno, y el rechazo se
prueba con Drucker-Prager, que lo conserva. Y la identidad de la curva potencial con b = 1 y Mohr-Coulomb
(`test_ssr_complements_engine_v0078`) compara en el vértice solo las tensiones: la curva conserva ahí su tangente
nula, y Mohr-Coulomb ya no.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **2977/2978**, sin fugas ni tramos
muertos. Falla `test_gui_interpret_v0015::TestD15.test_case_005`, que compara con el reloj: 1,26 s con otra suite
al lado, para un límite de 1,0 s. En este equipo pasa del límite también sin estos cambios: 1,02 s en el árbol limpio
de la v0.0.183.
