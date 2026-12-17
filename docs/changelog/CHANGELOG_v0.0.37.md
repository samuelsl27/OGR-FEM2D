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

## G3: el estudio y los valores por defecto (2026-12-07)

`spec/completed/011-rendimiento-bucle-global/comprobaciones/estudio_regularizado.py` y su salida,
`estudio_regularizado.jsonl` (una línea por corrida). Todo con Rust, los valores por defecto del
motor y ψ = 0, con el equipo sin otra carga.

**Dos anomalías del protocolo (regla 6), antes de decidir:**
1. **La C4 no se puede hacer.** La variante (b) del 008 es Tresca (φ = ψ = 0), y la fórmula de
   D17 da η̄ = κ·4h_c = 0, porque sin φ − sin ψ = 0. No hay término viscoso que forzar, y el camino
   forzado se rechaza por su nombre. Se propone **C4'**: la geometría y la malla de la variante (b)
   del 008, el material del caso 009 (E = 10 000 MPa, ν = 0.48, c = 0.49 MPa, φ = 20°) con ψ = 0,
   y una fase de 1.10 N_c c (el N_c del caso 009; Davis y Selvadurai 2002, ec. 5.33). No debe
   converger, por Radenkovic (Yu 2006, §4.5.5).
2. **Una primera corrida de la C5 no ponía ψ = 0.** Era un defecto del script: los materiales del
   modelo del motor envuelven su ley. Se descartó y se repitió; el script ahora lo comprueba.

### El barrido de κ (ε_r = 1e-6, N_r = 1000)

| κ | C1: peor nudo, media | C2: peor nudo, media | Iteraciones C1 + C2 | Relajaciones C1, C2 | C3: 20 frente a 40 escalones | C5 | Desvío E4 en un punto: p90, máx. | Puntos que cambian de región al relajar, C1 y C2 |
|---|---|---|---|---|---|---|---|---|
| 1.25 | 0.199 %, +0.116 % | 0.409 %, +0.308 % | 187 + 327 = **514** | 39, 87 | 0.10 % | no converge | 6 %, 20 % | 181 de 4608, 226 de 6144 |
| 2 | 0.178 %, +0.098 % | 0.484 %, +0.329 % | 251 + 446 = 697 | 66, 138 | 0.14 % | no converge | 9 %, 27 % | 205, 260 |
| 5 | 0.195 %, +0.108 % | 0.450 %, +0.302 % | 547 + 1077 = 1624 | 177, 365 | 0.11 % | no converge | 14 %, 41 % | 208, 264 |

- **Los criterios 1 a 3 se cumplen con los tres κ.** El camino normal se para en 0.9625 (C1) y en
  0.859 (C2), y el regularizado llega en tolerancia con un residuo de cierre de 9.3e-8 y 9.4e-8.
- **κ = 1.25**: es el de menos iteraciones (criterio 4), y también el de menor desvío de la E4.
- **C3**: con el camino forzado, el 002 de 8 × 32 se mueve un 0.10 % entre 20 y 40 escalones. Sin el
  camino, la T7 de la 007 daba 1.0 %.
- **C5 no converge, pero por un rechazo**: la carga viscosa llega a 1, y el primer incremento de
  relajación falla porque un punto pide un retorno viscoso sin fuente (el hallazgo de la E1). Cumple
  el criterio, aunque no muestra la relajación estancada.
- **C4'** (κ = 1.25, N_r = 100), propuesta: el camino normal se para en 0.41 de la fase. El
  regularizado carga hasta el final, y la relajación se estanca con la sobretensión fija en 4.9e-2
  hasta agotar los 100 incrementos. **No converge**, y la tendencia muestra un colapso de verdad.

### ε_r y N_r (κ = 1.25)

- **ε_r = 1e-4, 1e-5 y 1e-6 dan lo mismo, bit a bit**, en C1, C2 y C5. Lo que cierra es el residuo
  (≤ 1e-7), y cuando se cumple la sobretensión ya está en 4e-8. Por la regla 5 del protocolo sería
  1e-4 / 100 = 1e-6, pero **el ajuste no mueve el número en ningún caso (regla 7)**.
