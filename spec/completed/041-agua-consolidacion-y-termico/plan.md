# Plan — Spec 041, agua, consolidación y térmico

> **Reescrito el 2027-01-01** sobre la v0.0.208, con las decisiones de «Revisión del 2027-01-01» de `spec.md`. El qué y
> el porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos.

Z&T es Zienkiewicz y Taylor (2000), vol. 1; DA11, Dall'Amico, Endrizzi, Gruber y Rigon (2011). Convenio del motor:
tracción positiva, p positiva en compresión, σ = σ′ − p m (regla 10; 010, D1).

## Formulación

### El embalse exacto (D2)

Con N las funciones de forma del lado (2 o 3 nudos) y (x(s), y(s)) su geometría, s ∈ [0, 1]:

    p(s) = γw max(0, y_w(x(s)) − y(s)),    f_a = ∫ N_a(s) (−p n) |J(s)| ds    (× 2π x(s) en axisimetría)

y_w(x) es lineal entre los puntos de la superficie libre. El lado se parte donde x(s) pasa por uno de ellos y donde
y_w(x(s)) = y(s): raíces de un polinomio de grado 2 como mucho. En cada tramo el integrando es un polinomio, de grado
7 como mucho en axisimetría, y Gauss-Legendre con 10 puntos es exacto. El mismo corte sirve para los lados de un
elemento que corta una junta XFEM.

### El agua de la grieta (D3)

`TensionCrackProperties(mode=USE_WATER_TABLE | USE_PIEZOMETRIC, piezo_id=…)` y `water_level_at(x, top, bottom,
water_table=…, piezos=…)`, del núcleo, con un objeto que lleva `.polyline`. Antes, `model/cracks.py` comprueba que la
superficie cubre la x de cada punto de la zona: el núcleo daría la grieta seca sin decirlo.

### mv de la elasticidad (D5)

    Eoed = E (1 − ν) / ((1 + ν)(1 − 2ν)),    Ss = γw (1/Eoed + n/Kw)        (sin Kw, n/Kw = 0)

En una dimensión con la tensión total constante, Biot (Z&T 19.77, 1/M = n/Kw) queda en Ss ∂h/∂t = k ∂²h/∂z²: el
transitorio de la 018 con ese Ss.

### El exceso inicial (D6)

El solver parte de las fuerzas internas de su comienzo, ∫Bᵀσ′ dV − Q pₑ₀, y lleva hasta las cargas de la fase lo que
falte. Si q = pₑ₀ (Terzaghi) no falta nada y solo hay disipación. Los nudos drenados van a cero en el primer paso, como
tras un instante.

### U (D7)

    U = 1 − ∫pₑ dV / ∫pₑ(t₀) dV

con la regla del elemento sobre los acoplados. La referencia, `terzaghi.degree`.

### S ∂pₛ/∂t (D8)

La continuidad de Z&T (19.77) es de la presión total p = pₛ + pₑ. En un paso que es la parte a de la fase:

    filas de p:  −[Qᵀ Δu + S Δpₑ + a ∫N_p S (pₛ,ₖ − pₛ,ₖ₋₁) dV + Δt H (pₑ,ₙ + θ Δpₑ)] = 0

pₛ no da flujo: es un campo permanente (019, D2).

### La temperatura lineal en un tramo (D9)

    T_n = (1 − λ) T_a + λ T_b,   λ = ℓ(n)/L,   multiplicada por f(t) si la hay

con ℓ la longitud recorrida sobre los segmentos del tramo.

### El agua que se hiela (D10)

    θ₀ = media de θ(ψ) en los subtriángulos del flujo del elemento, o el dado
    ψ_w0 = −θ⁻¹(θ₀)  (0 si θ₀ = θs)
    T* = T_m + g T_m ψ_w0 / L          (DA11, 17)
    ψ(T) = ψ_w0 + L (T − T*)/(g T*)    para T < T*  (DA11, 19 y 21)
    f(T) = θ(ψ(T))/θ₀,   df/dT = (dθ/dψ) L/(g T*)/θ₀

T en kelvin dentro, T_m = 273,15 K, g = γw/ρw. La capacidad aparente tiene su máximo donde lo tiene dθ/dψ: en αh =
((n − 1)/(m n + 1))^(1/n), o en T* si ψ_w0 ya está más allá.

### El transitorio sin retención y desde un nivel (D17, D18)

D17: θ(ψ) = constante en el núcleo; W(P) = Ss P. D18: h₀ = y_nf(x) en cada nudo del flujo, como `initial_head`.

## Módulos

| Parte | Archivos |
|---|---|
| A | `engine/model.py` (`EdgeLoad.water`), `engine/reference/loads.py`, `engine/analysis.py`, `model/water.py`, `model/cracks.py`, `model/model.py`, `model/import_slip2d.py`, `gui/dialogs/complements.py` |
| B | `engine/reference/coupling.py`, `engine/reference/solver.py`, `engine/analysis.py`, `engine/model.py` (`Stage.initial_excess`), `model/model.py`, `model/flow.py`, `model/translate.py`, `model/stages.py`, `results/`, `gui/` |
| C | `engine/reference/freezing.py`, `engine/reference/thermal.py`, `model/thermal.py`, `model/model.py`, `gui/dialogs/thermal.py` |
| E | `model/flow.py`, `model/model.py`, `gui/dialogs/flow.py`, `validacion/casos/099-…` |
| Todas | `model/ogr_file.py` (versión 36), `model/fingerprint.py`, `model/edit.py`, `api/ops/`, `gui/i18n/`, `docs/` |

`rust/` no cambia, ni se pide nada al núcleo (D14).

## El orden

El modelo, el archivo 36 y la huella van juntos, con todos los campos nuevos, para no subir la versión del archivo
cuatro veces. Después A, B, C y E, cada una con sus tests, sus textos y su changelog. Las partes pueden compartir la
corrida de la suite y el commit, como en la 040.

## Riesgos

- **D10 en vector**: los materiales de hoy (un θ por material) tienen que dar los mismos bits.
- **D8 en un instante** cambia modelos con Kw finito y una pₛ que cambia; ninguno en el repositorio.
- **El archivo 36**: los modelos de los casos se releen; un campo nuevo en su valor por defecto no cambia la huella.
