# OGR FEM2D v0.0.39

**Spec 011, parte I: el camino regularizado en el SSR, sus medidas y el cierre** (D21). En `main`.

## Lo que se mide y con qué criterio, escrito antes de medir (2026-12-07)

Desde la v0.0.37 el camino va encendido por defecto, y las pruebas del SSR toman los ajustes de la
fase. Una prueba que no converge por el camino normal se intenta otra vez por el regularizado
(D21). La proyección de cada prueba (009, D4) sigue sin viscosidad, porque es la del camino normal.

| Medida | Qué se compara | Criterio (D21) |
|---|---|---|
| I-a | El 019 con ψ = 0 y la malla del caso (H/20, 4500 T6) | **Comparación** frente a 1.35, el resultado publicado de Griffiths y Lane (1999) con su algoritmo viscoplástico y ψ = 0: el intervalo final dentro del **5 %** |
| I-b | El mismo, frente a su factor asociado en la misma malla ([1.39062, 1.39258]) | F ≤ el menor F asociado que no converge (Radenkovic; Yu 2006, §4.5.5) |
| I-c | El mismo, frente a lo de antes (v0.0.30: [0.97852, 0.98047]) | F ≥ el de antes. La secuencia de pruebas es la misma mientras convergen las mismas, y el camino solo añade convergencias |
| I-d | El 019 con ψ = 0 y H/40 (17 867 T6) | Sin criterio: se mide y se dice, para la dependencia de la malla |
| I-e | El talud de Tschuchnigg (Sysala et al. 2021, §8.2) con ψ = 0 y h = 2, 1 y 0.5 m | Sin criterio (Sysala, tabla 1: con ψ = 0 el factor no es único); I-b frente a su asociado de cada malla |
| I-f | El coste de cada búsqueda | Se dice |

Todo con el script de la 009 (`estudio_variantes.py`), el programa de esta versión, Rust y 16
procesos, con el equipo sin la suite corriendo.

## I1: cada prueba dice si fue por el camino (2026-12-07)

- **En el motor**, la fila de cada prueba (`strength_reduction.Row`) lleva `regularized`: True si
  convergió por el camino, o si lo intentó y tampoco convergió. Una prueba que converge por el
  camino normal es la misma bit a bit con el camino o sin él, porque el camino solo entra tras un
  fallo. Una prueba con materiales que no lo llevan (flujo asociado) nunca lo dice.
- **El `.h5`**: cada prueba de `/ssr` guarda `by_regularized_path`. Un archivo de antes, sin el
  atributo, se lee como «no fue por el camino». Una prueba con campos guarda además, como una fase,
  cómo fue por el camino (`regularized`, de la v0.0.38).
  - **La suite entera encontró un fallo de la primera versión**: el dato de la fila se escribía
    también como `regularized`, encima de ese JSON. Tres tests del SSR fallaron al leer los campos
    de una prueba (`TypeError`). Ahora tiene su propio nombre, y un test escribe una prueba que
    convergió por el camino, con sus campos, y lee las dos cosas.
- **El informe**: una fila «Pruebas por el camino regularizado» («n de N») cuando alguna fue por él,
  y en la línea de cada prueba «; por el camino regularizado» o «; tampoco por el camino
  regularizado».
- **La operación** `results_get` lo da en cada prueba y en total (`regularized_trials`).
- **La interpretación** marca en el selector de pruebas la que convergió por el camino.
- Todo con su traducción (regla 2).

`tests/test_regularized_ssr_v0039.py`, 12 tests. Las mutaciones (8 de 8 atrapadas):
- la fila sin el dato del error;
- la fila sin el dato del resultado;
- el archivo sin él;
- el informe sin su recuento;
- la línea de la prueba sin él;
- la operación sin él;
- el selector sin su marca;
- el dato escrito encima del JSON del camino de la prueba.

En el 019 con la malla de 2 m (291 T6), la búsqueda con el camino da el mismo factor que sin él,
[1.41211, 1.41406], por debajo del asociado de esa malla ([1.43945, 1.44141]). Sus cuatro pruebas por
el camino fallan también por él. Con 1 m pasa lo mismo: [1.36719, 1.36914] con el camino y sin él,
frente a [1.40625, 1.40820] del asociado. El camino solo cambia el factor con mallas más finas.

## I2: las medidas (2026-12-07)

Con el script de la 009 y 16 procesos; las salidas, en
`spec/completed/011-rendimiento-bucle-global/comprobaciones/ssr_019_psi0.*` y `ssr_tschuchnigg_psi0.*`.
Por qué fallan las pruebas, con `diagnostico_pruebas_ssr.py` (su salida, en `diagnostico_pruebas_ssr.txt`).

| Medida | Antes (v0.0.30) | Con el camino | Asociado, misma malla | Criterio |
|---|---|---|---|---|
| I-a, 019 con ψ = 0, H/20 (4500 T6) | [0.97852, 0.98047] | **[1.35938, 1.36133]**: +0.69 / +0.84 % frente a 1.35 | [1.39062, 1.39258] | 5 %: **cumple** |
| I-b, el mismo | | 1.36133 < 1.39258 | | F ≤ el menor asociado que no converge: **cumple** |
| I-c, el mismo | | 1.35938 ≥ 0.97852 | | F ≥ el de antes: **cumple** |
| I-d, 019 con ψ = 0, H/40 (17 867 T6) | [0.96094, 0.96289] | **[1.34961, 1.35156]**: −0.03 / +0.12 % frente a 1.35 | sin medir | sin criterio |
| I-e, Tschuchnigg, ψ = 0, h = 2 m (773 T6) | [1.57617, 1.57812] | [1.57617, 1.57812] | [1.66406, 1.66602] | I-b: cumple |
| I-e, h = 1 m (3093 T6) | [1.5, 1.50195] | [1.5, 1.50195] | [1.58398, 1.58594] | I-b: cumple |
| I-e, h = 0.5 m (12 213 T6) | [1.13672, 1.13867] | [1.24609, 1.24805] | [1.55273, 1.55469] | I-b: cumple |

