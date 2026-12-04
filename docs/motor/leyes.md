# Las leyes constitutivas del motor

El contrato común de ley constitutiva (spec 008, D1 y RF-8), lo que lleva cada ley y cómo se añade
una. El código, en `ogr_fem2d/engine/reference/laws.py` (el contrato) y un módulo por ley en
`ogr_fem2d/engine/reference/`; su variante compilada, en `rust/src/`.

## El contrato

Una ley es un objeto inmutable (un `dataclass` congelado) con sus parámetros. Toda ley da:

| Qué | Para qué |
|---|---|
| `young`, `poisson` | La rigidez elástica: la del primer tanteo de cada escalón y la matriz elástica del solver |
| `n_state` | Cuántas variables de estado guarda en cada punto de integración: un número fijo por ley (0 en la elástica y en el Mohr-Coulomb perfecto) |
| `integrate(stress, state, strain_increment)` | La función constitutiva incremental de un punto (de Souza Neto et al. 2008, ec. 4.60): desde la tensión y el estado del **principio del escalón** y el incremento de deformación de todo el escalón, la tensión y el estado del final, el **modo** de rotura y la **tangente consistente** de esa actualización (ec. 4.81). Devuelve un `LawUpdate` |
| `replace(**cambios)` | Una copia con otros parámetros, de la misma ley (para el SSR de la spec 009; qué parámetros y con qué regla reduce cada ley es de esa spec) |

**Convenio** (regla 10): tracción positiva. Una tensión es (σxx, σyy, σzz, τxy) y el incremento de
deformación (Δεxx, Δεyy, Δγxy) en deformación plana, con una tangente de 3 × 3; en axisimetría, cuatro
componentes (r, z, θ, rz) y una tangente de 4 × 4. Los parámetros llegan en unidades coherentes y los
ángulos en radianes: las unidades del usuario y los grados se quedan en el modelo (regla 11).

**La tangente es obligatoria** (D1): el solver es un Newton completo (spec 001, D7, que descartó la
rigidez inicial). La derivada numérica solo se usa en los tests, para comprobarla.

**El modo** (D11) es un conjunto de bits, ampliable (la spec 025 añadirá las familias de juntas):

| Bit | Nombre | Qué dice |
|---|---|---|
| 0 | — | Elástico |
| 1 | `SHEAR` | Volvió a una superficie de corte |
| 2 | `TENSION` | Volvió a una superficie de tracción |
| 4 | `RESIDUAL` | El punto está en su resistencia residual |

## El estado en el bucle (D2)

El solver integra en cada iteración desde la tensión y el estado **del principio del escalón** (Box
4.2 de de Souza Neto et al.), y solo el escalón que converge se queda con el estado que dio: una
iteración, un incremento partido o una fase que no converge no dejan marca. El estado del final de
cada fase es el del principio de la siguiente (`analysis.py`).

Cada punto lleva tantas variables como la ley del modelo que más guarde (`laws.state_width`); cada ley
lee sus primeras `n_state` y deja las demás como estaban. A la variante (`interface.py`) se le pasa el
estado como tercer argumento de `update` **solo si alguna ley del modelo guarda alguna**; un modelo
sin estado se resuelve exactamente como antes (comprobado bit a bit en la T1 de la spec 008,
`spec/features/008-leyes-plasticas/comprobaciones/huella_casos.py`). Una variante que no devuelve el
estado para una ley que lo guarda se rechaza por su nombre.

## Las leyes

| Ley | Módulo | Estado | Fuente | Desde |
|---|---|---|---|---|
| Elástica isótropa | `elastic.py` | 0 | Zienkiewicz y Taylor (2000), ecs. (4.15)–(4.16) y (5.12) | spec 001 |
| Mohr-Coulomb perfecto, deformación plana | `mohr_coulomb.py` | 0 | de Souza Neto et al. (2008), §8.2 | spec 001 |
| — en axisimetría | `mohr_coulomb.py` | 0 | de Souza Neto et al. (2008), SUMC (p. 311, líneas 57–65) | spec 008, T4 |
| — con corte a tracción (`tension`) | `mohr_coulomb.py` | 0 | Clausen (2007), §5.5, ecs. (5.25)–(5.29), tabla 5.4 | spec 008, T5 |
| — frágil, con residual (`residual_cohesion`, `residual_phi`, `residual_tension`) | `mohr_coulomb.py` | 1: la marca de rotura | Sin fuente del algoritmo (D5); lo valida el hueco frágil de Park y Kim (2006) | spec 008, T6 |
| Drucker-Prager perfecto, deformación plana, con tres ajustes a Mohr-Coulomb (`fit`) | `drucker_prager.py` | 0 | de Souza Neto et al. (2008), ecs. (6.121)–(6.124), (6.162)–(6.165), §8.3 y SUDP | spec 008, T11 |
| Hoek-Brown generalizado, deformación plana, con potencial (`mg`) | `hoek_brown.py` | 0 | Clausen (2007), cap. 6 | spec 008, T13 |
| — frágil, con residual (`residual_mb`, `residual_s`, `residual_a`) | `hoek_brown.py` | 1: la marca de rotura | La regla del Mohr-Coulomb (D5) | spec 008, T13 |

## La tabla de materiales

16 columnas (`interface.MATERIAL_WIDTH`): el tipo, E, ν y los parámetros de la ley, el resto a cero.

| Tipo | Ley | Columnas 3 en adelante |
|---|---|---|
| 0 | Elástica | — |
| 1 | Mohr-Coulomb | c, φ, ψ, si hay corte, σt, si hay residual, c_r, φ_r, σt_r |
| 2 | Drucker-Prager | c, φ, ψ, el ajuste (0 deformación plana, 1 exterior, 2 interior) |
| 3 | Hoek-Brown | σci, mb, s, a, mg, si hay residual, mb_r, s_r, a_r |

## Cómo se añade una ley

1. La referencia en Python, en su módulo: el `dataclass` congelado que hereda de
   `laws.LawParameters`, con su `n_state` y su `integrate`, cada ecuación con su fuente (autor, año,
   ecuación, página) en el docstring.
2. Su prueba en un punto de Gauss contra su fuente (regla 8): cada región del retorno contra las
   ecuaciones que debe cumplir, escritas aparte en el test; trayectorias de tensión conocidas; la
   tangente frente a la derivada numérica.
3. Su fila en la tabla de materiales (`interface.py`) y su variante en Rust, con la identidad a 1e-10
   (ADR-0001).
4. Su validación en `engine/model.py` (el dominio de la fuente, sin corregir nada en silencio, RF-7) y
   su línea en esta tabla.
