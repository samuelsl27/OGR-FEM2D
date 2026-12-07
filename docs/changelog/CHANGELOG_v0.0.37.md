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
