# OGR FEM2D v0.0.37

**Spec 011, parte G: el camino regularizado en el bucle de la fase** (D14, D17–D20, D23, D26). En
`main`.

## G1: el protocolo del estudio, escrito antes de medir (2026-12-07)

Lo pide D19: el estudio que fija los valores por defecto del camino regularizado, con su protocolo
escrito aquí antes de medir, como el de la spec 007 (T7). **Nada de lo que sigue se ha medido al
escribirlo.**

### El camino que se estudia (D14, D17, D18)

Una fase se resuelve como hasta ahora. Si no converge, agotadas sus particiones, y algún material
es de una ley que admite el término (Mohr-Coulomb sin caída frágil o Drucker-Prager) con ψ < φ, la
fase se resuelve otra vez desde su inicio por el camino regularizado:

1. **Cargar** con η̄ en cada uno de esos materiales, η̄ = κ · η̄_c con η̄_c = E (sin φ − sin ψ)² /
   (4 (1 − ν²)) (Vermeer y de Borst 1984, ec. 8.7; η̄ ≡ 4h, E4). Los demás materiales van sin
   término. Los escalones, la tolerancia, las iteraciones, las particiones y la búsqueda lineal son
   los de la fase.
2. **Relajar**: incrementos con la carga quieta, cada uno a la tolerancia de la fase.
3. **Cerrar**: se proyecta cada punto con las leyes sin viscosidad (una actualización con
   deformación nula). La fase converge cuando la **sobretensión relativa** es ≤ ε_r y el residuo del
   estado proyectado, con las leyes sin viscosidad, es ≤ la tolerancia de la fase. La sobretensión
   relativa es el mayor ‖σ − P(σ)‖∞ de los puntos entre el mayor ‖σ‖∞ de los puntos, con P la
   proyección.
4. **No converge** si se agotan N_r incrementos de relajación sin cerrar, o si la carga viscosa no
   converge con sus particiones. `reached` es el del camino normal.

Una fase en la que el camino no entra da los mismos bits que antes.

### Los casos

Todos con el motor de Rust y con los valores por defecto del motor (tolerancia 1e-7, 20 escalones,
50 iteraciones, 4 particiones, búsqueda lineal). Todos con ψ = 0.

| | Caso | Lo que se mide | Criterio |
|---|---|---|---|
| C1 | Anillo de 21 m, malla de 16 × 48 (`tests/_hole.py`) | u_r(a) en los nudos de la pared, frente a la solución exacta del anillo finito con la zona de arista (spec 001, D8) | El mayor error de un nudo, ≤ 2 % |
| C2 | Caso 002, 16 × 64 | Lo mismo, con la solución del caso | ≤ 2 % (la tolerancia del caso) |
| C3 | Caso 002, 8 × 32, **con el camino forzado** desde el inicio de la fase | La medida de la T7 de la 007: la mayor diferencia de u_r en un nudo de la pared entre 20 y 40 escalones | Sin criterio: se mide y se dice |
| C4 | Variante (b) del caso 008, la fase de 1.05 (2 + π) c, **con el camino forzado** | Si converge | **No converge** (de Souza Neto et al. 2008, ec. 7.178) |
| C5 | La geometría y la malla del caso 017 (variante a), con ψ = 0: una prueba del SSR a F = 1.05 · F_asociado | Si converge | **No converge**: el F no asociado no pasa del asociado en la misma malla (Radenkovic; Yu 2006, §4.5.5). F_asociado se toma por encima: el menor F que no converge en el intervalo del caso (+0.735 %, 1.22851), y la prueba va a 1.05 × 1.22851 = 1.2899 |

### Los candidatos y el orden

- κ ∈ {1.25, 2, 5};
- ε_r ∈ {1e-4, 1e-5, 1e-6};
- N_r ∈ {100, 300, 1000}.

Se barre un factor cada vez, con los otros dos en su valor más exigente: primero κ (con 1e-6 y
1000), después ε_r (con el κ elegido y 1000), después N_r (con los dos elegidos).

### Los criterios, en orden

1. C1 y C2 cumplen su 2 %.
2. Cierran: el residuo del estado proyectado, sin viscosidad, ≤ 1e-7.
3. C4 y C5 no convergen.
4. **κ**: de los que cumplen 1 a 3, el de menos iteraciones en total en C1 y C2.
5. **ε_r**: el mayor que cumple 1 a 3, entre 100, como la tolerancia de la 007 (D1).
6. **N_r**: el menor del barrido con el que C1 y C2 cumplen 1 y 2.

