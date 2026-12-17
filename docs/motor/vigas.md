# Las vigas de los revestimientos en el motor

> Spec 013 (D1–D3, D5–D11, D13; v0.0.45). Las decisiones, con su porqué, en
> `spec/completed/013-revestimientos/spec.md`; los campos, en `entrada.md`. Código:
> `ogr_fem2d/engine/reference/beam.py` (la referencia, que usan todas las variantes, D11) y
> `engine/analysis.py`. Tests: `tests/test_beams_engine_v0045.py`, `tests/test_beams_stages_v0045.py`.

Cr91 es Crisfield (1991), vol. 1, cap. 7; dSN, de Souza Neto, Perić y Owen (2008); SE80, Schwartz y
Einstein (1980); Z&T, Zienkiewicz y Taylor (2000), vol. 1. Pequeños desplazamientos: las matrices B
son las de la geometría inicial y no hay rigidez geométrica. Tracción positiva (regla 10).

## Grados de libertad (D3)

El sistema de una fase tiene 2 grados por nudo (u, v) y, después, **uno por giro** (θ, antihorario).
Cada viga da sus nudos y el índice del giro de cada uno: dos vigas con el mismo índice en un nudo
tienen allí el mismo giro (unión rígida); con índices distintos, una **rótula** (M = 0 a cada lado).
Los grados de una viga, en su orden: (u₁, v₁, θ₁, u₂, v₂, θ₂[, u₃, v₃, θ₃]); una de tres nudos los
tiene primero, intermedio y último (el orden del lado de un T6).

## El convenio (D2)

En un punto de la viga, **e** es la tangente (del primer nudo al último), **n = (−e_y, e_x)** (a su
izquierda), s la longitud desde el primer nudo. Deformaciones generalizadas: el axil ε₀, la
curvatura χ = dθ/ds y el cortante γ. Una fibra a distancia y según n se alarga ε₀ − y χ.

| Esfuerzo | Definición | Signo |
|---|---|---|
| N | ∫σ dA | tracción positiva |
| M | −∫σ y dA (= EIχ en elástico) | **positivo cuando tracciona la cara derecha** (−n) |
| V | dM/ds | en una viga recta según +x, V = (fuerzas a la izquierda)·(+y) |
| Q | κGA γ | el cortante de Timoshenko; V en sus puntos |

En una viga recta según +x es la flexión positiva habitual (tracción abajo). En un revestimiento
que rodea un hueco en sentido antihorario, la cara derecha es la exterior (la del terreno).

Para la parte de la viga **anterior** a una sección (s′ < s), con las fuerzas Fᵢ en pᵢ que actúan
sobre ella (reacciones y cargas): N(s) = −e·ΣFᵢ, V(s) = n·ΣFᵢ, M(s) = −Σ((pᵢ − p(s)) × Fᵢ)_z. Es la
estática con que se calculan los valores del caso 026.

## Euler-Bernoulli de dos nudos (D1)

Cr91 §7.2.1, §7.2.2 y §7.2.6, en pequeños desplazamientos. l la longitud, ξ ∈ [−1, 1]:

- axil constante, ε₀ = e·(d₂ − d₁)/l (7.55);
- giro de sólido rígido α = n·(d₂ − d₁)/l (7.66) y giros locales θ_lᵢ = θᵢ − α (7.57);
- curvatura (7.84): χ(ξ) = [(−1 + 3ξ)θ_l1 + (1 + 3ξ)θ_l2]/l, sin cortante;
- **2 puntos de Gauss**: la rigidez elástica es exacta, (EI/l)[4 2; 2 4] sobre los giros locales
  (7.87) más EA/l según e;
- el desplazamiento, para las cargas: el de sólido rígido lineal y la flecha
  w_l = (l/8)[(ξ² − 1)(ξ − 1)θ_l1 + (ξ² − 1)(ξ + 1)θ_l2] según n (7.82).

Sobre un lado de T6, **dos vigas** (de la esquina al nudo intermedio y de este a la otra esquina): el
revestimiento es la poligonal de los nudos del contorno.