**I-f, el coste** de cada búsqueda, con 16 procesos:

| Búsqueda | Sin el camino | Con él | Veces |
|---|---|---|---|
| 019, H/20 | 41 s | 915 s | 22 |
| 019, H/40 | 344 s | 8411 s (2 h 20 min) | 24 |
| Tschuchnigg, h = 2 / 1 / 0.5 m | 4 / 28 / 403 s | 7 / 47 / 713 s | 1.7 a 1.8 |
| 017 con ψ = 0 (811 T6), en un proceso | 15 s | 158 s | 10.5 |

Las del banco (RF-12) no cambian: sus casos son asociados y el camino no entra.

### Lo que se encontró

- **El 019 con ψ = 0 da el factor de Griffiths y Lane.** Con H/20 y con H/40, dentro del 1 % de 1.35,
  y el factor apenas cambia con la malla (−0.7 % de H/20 a H/40). Antes daba 0.98 y 0.96: pruebas que
  dejaban de converger sin estar en colapso.
- **En el talud de Tschuchnigg el camino se para en un retorno sin fuente** (D16, el hallazgo de la
  E1). Con h = 1 m, la prueba de 1.50195 falla al relajar: un punto pide el retorno al vértice con
  viscosidad, o a más superficies que sin ella. Con h = 0.5 m, la de 1.24805 igual. El factor sigue
  dependiendo de la malla (1.58, 1.50 y 1.25), aunque con 0.5 m sube de 1.14 a 1.25, más cerca de
  1.27–1.35, el intervalo «sin determinar» de Sysala et al. (2021), tabla 1. Con φ = 45° y c = 6 kPa
  hay puntos de poco confinamiento cerca de la coronación, que van al vértice. Este retorno queda
  rechazado: no hay fuente (D16), así que es hallazgo.
- **Una prueba que no relaja en 1000 incrementos no está siempre en colapso.** En el 019 con H/20, la
  prueba de 1.36133 acaba con la sobretensión todavía bajando: 2.26e-5, 2.10e-5 y 1.96e-5 en las tres
  últimas relajaciones. En la zapata por encima del colapso (C4') se queda quieta. Así que el extremo
  superior del intervalo puede ser el del tope de relajaciones, no el del colapso. Está por debajo
  del asociado, como pide Radenkovic. El tope se dice junto al resultado (regla 12, v0.0.38).
- **Con H/40, por qué fallan las pruebas de 1.35156 y 1.35938 no se ha diagnosticado.** Cada una
  costaría más de una hora en un proceso.
- **El coste es el de las pruebas que fallan.** Cada prueba que no converge con ψ < φ agota sus
  1000 relajaciones antes de darse por fallida, y en una búsqueda la mitad de las pruebas fallan.
  - En el 017 con ψ = 0 el camino no cambia el factor, [1.22070, 1.22266], igual que sin él: la
    búsqueda tarda 10 veces más para nada.
  - En el 019 con H/40, 24 veces más, y es donde da el número bueno.
  - Para la propietaria: dejarlo como está (el tope de Griffiths y Lane), o un tope menor para las
    pruebas del SSR. Un tope menor bajaría el extremo superior donde la sobretensión aún baja, como
    en la prueba de 1.36133. No se cambia sin su decisión.

## I3: el cierre (2026-12-07)

- `docs/motor/reduccion.md`: el SSR con ψ < φ, antes y con el camino, lo medido y lo que cuesta.
- `docs/motor/convergencia.md`: el camino en el SSR, y dos hallazgos más en «Lo que el estudio no pudo
  cerrar»: el retorno al vértice con viscosidad, y la prueba que no relaja sin estar en colapso.
- `spec/constitution/plan_de_desarrollo.md`: las partes E a I, hechas.
- **La anomalía 7 de la revisión** (cabeceras desfasadas):
  - los `caso.md` del 016 al 021 seguían «escrito antes de medir, en `PENDING`»; ahora dicen que están
    medidos y en el banco, con su malla, y en «Dónde se correrá», «en el banco»;
  - el del 019 recoge lo medido con ψ = 0, antes y con el camino;
  - los `esperado.json` y los modelos no cambian;
  - la ficha `VER-STR-05` nombra el caso 013 y su resultado, y ya no pide el Mohr-Coulomb en el modelo;
    añade la meseta de la G5;
  - **sin hacer**: el estado de las filas de `00_INDICE.md`, que dice PENDIENTE en todas. Pasarlas a
    VALIDADO o CON DIFERENCIAS es un juicio de cada ficha, y queda para la propietaria. Son 14 las fichas
    con su «Resultados comparados» marcado.
- La ficha `VER-STR-02` (el caso 002), en su «Seguimiento»: con ψ = 0 en 16 × 64 converge por el
  camino desde la v0.0.37. Las fichas de los casos del SSR (`VER-SLP-01`, `-10`, `-21`, `-87`) no
  cambian, porque sus casos son asociados.
- Los criterios de finalización de la spec, marcados con su evidencia.

**La spec 011, cerrada por la propietaria el 2026-12-07.** Con ella, la fase 2 de la hoja de ruta.
