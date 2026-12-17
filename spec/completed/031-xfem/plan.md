# Plan — Spec 031, juntas no conformes con la malla (XFEM)

> **Escrito el 2026-12-15** con D1–D24 de `spec.md`. B01, Belytschko et al. (2001); D00, Daux et al.
> (2000); M99, Moës et al. (1999); W01, Wells (2001); VMB, Vignollet, May y de Borst (2015). Las
> páginas son las del preprint o de la tesis (índice de `Bibliografia/12_…`).

## Formulación

### El campo con una discontinuidad (B01 ecs. 1, 4–6, 19; pág. 14)

Con H ∈ {0, 1} a cada lado de la junta y la función desplazada (B01, pág. 14):

  u(x) = Σ_I N_I(x) u_I + Σ_{J∈𝒥} N_J(x) [H(x) − H(x_J)] a_J,

con 𝒥 los nudos cuyo soporte (la unión de sus elementos) parte la junta en dos trozos disjuntos (M99,
pág. 5). Con dos juntas que se cruzan, H(f₁), H(f₂) y H(f₁f₂) (B01 ec. 12: tres grados más); con una
rama, dos (ec. 13; D00 J, pág. 7).

### La base de las copias (D2; D00 ecs. 10–14 y §3.2)

Sean P₁ … P_m los trozos en que las juntas parten el soporte ω_I del nudo I, con x_I ∈ P₁, y χ_p su
función indicatriz. El espacio de B01 ecs. 4–6, 12 y 13 en ω_I es el de {N_I χ_p}, p = 1 … m (con
m = 2, χ₂ = H − H(x_I) o su complementaria; con m = 4, los cuatro productos de H₁ y H₂; con m = 3, la
rama). D00 §3.2 lo dice en grados: «el mismo número de grados por nudo que el doble del número de
trozos». En la base de las indicatrices

  u(x) = Σ_I N_I(x) Σ_p χ_{I,p}(x) u_{I,p},   u_{I,1} = u_I,  u_{I,p} = u_I + a_{I,p} (p ≥ 2),

que es un cambio de base (la solución de Galerkin no cambia). **u_{I,p} es una copia del nudo I**,
con sus dos grados: la de la 015 (`mesh/joints.split`). En la parte q de un elemento e, cada nudo a
del elemento aporta la copia del trozo de ω_a que contiene q, y las funciones son las del elemento:

  u(x) = Σ_a N_a(x) u_{a, p(a, q)},   ε(x) = Σ_a B_a(x) u_{a, p(a, q)}   (x ∈ parte q).

Así **un punto de integración de la parte q es un punto normal** (sus k nudos son copias, sus dN/dx
los del elemento en x): la variante lo integra sin saber de juntas (D11). Como u_{I,1} = u_I es el
desplazamiento del trozo de I en x_I (la función desplazada se anula en los nudos, B01 pág. 14), las
copias se dibujan y se leen como nudos.

**Los trozos.** En cada elemento, las juntas (recortadas al elemento) lo parten en caras; dos caras
de elementos vecinos se tocan si comparten un tramo de su lado común **que no está en una junta**. Los
trozos de ω_I son las componentes conexas de las caras de los elementos de ω_I con esa relación,
restringida a los lados interiores de ω_I. Un tramo colgante (la junta acaba dentro del elemento) no
parte nada: **la punta, D3**, sale sola (M99 Fig. 5; W01 §5.4.1).

**Las astillas (D4; D00 18–19; W01 5.25).** Mientras un trozo tenga área ≤ τ |ω_I| (τ = 10⁻⁴), se une
al de mayor área (dos trozos: el nudo no se enriquece, como D00 y W01).

### La integración del elemento cortado (D5; M99 §3.3; D00 §3.3; W01 §5.4.3)

Cada cara (parte) del elemento se triangula en coordenadas del elemento (ξ, η) (con lados rectos, las
de sus vértices: la aplicación es afín) y cada subtriángulo s, de vértices (ξ, η)_{1,2,3} y área A_s
en el plano (ξ, η), se integra con la regla de siempre llevada a él: 1 punto (su centro, peso 2A_s ·
½ en la escala de la regla del triángulo de referencia de área ½) en el T3 y los 3 de `QUADRATIC` en
el T6. El peso del punto es w_s det J(ξ, η) (× 2πr en axisimetría: fuera, D1). Con el T3, B es
constante en cada parte y el integrando también: exacto. Con el T6, Bᵀ D B es de grado 2: exacto en el
elástico. Σ de los pesos de un elemento = su área (identidad de la parte A).

### El tramo de junta (D6, D7; W01 ecs. 5.20–5.24; VMB ecs. 16–17, 19)

Un tramo Γ_e de la junta dentro del elemento e separa sus partes q⁻ (a la derecha de s) y q⁺. En un
punto x de Γ_e,

  [[u]](x) = Σ_a N_a(x) (u_{a, p(a,q⁺)} − u_{a, p(a,q⁻)}),   (δn, δs) = (n·[[u]], s·[[u]]),