- **N_r = 100, 300 y 1000 dan lo mismo** en C1 y C2, que relajan en 39 y 87 incrementos. Por la
  regla 6 sale **100**, con poco margen: C2 usa 87.

### El coste

Frente al mismo cálculo con ψ = φ, que converge sin el camino (53 y 50 iteraciones, 1.0 y 1.3 s):
- C1: 3.8 s, unas 3.8 veces;
- C2: 6.8 s, unas 5 veces.

Cada tiempo incluye el intento del camino normal. El prototipo de la 007 daba de 2.5 a 9 veces.

### Lo que se midió después, cerca del colapso

El modelo del 017 con ψ = 0, con pruebas del SSR de F = 1.10 a 1.26 (κ = 1.25, 1000 relajaciones):

| F | Resultado |
|---|---|
| 1.10 a 1.22 | convergen por el camino normal, en 0.7 a 1.4 s |
| 1.24 y 1.26 | no convergen: el camino normal se para en 0.97 y 0.94, y el regularizado agota sus 1000 relajaciones con la sobretensión **constante**, en 1.48e-2 y 2.81e-2 (27 s cada una) |

Es lo que pide Radenkovic: el F asociado de esa malla está entre 1.2266 y 1.2285.

### Las decisiones (encargadas por la propietaria: «razona … a partir de la documentación … y hazlo para cerrar G3»)

- **C4' sustituye a C4.** RF-11 necesita un material no asociado por encima del colapso, y para el
  Tresca del 008 η̄ = 0. Radenkovic (Yu 2006, §4.5.5) acota la carga no asociada por la asociada,
  y el margen del 10 % sobre N_c c pasa de sobra el error de discretización del caso 009 (+1.47 %).
  Medida: no converge, con la relajación estancada.
- **κ = 1.25**, por la regla 4 del protocolo: el de menos iteraciones. Es también el que menos se
  aparta del retorno sin viscosidad (el desvío de la E4 tiende a cero con η̄ → 0; de Souza Neto
  2008, Remark 11.4), y el más cercano al umbral de elipticidad (κ ≥ 1).
- **ε_r, fuera.** No movía el número (regla 7). El estado que se da es el proyectado, y su residuo
  sin viscosidad se comprueba: con eso está en equilibrio y es admisible, sea cual sea la
  sobretensión antes de proyectar. Griffiths y Lane (1999) tampoco tienen una tolerancia de
  sobretensión: su fallo es no converger en un número de iteraciones. La sobretensión se sigue
  diciendo en el resultado. D18, corregida.
- **N_r = 1000**, y no el 100 de la regla 6 del protocolo. Es el tope de Griffiths y Lane (1999,
  pág. 391). Su tabla 2 muestra que «the algorithm has to work harder to achieve convergence as the
  'true' FOS is approached», y los casos C1 y C2 del protocolo están lejos del colapso. Un tope corto
  declararía rotas fases que solo tardan, y daría factores bajos, que es justo el defecto que
  esta parte corrige. El coste solo lo pagan las fases por encima del colapso: 27 s en la malla del
  017, frente a 17 s con 100 en C4'. Las de debajo convergen igual con 100, 300 o 1000.

**En el código**:
- `Regularized(kappa=1.25, max_relaxations=1000, force=False)`, sin la tolerancia;
- **`Stage.regularized` encendido por defecto** (D14), así que el programa toma el camino en las
  fases que no convergen.

**Los tests** (4 más en `test_regularized_path_v0037.py`):
- los valores del estudio;
- el camino mueve el número: sin él el anillo fino se para, con él converge;
- κ lo mueve: 1.25 frente a 2;
- los incrementos de relajación lo mueven: con uno menos de los que necesita, no converge.

Mutaciones, 4 de 4 cazadas: la fase sin el camino por defecto; κ = 2 por defecto; 100 relajaciones
por defecto; κ sin usar.

`docs/motor/convergencia.md`: el camino, sus valores con su origen, y el RF-8, que ya converge.

## G4: los casos y las identidades (2026-12-07)

