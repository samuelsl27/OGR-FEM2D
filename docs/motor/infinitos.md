# Los elementos infinitos en el motor

Spec 016, D1–D3 (`spec/completed/016-interfaz-estructural-y-contornos-infinitos/`). El código de
referencia, `ogr_fem2d/engine/reference/infinite.py`; lo usan todas las variantes (D17). Tracción
positiva; por metro fuera del plano; **solo en deformación plana**.

## El elemento

Fuente: Zienkiewicz, O. C. y Taylor, R. L. (2000), *The Finite Element Method*, 5.ª ed., vol. 1,
§9.13, págs. 229–235, leídas sobre la página.

- El decaimiento que se busca, C₁/r + C₂/r² + … desde el **polo** C (9.50).
- La transformación de una recta C–P–Q (9.51a, 9.56): ξ = −1 en P, el punto medio de C y Q; ξ = 0
  en Q; ξ = 1 en el infinito. Con r desde C (9.53), ξ = 1 − (x_Q − x_C)/r (9.55): **un campo lineal
  en ξ es el término 1/r**.
- En dos dimensiones, el producto con las funciones «estándar» del lado en η, lineales (Fig. 9.18,
  ec. 9.57) o cuadráticas (Fig. 9.19). **Errata** de (9.57): falta el «+» del primer corchete y el
  coeficiente de x_Q1 es (1 + ξ/(1 − ξ)); manda (9.56).

Con los nudos P_a del lado (dos; tres con T6, el intermedio en η = 0; **el dominio a la izquierda**
del primero al segundo) y x_Q = 2x_P − x_C:

    x(ξ, η) = C + 2 (P(η) − C) / (1 − ξ),   P(η) = Σ N_a(η) P_a
    u(ξ, η) = Σ M_a u_a,   M_a = N_a(η) (1 − ξ)/2

u vale u_a en el nudo, cero en el infinito y decae como 1/r por cada recta desde C. La rigidez, la
de cualquier elemento isoparamétrico con ese jacobiano («only the transformation jacobian matrix
differs from standard forms», pág. 232): K = ∫∫ Bᵀ D B det J dξ dη, con la D de deformación plana
de la E y la ν del triángulo del lado en la fase. det J = 4 [(P − C) × P′] / (1 − ξ)³: **positivo
si el polo está del lado del dominio** («ve el polo por dentro»); si no, error (`infinite`). Con un
lado recto el integrando es un polinomio, de grado 1 en ξ y 2 (dos nudos) o 4 (tres) en η: **Gauss
2 × 3 es exacto** (el test lo compara con una cuadratura adaptativa de SciPy).

La matriz es definida positiva: ningún movimiento del lado es gratis (el campo decae). Una pieza
con un elemento infinito está sujeta por él.

## Lo que sostiene (D3)

El dominio infinito sostiene lo que sostenía el contorno fijo. En el inicio de la primera fase,
el desequilibrio del estado inicial (todos los elementos, sus tensiones iniciales, los materiales
de la primera fase, el peso y el agua, sin las cargas de la fase), **R₀ = f_ext − f_int**, es la
fuerza con que empieza el grupo infinito en sus grados (cada grado, al primer elemento que lo
tiene; `analysis.initial_balance` e `initial_infinite_states`); su rigidez actúa sobre los
desplazamientos desde ahí: f = f₀ + K Δu. Sin carga, nada se mueve (la identidad del test).

**El aviso** (pág. 233: en elasticidad plana, una carga no autoequilibrada da desplazamientos
infinitos en todas partes, y el cálculo no lo ve): en cada fase, la resultante en x y en y de la
carga total menos la de R₀; si pasa de 10⁻⁶ veces la suma de sus valores absolutos y **ningún nudo
está sujeto en esa dirección**, la fase lo dice (`StageOutcome.unbounded`). Una excavación en un
campo constante no lo da; una excavación con peso, sí (el peso de lo excavado), salvo con la base
sujeta.

## En las fases

Siempre están, en todas las fases; el triángulo de un elemento infinito debe estar activo en todas
(`infinite_inactive`). Su E y su ν, las del material de su triángulo en cada fase. En el SSR, sin
reducir (D10): son elásticos.

## Lo que queda fuera

El término 1/r², 1/r³ (orden superior en ξ; Zienkiewicz, Emson y Bettess 1983, sin conseguir) y la
axisimetría.