Si ningún candidato cumple, no se elige: se reporta (regla 6).

### Lo que se mide además, sin criterio (D19, corregida el 2026-12-07)

- **El desvío de la E4 con cada κ**: en un punto, la distancia entre el final de la relajación y el
  retorno sin viscosidad, frente a la corrección plástica (la nube de la E4); en C1 y C2, cuántos
  puntos cambian de región durante la relajación.
- **El coste**: iteraciones y tiempo, frente a un cálculo que converge sin el camino (el anillo con
  ψ = φ).
- **El agua no entra en el estudio**: la comprueba una identidad en la G4.

## G2: el camino en `solve_stage` (2026-12-07)

`engine/reference/solver.py`. El bucle de los escalones pasa a una función interna (`march`), que
trabaja con las leyes de `laws_now` sin cambiar la aritmética. Después, el camino regularizado, como
dice el protocolo de la G1:
- **`Regularized(kappa, relax_tolerance, max_relaxations, force=False)`**, y su `viscosity(ley)`:
  κ · 4 h_c, o 0 si la ley no lo admite;
- **`solve_stage(…, regularized=None)`**: sin el argumento, todo como antes (D23);
- **`StageResult.regularized`**, un `RegularizedRun`: κ, los η̄ de la fase, las iteraciones de la
  carga viscosa, los incrementos de relajación, la sobretensión final, el residuo del cierre, y
  dónde y por qué se paró el camino normal, con sus incrementos;
- los incrementos de relajación van en la lista de la fase con estado `relaxed`, y no cuentan como
  escalones.

`Stage.regularized` (`engine/model.py`), con su validación, y el análisis lo pasa al solver. **Por
defecto es `None`**: el programa no cambia hasta que la G3 fije los valores.

**Lo que se encontró al programarlo (regla 6): la búsqueda lineal no vale en la relajación.** El
primer intento falló en el primer incremento de relajación, con «the bound of the step length
reached twice». El motivo es que, con la carga quieta, el residuo al empezar el incremento es el
redondeo de un estado convergido. La pendiente s₀ de Crisfield (§9.2), contra la que se mide cada
paso, es entonces casi nula, y sus cocientes no significan nada. La relajación va con Newton sin
búsqueda lineal, como la del prototipo de la 007. La carga viscosa la conserva (D18).

**Prueba de desarrollo, no del estudio**, con κ = 1.25, ε_r = 1e-6, N_r = 1000 y los valores por
defecto del motor (Rust):
- el anillo de 21 m en 16 × 48 con ψ = 0 se para en 0.9625 por el camino normal;
- por el regularizado converge en 3.9 s: 46 iteraciones de carga, 39 incrementos de relajación,
  y un residuo de cierre de 9.3e-8;
- el error de u_r(a) es +0.116 % de media y 0.199 % en el peor nudo. El prototipo de la 007 daba
  +0.110 % y 0.190 % con 0.2 G.

**El error, cuando el camino falla**: si la carga viscosa no converge, o se agotan los incrementos
de relajación, se lanza **el error del camino normal tal como era**, con `reached` y los
incrementos, y su atributo `regularized` dice por qué falló el otro. Así el análisis y el SSR siguen
igual. El camino forzado lanza el suyo, `RegularizedPathError`, que `STAGE_FAILURES` recoge en
el SSR y en el cálculo.

**El test**: `tests/test_regularized_path_v0037.py`, 13 tests.
- Una fase que converge da los mismos bits con el camino que sin él.
- El anillo fino converge por el camino, y lo que dice es coherente: dónde se paró, el η̄, la
  relajación como incrementos.
- El estado está en equilibrio con las leyes sin viscosidad (el residuo, recalculado en el test) y
  es admisible.
- Cuando falla, el error normal con su porqué; forzado, el suyo.
- Forzado donde no puede (flujo asociado, caída frágil), rechazado por su nombre.
- El progreso y la parada, también durante la relajación.
- El η̄ de cada ley.

Mutaciones, 5 de 6 cazadas: el cierre sin el residuo; la relajación sin límite; la proyección con
las leyes viscosas; el resultado sin proyectar; la búsqueda lineal en la relajación. Sobrevive «el
camino también con ψ = φ», que es **equivalente**: con ψ = φ la fórmula de η̄ ya da 0.