**RF-10**, en `tests/test_nonassociated_v0016.py`, **cambiado a propósito** (D23). El hallazgo de la
007 se queda, dicho como lo que es: el camino normal, `solve_stage` sin `regularized`, sigue
parándose en las dos mallas. Y se añade el remedio: con el camino de la fase del motor (encendido
por defecto), las dos convergen dentro del 2 % de su caso, con la medida del caso (el mayor error de
u_r en un nudo de la pared):
- el anillo de 21 m en 16 × 48;
- el 002 de 16 × 64.

Van como tests de la suite, de 4 y 7 s. No van en el banco, que es para casos de validación: RF-10
no es un caso (D20: sin tocar el `esperado.json` del 002).

**RF-11 y el agua**, en `tests/test_regularized_cases_v0037.py` (nuevo, 3 tests):
- **C4'**: la zapata flexible de la variante (b) del 008, con el material del 009 y ψ = 0, a 1.10
  N_c c. No converge, y la relajación se queda con la sobretensión constante: es un colapso, no una
  relajación lenta. El test usa 100 relajaciones, porque el estudio vio la sobretensión constante
  desde las primeras.
- **El modelo del 017 con ψ = 0**: la prueba del SSR a 1.20 converge; la de 1.24, por encima del F
  asociado de la malla, no, y su sobretensión queda constante (Radenkovic; Yu 2006, §4.5.5).
- **Con agua**: el modelo del caso 023 (Arai y Tagyo, ej. 3, con su nivel freático) y ψ = 0.
  - Las pruebas del SSR a F = 0.9, 1.0 y 1.05 se paran por el camino normal (en 0.78, 0.77 y 0.73)
    y convergen por el regularizado, con 17 relajaciones.
  - El test, con F = 1.0, comprueba que el estado está en equilibrio en **totales**: f_int(σ′) = f_ext
    + f_int(p m) en los grados libres, con las fuerzas del propio análisis (`stage_load`, que lleva
    la del agua).
  - También que es admisible en **efectivas** y que lleva las presiones de la fase.
  - Es la comprobación de que el camino no rompe nada con agua: solo cambia el retorno de σ′, y la
    presión es carga fija de la fase.

**`StageOutcome.regularized`**: el análisis pasa con cada fase el `RegularizedRun` del solver, para
el resultado de la parte H.

**Lo que faltaba de la G3, encontrado al repasar: Drucker-Prager.** D17 pedía comprobar con el tensor
acústico que, para Drucker-Prager, la fórmula de Mohr-Coulomb con los c, φ y ψ a los que se ajusta
el cono también lo hace elíptico. El estudio solo usó Mohr-Coulomb. Medido aquí (Sabet y de Borst
2019, ec. 10), en puntos del cono a siete ángulos de Lode con p = −10 MPa:

| Ajuste | φ = 20°, ψ = 0 | φ = 30°, ψ = 0 | φ = 40°, ψ = 0 | φ = 30°, ψ = 10° |
|---|---|---|---|---|
| Deformación plana | 0.15 | 0.15 | 0.14 | 0 |
| Cono exterior | 0.27 | 0.31 | 0.42 | 0 |
| Cono interior | 0.17 | 0.16 | 0.15 | 0 |

Cada valor es el κ que necesita la tangente viscosa para no tener ninguna dirección con det Q < 0,
en el peor ángulo de Lode. **Con el κ = 1.25 por defecto sobra en todos.** Con ψ = 10° el cono ya
es elíptico sin viscosidad en esos puntos. Es un muestreo, no una demostración.

El test (`TestDruckerPragerWithTheDefault` en `test_regularized_path_v0037.py`): con los tres
ajustes, φ = 30° y ψ = 0, la tangente sin viscosidad tiene una dirección con det Q < 0, y la del
valor por defecto ninguna. Mutaciones, 2 de 2 cazadas: la tangente de DP sin el término; η̄ a la
décima parte.

**RF-12, el banco entero** con el camino encendido por defecto: **13 de 13 casos cumplen** (4
procesos, 2335 s). Todos dan lo mismo, en todas las cifras que imprime el banco, que lo anotado
antes:

