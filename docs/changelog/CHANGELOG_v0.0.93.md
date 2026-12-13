# OGR FEM2D v0.0.93

**Spec 022, parte F1 (T13 a T15): la ley de Duncan y Chang (1970) en el motor.** La propietaria
dejó las fuentes el 2026-12-13 (Duncan y Chang 1970; Duncan et al. 1980) y decidió lo que no dicen
(D24, D26, D27 y los casos). Sin tocar `rust/`: la ley es de la referencia en Python, y la variante
de Rust, ante una fila de tipo 6, integra la fase con ella (como la curva potencial y la
anisótropa).

## Lo nuevo

- **La ley** (D22–D27): `engine/reference/duncan_chang.py`, `DuncanChang(k, kur, n, rf, cohesion,
  phi, pa, failure_modulus, poisson, kb, m, bulk)`. Et = (1 − Rf S)² K pa (σ3/pa)^n en carga
  primaria (ecs. 5, 6, 12), Eur = Kur pa (σ3/pa)^n en descarga y recarga (ec. 13), con **σ1 y σ3
  las mayor y menor de las tres principales en compresión positiva** (en deformación plana entra
  σz); ν constante (pág. 1642) o el módulo volumétrico B = Kb pa (σ3/pa)^m de Duncan et al. (1980,
  ec. 10) entre E/3 y 17 E (pág. 18); **E_f** tras la rotura (S ≥ 1, pág. 1643) y con σ3 ≤ 0, y
  ningún módulo por debajo de él (decisiones de la propietaria). Un estado: qmax.
- **El criterio de carga y descarga** (D23): el de la fuente, «smaller than the maximum value to
  which the specimen had previously been subjected» (págs. 1644–1645): Eur mientras el desviador
  queda por debajo del mayor anterior, que cuenta la tensión inicial.
- **El escalón** (D25): el módulo de las tensiones medias del incremento (pág. 1642), resuelto
  exacto (punto medio, Newton local y punto fijo de respaldo); **los saltos del módulo se parten
  donde se alcanzan** (la recarga en qmax y la carga primaria en S = 1, por falsa posición de
  Illinois); otro escalón sin media se parte por mitades. La tangente consistente es la derivada
  del escalón, con las partes y la derivada de la fracción donde se parte (función implícita).
- **El motor** (D30): el tipo 6 en la tabla y en `PYTHON_ONLY`; con una ley cuya tangente sin
  incremento cambia con la tensión, la primera corrección de cada escalón factoriza la tangente de
  la variante (como la fase acoplada de la 019) y no la rigidez de E y ν. La regla `duncan_chang`
  (D29): ni elementos infinitos, ni acoplamiento al agua, ni valores por punto.
- **El banco**: el Newton del punto parte por la mitad una corrección que no baja el residuo (el
  pliegue de Duncan-Chang entre la carga primaria y la descarga hacía ciclar el Newton entero). Con ello, un tramo de Mohr-Coulomb más allá de su resistencia acaba en una arista con σθ ≠ σr, que la probeta no puede tener: el banco lo rechaza igual, con su frase (que ahora nombra la resistencia).

## Lo encontrado

- **Las fichas `VER-STR-29`, `-14` y `-15` son las figs. 15–16, 18 y 19 de Duncan y Chang (1970)**:
  los 294.3 kPa son sus 3 kg/cm², la tabla de la arena es su tabla 1 (con ν = 0.32 donde ellos usan
  0.3), y las zapatas de «Tomlinson» son su zapata modelo en arena y su zapata en arcilla. **pa es
  1 atm**: con K = 47, su Ei = 50 t/ft².
- **La ley de la fuente tiene dos saltos del módulo**: de Eur a Et al pasar la recarga por qmax, y
  de (1 − Rf)² Ei a E_f en S = 1. Un escalón que los cruza entero con un solo módulo comete un error
  de primer orden (medido: con 200 y 400 escalones por tramo, F′ del caso 062 pasaba de 0.6346 a
  0.6394 %), y la media del escalón puede no existir (el Newton local no converge). Partidos donde
  se alcanzan, el esquema vuelve al segundo orden (0.6377 % con 200 y con 400).
- **La tangente en el triaxial**: con σr = σθ el máximo de las principales no es derivable; la
  media de los gradientes de las iguales da la derivada a lo largo de los caminos que las mantienen
  iguales y la de las diferencias centradas.
- **Los límites de B dan νt = 1/2 − 1/102 = 0.4902** en el superior, el «0.49» de la fuente.

## Comprobado

- `tests/test_duncan_chang_engine_v0093.py` (19): la hipérbola (4) en el límite (1e-5) y el orden
  del esquema (cociente 4); Eur arriba y abajo; la recarga que sigue la hipérbola; la parte del cruce
  sea cual sea el número de escalones; la tensión inicial como «previously subjected»; ν constante,
  el volumétrico en una compresión isótropa (∫ dp/B a 1e-5) y sus límites; E_f tras la rotura y sin
  confinamiento; la tangente contra diferencias (también a través de las partes); el punto y la
  probeta (T6, Q8, Q4) iguales a 1e-8; Rust delega; las reglas; la regla 7 con cada parámetro.
