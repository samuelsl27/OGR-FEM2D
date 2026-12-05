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