| Casos | Lo que dan | Anotado en |
|---|---|---|
| Zapatas 009 (MC y DP), 010, 013, 014 y 015 | P_lim con +1.471 / +1.470 %, +2.074 %, +1.884 %, +1.182 % y +1.287 % | v0.0.18, v0.0.19, v0.0.25 |
| SSR 016 y 017 | [1.00586, 1.00781] y [0.804688, 0.806641]; [1.22656, 1.22852] y [1.11719, 1.11914] | v0.0.30 |
| SSR 018 a 021 | [1.45117, 1.45312], [1.39062, 1.39258], [0.986328, 0.988281] y [1.40625, 1.4082] | v0.0.30 |
| SSR 022 y 023 | [1.59375, 1.5957] (las dos variantes) y [1.11914, 1.12109] | v0.0.34 |

Es lo que tiene que pasar, y por construcción: todos sus materiales son asociados o Tresca, η̄ = 0,
y el camino no entra en ninguna fase ni en ninguna prueba, tampoco en las que no convergen. La suite,
con sus casos 001 a 008, 011 y 012, en la misma condición.

**Mutaciones de la G4**, 4 de 4 cazadas: la fase del motor sin el camino; su resultado sin
proyectar; el cierre sin su residuo; el resultado del análisis sin el `RegularizedRun`.

## G5: el diagnóstico de la meseta con flujo asociado (2026-12-07; D26, sin código)

`spec/completed/011-rendimiento-bucle-global/comprobaciones/diagnostico_meseta.py` y sus salidas,
`meseta_*.txt`. Las zapatas en faja con mallas finas no llegaban a su última fase. Los estudios de
malla de la 008 (v0.0.18 y v0.0.25) usaban sus propios ajustes: 1e-10, 25 iteraciones y 8
particiones. Aquí van con los del programa: 1e-7, 20 escalones, 50 iteraciones, búsqueda lineal y 4
particiones; y con 8 las que no llegan.

| Caso y malla | Con los ajustes de los estudios | Programa, 4 particiones | Programa, 8 particiones |
|---|---|---|---|
| 009 (c–φ, rígida), h0 = 0.125 m, 7696 T6 | no converge en 12 δe | llega a 48 δe, con P = 1.00697 N_c c (+0.697 %) y la meseta plana (0.002 % de 32 a 48 δe); falla en 64 δe | lo mismo; falla en 64 δe, a 0.65 de la fase |
| 013 (Tresca), h = 0.25 m, 2940 T6 | no converge en 24 δ | falla en 24 δ, a 0.70 de la fase | **llega**: P_lim **+1.096 %**, meseta 0.0006 % |
| 013, h = 0.125 m, 11488 T6 | no converge en 6 δ | falla en 6 δ, a 0.20 | falla en 6 δ, a 0.40 |
| 014 (c–φ), h = 0.125 m, 11488 T6 | no converge en 6 δ | **llega**: P_lim **+0.425 %**, meseta 0.0001 % | — |

Todas las que fallan lo hacen por `LineSearchError` («the bound of the step length reached
twice»), con la curva ya en su meseta.

**Lo que se concluye:**
- **Buena parte del hallazgo era de ajustes, no del solver.** Con los del programa:
  - la zapata c–φ fina del 014 llega al final;
  - la del 009 llega hasta la penúltima fase con la meseta ya hecha.

  Es lo que la v0.0.16 había visto en el 008: con 50 iteraciones, su malla de 0.125 m llegaba.
- **Lo que queda es de Tresca en la malla más fina** (013 con 0.125 m), y de la última fase del
  009, muy por encima del colapso (64 δe). Es asociado (det Q ≥ 0): RF-12 deja fuera el camino
  regularizado, y no hay remedio con fuente. La rigidez añadida de Clausen (2007, cap. 8) «requires
  further work». **Queda como hallazgo** en `docs/motor/convergencia.md`, para una spec propia si
  aparece una fuente.
- **Para el caso 013** (cambiar la malla de un caso es cambiar el caso, regla 9: lo decide la
  propietaria). Su malla de 0.5 m cumple con poco margen: +1.884 % frente al 2 %. La de 0.25 m
  llega, con +1.096 %, pero con los ajustes del programa y 8 particiones; el caso usa 1e-10 y 25
  iteraciones. **No se toca el caso**: se anota como opción.

Ninguno de estos casos toma el camino regularizado (son asociados), y los números con 4 particiones
de las fases que sí convergen son los mismos que con 8.
