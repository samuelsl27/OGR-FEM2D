# OGR FEM2D v0.0.88

**Spec 022, parte A (T1 a T3): la elasticidad anisótropa en el motor.** Sin tocar `rust/`: la ley
es de la referencia en Python, y la variante de Rust, ante una fila de tipo 5, integra la fase con
ella (como la curva potencial, spec 020, D10).

## Lo nuevo

- **La ley** (D2–D7): `engine/reference/anisotropic.py`, `Anisotropic(e1, e2, e3, nu12, nu13,
  nu23, g12, angle)`, la ortótropa de Jaeger, Cook y Zimmerman (2007), ecs. (5.185)–(5.188), con
  **νij = −εj/εi bajo σi** y la reciprocidad νij/Ei = νji/Ej (D3); `Anisotropic.transverse(e1, e2,
  nu12, nu13, g12, angle)`, la transversalmente isótropa con el plano de isotropía 1–3 (E3 = E1,
  ν23 = ν12 E2/E1, D4). Los ejes 1 y 2 en el plano, el 3 fuera (z o θ); α de x al eje 1, antihorario
  (D5). **S_g = Tᵀ S_m T**, la rotación de la ec. (2.30) escrita sobre los vectores. En deformación
  plana, la compliancia reducida de ε33 = 0 y σz de ella (D6); en axisimetría, la inversa de la
  4 × 4. Es lineal: la tangente es D.
- **La admisibilidad** (D7): `anisotropic_problems`, E1, E2, E3, G12 > 0, νij νji < 1 y el
  determinante de la parte normal > 0 (ecs. 5.189–5.191), cada condición con su frase.
- **La tabla de materiales**: el tipo 5 (`interface.ANISOTROPIC`), con E1, E2, E3, ν12, ν13, ν23,
  G12 y α en las columnas 1 a 8; `interface.PYTHON_ONLY = (4, 5)`, los tipos que Rust delega.
- **Lo que preguntaba por E y ν fuera de la ley**: `solver.elastic_matrix` toma la D de la ley si
  la tiene; la clave de la rigidez elástica guardada (`_elastic_of`) es `anisotropic.elastic_key`,
  (E, ν) en las isótropas (la de siempre); **`ELASTIC_LAWS = (Elastic, Anisotropic)`** donde se
  preguntaba «¿es elástica?»: los escalones de un modelo elástico (`translate.all_elastic`), el SSR
  (`reduction`, las copias elásticas de los tanteos), el factor de resistencia y el informe.
- **La regla `anisotropic`** del motor (D8): un elemento infinito sobre un elemento anisótropo (los
  infinitos toman E y ν isótropos) y un elemento anisótropo acoplado a su agua (sin fuente aquí).

## Lo encontrado

- **Jaeger, Cook y Zimmerman (2007) tiene dos erratas en §5.10**, vistas en la página: la (5.182)
  escribe s12 = (c12 c23 − c12 c33)/D, donde va (c13 c23 − c12 c33)/D; la (5.191) repite νyz νzy
  donde va νzx νxz (sus dos últimos términos, iguales por la reciprocidad, están bien). Ninguna se
  usa: la compliancia se arma de los módulos de ingeniero y la admisibilidad se escribe de la matriz.
- **La prueba de la parcela en axisimetría no vale con cualquier campo lineal**: con una ley
  anisótropa, εr = εθ no da σr = σθ, y un estado uniforme solo está en equilibrio con σr = σθ y
  τrz = 0 (los términos (σr − σθ)/r y τrz/r). El test elige el campo que lo cumple con la ley de
  su ángulo.
- **La solución de la ficha de `VER-STR-08`, comprobada** (T0b, `comprobaciones/lekhnitskii.py`):
  está escrita en compresión positiva con el acortamiento positivo; en la pared, α = 0: σθ(0°) =
  28.04 MPa, ux(0°) = −5.695·10⁻⁴ m; σθ(90°) = 31.63 MPa, uy(90°) = −9.467·10⁻⁴ m. En la pared, la
  rama de la raíz se elige por el mayor |ε|: la prueba |ε| ≥ 1 falla allí por redondeo (|ε| = 1).

## Los tests

`tests/test_anisotropic_engine_v0088.py` (14): la inversa de la D de la ley es la compliancia de
(5.185)–(5.188) escrita aparte en la forma del libro; el significado de ν12 (cargando en 1, −ε2/ε1 =
ν12 y −ε3/ε1 = ν13; en 2, −ε1/ε2 = ν21); la transversalmente isótropa; el límite isótropo a
cualquier α (y σz = ν(σx + σy)); el giro (α y α + π, la energía en los dos ejes, material y
deformación girados); la deformación plana (εz = 0, la tangente frente a la derivada); cada
condición de admisibilidad; la parcela con Q8 y T6 en los dos análisis; Rust delega en la
referencia; la clave de la rigidez; la regla 7 (las siete constantes y α mueven D en los dos
análisis); la regla `anisotropic`. `test_engine_input_v002`: el caso de la regla nueva.
Mutaciones, 12 de 12 (dos sobrevivieron a la primera vuelta y endurecieron el test: el término de
corte de σz, que se anulaba por casualidad con el material del test, y el triple producto del
determinante, que el ejemplo no separaba).