## Timoshenko isoparamétrica (D1)

Cr91 §7.1.4 y §7.4.1, en pequeños desplazamientos. Las funciones del lado: dos nudos,
h = ((1 − ξ)/2, (1 + ξ)/2); tres (primero, intermedio, último), h = (ξ(ξ − 1)/2, 1 − ξ², ξ(ξ + 1)/2).
X(ξ) = Σhₐ Xₐ, J = |dX/dξ|, e = (dX/dξ)/J; d(ξ) = Σhₐ dₐ, θ(ξ) = Σhₐ θₐ:

    ε₀ = e·(dd/dξ)/J,   γ = n·(dd/dξ)/J − θ,   χ = (dθ/dξ)/J

(el γ = dw/dx + θ de Cr91 (7.37), cuyo θ tiene el signo contrario). **Integración reducida para
todo**: 1 punto con dos nudos, 2 con tres (Cr91 §7.1.5: «very acceptable solutions»; §7.4.1). κ =
5/6 (§7.1.4). Sobre un lado curvo de T6 la viga es curva. Las cargas, con las mismas h (sin
momentos).

## La sección (D5, D6)

Componentes **centrados en el eje** de la viga, por metro en deformación plana; todos con la misma
ε₀, χ y γ (unión rígida), así que N y M se reparten solos (por EA y EI en elástico: el reparto de
la sección compuesta, sin término de Steiner). Por componente i:

- módulo **E′ᵢ = Eᵢ/(1 − νᵢ²)** (SE80, ecs. 2.1–2.2: el sostenimiento en deformación plana);
  Gᵢ = Eᵢ/(2(1 + νᵢ));
- por espesor, Aᵢ = tᵢ e Iᵢ = tᵢ³/12 (1 m de ancho); o Aᵢ e Iᵢ dados;
- **elástico**: guarda (Nᵢ, Mᵢ) y los incrementa, Nᵢ += E′ᵢAᵢ Δε₀, Mᵢ += E′ᵢIᵢ Δχ;
- **plástico** (resistencias σt a tracción y σc a compresión, D6): n capas de espesor tᵢ/n en
  y_k = −tᵢ/2 + (k + ½)tᵢ/n, cada una con la ley uniaxial de dSN (Box 6.1 con H = 0 y dos límites;
  retorno del Box 7.1): σ_trial = σₙ + E′ᵢ(Δε₀ − y_k Δχ), σ = min(max(σ_trial, −σc), σt), tangente
  E′ᵢ dentro y 0 en un límite. Nᵢ = Σσ_k tᵢ/n, Mᵢ = −Σσ_k y_k tᵢ/n, y la tangente
  EA = ΣE_t tᵢ/n, EX = −ΣE_t y_k tᵢ/n, EI = ΣE_t y_k² tᵢ/n (Cr91 (7.26)–(7.27)). Un componente por
  A e I no se puede plastificar (no tiene canto);
- Q = Q + κGA Δγ, con κGA = Σ 5/6 GᵢAᵢ (Timoshenko), elástico.

Con todas las capas en un límite, N y M son exactos (la integral de un bloque de tensión constante:
σt, σ t²/4). **El EI elástico de n capas es (1 − 1/n²)·t³/12** (la regla del punto medio): por
defecto **100 capas** (las del programa de referencia), 10⁻⁴ de EI; el número va con el resultado
(regla 12). Cada punto de la viga dice si alguna capa quedó en un límite en el último escalón.

## El elemento en el sistema

Por punto p, con su peso w_p J_p y su B_p (3 × grados): f_int = Σ w_p J_p B_pᵀ(N, M, Q) y
K = Σ w_p J_p B_pᵀ D_p B_p, con D_p la tangente de la sección. Las vigas se integran, como los
puntos de los triángulos, **desde el estado convergido del inicio del escalón** con el incremento
del escalón entero (dSN, Box 4.2): un incremento cortado no deja nada. La tangente se factoriza si
un punto de triángulo o de viga es plástico. Sin vigas, el solver no hace ni una operación más.

