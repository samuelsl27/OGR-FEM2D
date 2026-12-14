# OGR FEM2D v0.0.119

**Spec 027: Rosenblueth (1975), leída.** La bajó la propietaria de PNAS; guardada en
`Referencias/Bibliografia/11_Probabilidad/` y anotada en su índice.

## Lo comprobado sobre la página

- **Lo que el programa hace es lo del artículo**: dos puntos con la asimetría nula (P± = ½,
  x± = X̄ ± σ_X, ecs. 6–8, pág. 3812), los momentos de la salida por la ec. 1 (con una variable,
  las ecs. 9 y 10: la desviación es la de la población, D8) y, con varias variables independientes,
  los 2ⁿ vértices X̄ᵢ ± σᵢ con pesos iguales (Figs. 1 y 2, pág. 3813). El código cita ahora el
  artículo y sus ecuaciones, y no la transcripción del manual (T08), en `model/statistics.py`,
  `results/probabilistic.py` y «lo que decide» (con su traducción).
- **Sus ejemplos, reproducidos** (pág. 3814): Y = X³ con X̄ = 1 y V = 0.2, por sus ecs. 9 y 11,
  1.120 y 0.543; dos variables independientes de media 1 y σ = 0.5 (0.1), 1.5625 y 1.300 (1.0201 y
  0.282).

## Lo encontrado

- **El artículo da los pesos con correlación** (Fig. 1: (1 ± ρ)/4 con dos variables; con tres,
  (1/8)(1 ± ρ₁₂ ± ρ₂₃ ± ρ₃₁)). Negar la correlación con estimas puntuales (D9) era una decisión
  nuestra y no un vacío de la fuente: se dice en la spec y queda como ampliación posible (no se
  cambia nada sin su OK).
- **Erratas del ejemplo de la pág. 3814**: imprime Y = X₁X₂ donde sus números son los de
  Y = X₁²X₂² (con X₁X₂ saldrían 1 y 0.75); y dice que la Fig. 1 da V_Y = 1.639 donde sus cuatro
  puntos dan 1.300, lo mismo que sus ecs. 16–17 (que el propio artículo da por exactas para un
  producto de funciones de cada variable).
- **No cita ningún trabajo de 1972**: su generalización a varias variables está en Rosenblueth
  (1974), *Boletín del Instituto Mexicano de Planeación y Operación de Sistemas* 26 (no está). La
  «Rosenblueth (1972)» de la documentación del programa de referencia es, con toda probabilidad, una
  errata.

## Comprobado

- `tests/test_statistics_model_v0114.py`: los ejemplos del artículo, a una unidad de la última cifra
  impresa (el artículo corta 0.2828 en 0.282).
- La suite entera.
