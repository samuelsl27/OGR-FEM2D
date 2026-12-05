# La reducción de resistencia al corte (SSR) en el motor

Cómo reduce el motor la resistencia de cada ley para el SSR (spec 009). El código, en
`ogr_fem2d/engine/reference/reduction.py`. La búsqueda del factor, la prueba y los resultados se
añaden aquí con sus tareas (spec 009, T2 a T6).

## Las reglas (spec 009, D5, D6, D8, D9, D10)

`reduced(ley, F)` devuelve **la misma ley con otros parámetros** (`replace`): una ley reducida es una
fila más de la tabla de materiales, y el motor no sabe que está reducida (regla 11). F es un número
finito mayor que 0. **Con F = 1 devuelve la ley misma, bit a bit**: arctan(tan x) no es x en el
último bit, y la prueba con F = 1 tiene que ser la fase calculada sin reducir.

| Ley | Qué se reduce | Fuente |
|---|---|---|
| Mohr-Coulomb | c/F; φ_F = arctan(tan φ/F) | Griffiths y Lane (1999), *Géotechnique* 49(3), ecs. (4) y (5), pág. 390 |
| | ψ_F = arctan(tan ψ/F): con ψ = φ sigue asociado y con ψ = 0 sigue en 0; ψ_F ≤ φ_F siempre | Sysala et al. (2021), *IJNAMG* 45, ec. (2.1) (pág. 5 de la copia de arXiv) |
| | El corte a tracción, **σt / max(F, 1)** | Sin fuente (D5): es una resistencia del material. Con F < 1 se queda como está (abajo) |
| | Los valores residuales (c_r, φ_r, σt_r), por el mismo F y con las mismas reglas | Sin fuente (D10): el resultado lo dice |
| Drucker-Prager | c, φ y ψ como Mohr-Coulomb, y **el ajuste se rehace** con los ángulos reducidos (η, ξ y η̄ son propiedades de φ, ψ y el ajuste: de Souza Neto et al. 2008, ecs. 6.122–6.124) | D8: el ajuste en deformación plana no es lineal en φ, así que dividir η y ξ no es reducir c y φ |
| Elástica | Nada: devuelve la ley misma | — |
| Hoek-Brown | **Se rechaza** (`NotReducible`), con su motivo | D9: sin Benz et al. (2008), no hay reducción exacta del criterio |

### Por qué el corte a tracción no se divide por F < 1

El vértice de Mohr-Coulomb no se mueve con la reducción: (c/F) · cot φ_F = (c/F) · F/tan φ = c · cot φ.
Con F ≥ 1, σt/F ≤ σt < c cot φ, así que el corte sigue en su rango de la spec 008 (D3: 0 ≤ σt <
c cot φ). Con F < 1 (un modelo inestable sin reducir, en el que la búsqueda sube la resistencia),
σt/F crece y, por debajo de F = σt/(c cot φ), queda por encima del vértice, donde la 008 lo rechaza.
**Decisión de la propietaria del 2026-12-05, hallada en la T1**: por debajo de 1 el corte se queda
como está. Lo mismo para el residual, que sigue por debajo del de pico y de su vértice.

### Toda copia es una ley válida

Con estas reglas, ψ_F ≤ φ_F, ψ_F ≤ φ_r,F y σt_F < c_F cot φ_F se cumplen solas. Un test pasa la
validación del motor (`engine/model.py`) a cada copia en un barrido de F de 0.01 a 100, con corte,
con residuales y con ψ = φ (`tests/test_reduction_rules_v0026.py`).

## La búsqueda del factor y el barrido (spec 009, D1, D2, D18)

`engine/strength_reduction.py`: `search(oráculo, ajustes, anchura)` y `sweep(…)`, **puras**. El
oráculo recibe una tanda de factores y dice de cada uno si su prueba converge (y lo que se guarde de
ella). No saben nada del motor: la prueba de verdad es la T5.

**La búsqueda (D1).** La primera prueba, en la estimación (1.0). Mientras convergen, se sube el paso
(0.5); mientras no, se baja a la mitad. Después se biseca entre el mayor factor que converge y el
menor que no, hasta que distan como mucho la tolerancia (0.01, absoluta). **El factor crítico es el
mayor que converge**, y el resultado da además el intervalo. Los factores son las sumas y las mitades
mismas, sin redondear. F va entre f_min y f_max (0.01 y 100), con 40 pruebas como mucho. Para por
una de cuatro razones (RF-4):

| Razón | Qué quiere decir | Factor |
|---|---|---|
| `found` | El intervalo es como mucho la tolerancia | El mayor que converge |
| `upper_bound` | Todas convergen hasta f_max | f_max, como cota inferior |
| `none_converged` | Ninguna converge hasta f_min | Ninguno |
| `trials_exhausted` | Se acabaron las pruebas | El mayor que converge, con el intervalo alcanzado |

La bisección se apoya en que el problema es monótono en F: un factor con solución la tiene en todo
factor menor. Es el lema 3.1 de Sysala et al. (2021, pág. 6 de la copia de arXiv), demostrado para la
ley asociada. Con ψ < φ no hay demostración (D7). El algoritmo es el de Farnsworth (2015, pág. 14).

**El barrido (D2).** Todos los factores de la estimación al final, de paso en paso, cada uno
calculado desde la estimación y no sumando. El crítico es el mayor que converge antes del primero
que no converge.

**Varios procesos (D18).** Con una anchura W > 1, la búsqueda pide en una tanda las pruebas
siguientes de su árbol de decisiones: las dos respuestas posibles de la prueba que toca, y las de
esas, nivel a nivel, hasta W. Después recorre el camino que dicen las respuestas. **Solo cuentan las
pruebas del camino de la búsqueda en serie**, así que las pruebas, el factor, el intervalo y la razón
no dependen de W. Las de fuera del camino se descartan y se cuentan (`computed`, `discarded`). El
barrido pide todos sus factores, W a la vez. Con la tolerancia de los casos (0.002), una búsqueda
de 10 tandas en serie (F* = 1.37) baja a 4 o menos con W = 15.

## La prueba: una fase desde el estado de la anterior (spec 009, D4)

`analysis.stage_from(modelo, i, antes, variante, …, project_start=True)` resuelve la fase del SSR
desde el estado del final de la anterior: desplazamientos, tensiones y variables de estado, con las
marcas frágiles. La resuelve aunque sus datos sean los de la anterior. Con `project_start`, las
tensiones de partida pasan antes por las leyes (las reducidas) con deformación nula, y las que quedan
fuera de la superficie vuelven a ella (Ugai 1989, fig. 1). El desequilibrio que eso deja forma parte
de la carga de la fase y se quita en sus escalones: sin ello, una prueba con c reducido no arranca.
Con las leyes de la fase no cambia nada, bit a bit.