**Un modelo sin triángulos** (las vigas solas, caso 026) se resuelve igual: la variante no se
prepara y sus fuerzas son cero.

## Cargas y peso (D8, D10)

`BeamLoad`: (q_x, q_y) por unidad de longitud, en ejes globales, lineal del primer nudo al último,
en totales; f = ∫Nᵀq ds (Z&T, ec. 2.15) con 10 puntos de Gauss (exacta en una viga recta: la flecha
cúbica por una carga lineal es de grado 4). El **peso** de la viga, q = (0, −Σγᵢ Aᵢ), mientras está
instalada.

## Los esfuerzos en los extremos (D13)

Por elemento, S = f_int,e − (su peso y sus cargas), las fuerzas de sus nudos sobre él, en los ejes de
cada extremo (e y n en ξ = ∓1). En el nudo inicial: N = −S·e, V = S·n, M = −S_θ; en el final:
N = S·e, V = −S·n, M = S_θ. Es el equilibrio de la parte anterior a cada sección: en una viga de
Euler-Bernoulli recta con cargas consistentes, los esfuerzos de la estática (exactos en una
isostática con cualquier formulación, porque la carga consistente tiene la resultante y el momento
de la repartida). En una viga de tres nudos con terreno, el nudo intermedio recibe su parte de la
fuerza del terreno y los extremos son las fuerzas nodales del elemento.

**En la lectura** (D17, decisión de la propietaria del 2026-12-07; `results/liners.at_vertices`):
en un nudo entre dos vigas de un revestimiento, N y V se dan en los ejes de la **bisectriz** de sus
tangentes. La fuerza sobre la sección, f = N e − V n, es el mismo vector leída desde cada viga; en
la bisectriz, sus componentes son las de la sección de la poligonal en su vértice. Sobre un arco de
cuerdas, en los ejes de cada cuerda N y V convergían con h (caso 026: V 33.8 % con 12 vigas); en la
bisectriz, con h² (0.83 %). En una recta no cambia nada; en un extremo sin vecina, los de su viga.
El motor guarda los ejes de cada viga.

## Fases (D9)

Una viga instalada en la fase k y no en la k − 1 **entra sin esfuerzos**, y un giro que entra en el
sistema empieza en cero (como un elemento de la spec 012, D2). Una viga que sale **deja de sumar**:
lo que aportaba al equilibrio pasa a ser carga de la fase (012, D5). Los giros que salen del
sistema guardan su valor, como los nudos. **No hay retirada automática.**

## Piezas (012, D7)

Las vigas instaladas unen sus nudos como los triángulos. En los movimientos de sólido rígido de una
pieza, el giro vale lo mismo en todos sus grados de giro: un giro impedido lo para. Un revestimiento
suelto da `InsufficientRestraintError` con sus vigas (`beams`).

## Lo que se sabe de sus límites

- **El residuo con vigas tiene un suelo de redondeo mayor** que con triángulos solos: la rigidez
  axial y, en Timoshenko, la de cortante son mucho mayores que la de flexión, y las fuerzas de cada
  elemento se cancelan al ensamblar. Medido (v0.0.45): con vigas solas de Timoshenko de 0.1 m de
  canto, el residuo relativo se estanca hacia 10⁻⁹ con 20 vigas en 10 m y hacia 2.5·10⁻⁸ con 120;
  en el túnel del caso 025 con mallas finas, hacia 2·10⁻¹⁰. La tolerancia por defecto (10⁻⁷) está
  por encima.
- **Euler-Bernoulli con axil lineal y flecha cúbica**: con una sección plástica (excéntrica) es más
  rígida de lo debido y converge con la malla (Cr91 §7.1.3).
- **El colapso plástico** de una viga de Euler-Bernoulli llega cuando su primer punto de Gauss se
  plastifica entero (M_p a l(1 − 1/√3)/2 del extremo), no el extremo: sobreestima la carga de colapso
  y converge con la malla.