la ley de la 015 da t = (σn, τ) y D, y el tramo suma f = ∫ Mᵀ Rᵀ t dΓ y K = ∫ Mᵀ Rᵀ D R M dΓ (W01 5.22,
5.24d; VMB 16–17) con la regla de Newton-Cotes: los extremos del tramo, pesos L/2 (T3), y con el T6
también el punto medio, L/6 · (1, 4, 1). **Una junta por un lado de la malla** no corta ningún
elemento: sus copias separan los dos vecinos y su tramo es el elemento de la 015 (`em.Joint`), con
sus nudos: identidad.

### Lo que se deduce para los tests

- **El parche**: un campo uniforme σ̄ sobre un bloque con una junta oblicua elástica: el desplazamiento
  exacto es lineal a cada lado con el salto t/k constante, y está en el espacio (D2): el modelo lo da a
  redondeo; σn = n·σ̄n y τ = s·σ̄n en todos los puntos. Con un cruce en X, lo mismo en las dos juntas.
- **La junta por los lados** = el modelo de la 015 con las mismas copias, a redondeo.
- **La junta no instalada** (sus copias, alias): la malla sin junta, a redondeo.
- **Σ pesos** de un elemento cortado = su área; Σ de N_a en cada punto = 1.

## Módulos

| Módulo | Qué hace |
|---|---|
| `mesh/xfem.py` (nuevo) | La geometría: cortar los elementos con las polilíneas (con ε, D4), las caras de cada elemento, los trozos de cada nudo (con τ), las copias, los elementos no cortados renumerados, los puntos de los cortados (subtriángulos y regla) y los tramos (los de un lado, como `JointElement`); la longitud representada. Sin Qt ni modelo |
| `engine/model.py` | `CutPoint`, `CutElement`, `XfemSegment`; `EngineModel.cut_elements`, `xfem_segments`; `Stage.xfem_active`; `point_offsets`; `n_points` variable; las reglas (axisimetría, cuadriláteros, agua, dinámico, acoplado, térmico) |
| `engine/reference/solver.py` | `integration_points` con los cortados; `law_of` y `points_per_element` por desplazamiento |
| `engine/reference/joint.py` | El tramo interpolado (`SystemSegment`, filas de N_a por punto), dentro de `Joints` para que estados, marcas, residual y resultados sean los mismos |
| `engine/analysis.py` | `per_element` → `point_offsets`; los alias de las juntas XFEM no instaladas; los tramos por fase; su estado inicial (D8); la fuerza de excavación de un cortado |
| `engine/initial_stress.py` | Las coordenadas de los puntos variables |
| `model/` | `Joint.xfem`, `JointNetwork.xfem`; `mesh_joints` sin las XFEM; la traducción (`translate`, `joints.engine_joints`); archivo 28; huella |
| `results/` | Los tramos como juntas en el `.h5` (sus extremos físicos), la longitud representada, `recovery.py` y `probabilistic.py` con puntos variables |
| `gui/` | La casilla XFEM en los diálogos de juntas y redes; el dibujo (trazo, copias, cortados); español |
| `docs/motor/xfem.md` | La formulación y las fuentes |

## Decisiones de diseño

- **El enriquecimiento no se guarda** (D10): `translate.mesh` lo calcula al mallar y lo deja en el
  `StoredMesh` en memoria; al abrir un archivo se recalcula.
- **Las copias van después de los nudos de la malla** (como `split`): un nudo sin copias conserva su
  número, y los resultados por nudo siguen valiendo.
- **Los tramos se suman al grupo de juntas** (`jt.Joints`): sus estados, marcas, la caída frágil y los
  resultados pasan por el mismo camino que los de la 015.

## Estrategia de pruebas

- Parte A: la geometría (trozos, copias, astillas, punta, cruce, junta por un nudo y por un lado,
  pesos), las identidades del motor (parche T3 y T6, en X, rígido, muy rígida = continuo, por los lados
  = 015, no instalada = sin junta), plasticidad en el tramo (el corte uniforme), Rust = referencia, las
  reglas del motor; mutaciones.
- Parte B: el modelo hasta el motor (columna con junta XFEM y conforme: la regla 7), el archivo 28 y la
  27, la huella, el `.h5` y la consulta, el SSR.
- Parte C: los diálogos, el dibujo, la traducción, los menús.
- Parte D: 081 a 083 y sus estudios de malla.

## Riesgos

- **El número variable de puntos** toca `analysis.py` en muchos sitios: se hace con un solo ayudante
  (`point_offsets`) y la suite entera lo vigila (sin XFEM, los mismos bits).
- La robustez geométrica (juntas casi tangentes a un lado): una tolerancia única y tests de cada caso.
