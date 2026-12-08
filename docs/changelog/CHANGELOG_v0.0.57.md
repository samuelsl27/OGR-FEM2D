# OGR FEM2D v0.0.57

**Spec 015, parte E: los casos de las juntas y el cierre.** En `main`.

## Los casos

`tests/test_cases_030_033_v0057.py`; ya no queda ningún caso en `PENDING`.

| Caso | Ficha | Malla | Resultado |
|---|---|---|---|
| 030 | VER-STR-28 | `quarter_annulus` T6 60 × 90 (1.08), la junta en θ = 32° | Casi rígida: σn 0.175 %, τ 0.347 % (tol. 1 %). Ficha: σn 0.64 % (3 %); τ 3.44 % del mayor \|τ\| en el par de la pared (hallazgo, abajo) |
| 031 | VER-STR-06, VER-STR-27 | Mallador general T6, h = 0.5 m | STR-06: converge en (1 − tol) σ1 y falla antes de (1 + tol) σ1 en las seis inclinaciones; el factor alcanzado da 1.000 σ1. STR-27: la meseta exacta |
| 032 | VER-JNT-23 | `_jointed.blocks` T6 2 × 2 por bloque | La ley exacta (3·10⁻¹⁵) en todos los pares, las cuatro fases y los seis ensayos (ψ = 0 a 30°, residual, Barton-Bandis), en las dos variantes |
| 033 | VER-STR-26 | Mallador general T6, h = 0.2 del ancho | 3·10⁻¹² de u arriba: la roca y las juntas en serie (JCZ 12.15) |

Las mallas, con su estudio, en cada `esperado.json` y `caso.md` (regla 9). El 030 corrige en su
`caso.md` el mayor |τ| de Kirsch: 2.40 MPa, no 2.36 (el valor en r/a = 2).

## Lo que se encontró (regla 6)

Todo se dijo a la propietaria antes de corregirlo, y ella decidió el 2026-12-08:

- **La búsqueda lineal sobre un residuo de redondeo** (del solver, anterior a esta spec). En un
  escalón con desplazamiento impuesto que deja el residuo ya en el redondeo (7·10⁻¹⁹ en el 032), la
  búsqueda se hacía sobre ese ruido, sus cocientes nunca bajaban de su tolerancia y el solver paraba
  con `LineSearchError`. Con la búsqueda apagada salía exacto. **Corregido**: no se busca cuando el
  residuo ya cumple la tolerancia; se da el paso entero (`solver.py`). El test del 032 lo atrapa sin la
  corrección.
- **El camino regularizado con la variante de referencia** (de la spec 011, v0.0.37). La tabla de los
  materiales viscosos tomaba el nombre `rows`, que era el patrón de la tangente. A partir de ahí la
  referencia, que factoriza con ese patrón, paraba con `ValueError` en cuanto necesitaba una tangente
  plástica. Rust no lo notaba: su solver lineal guarda el patrón al crearse. Los tests del camino usan
  Rust, por eso no salió antes. **Corregido** (la variable se llama `viscous`), con un test nuevo: el
  anillo fino por el camino con la referencia coincide con Rust al redondeo
  (`test_regularized_path_v0037.py`).
- **Una carga repartida sobre un tramo al que llega una junta** (de la parte C, v0.0.55). La copia del
  nudo del extremo no tenía sitio a lo largo del tramo y la carga daba `KeyError`. **Corregido** en
  `model/loads.py`: las copias están donde su nudo. Tiene su test, que comprueba que la carga entera
  llega a los elementos de los dos lados.
- **030: τ de la junta de la ficha en la pared**, al 3.44 % del mayor |τ| frente al 3 % escrito antes
  de medir. Kirsch da 0 y el modelo −0.083 MPa. No es la malla: 3.47 % con 100 × 90. El desvío cae a
  −1.7 % en r = 1.01a y sigue a la flexibilidad (0.73 % con kn = 10⁶, 0.38 % con 10⁷). Es la
  perturbación de la junta flexible junto a la pared libre, y la estimación previa, hecha para σn, no
  la cubría. **Decisión**: la tolerancia no cambia; τ al 3 % en todos los pares salvo el de la pared, y
  en él al 4 %, con el porqué en `esperado.json` («hallazgo»).
- **031: STR-06 con desplazamiento impuesto no es robusto.** Con h = 1 m falla la de 60°, y con
  h = 0.5 m fallan 45°, 50°, 60° y 90°. El error es la vuelta al vértice con ψ = 0 (de Souza Neto et al.
  2008, p. 300) en la iteración 0 de un escalón: el desplazamiento impuesto entra solo en los nudos de
  arriba y tracciona puntos de los elementos que tocan la cara. Con tracción nula en la roca tampoco se
  arregla. Donde converge, la meseta es exacta. **Decisión**: STR-06 se acota por carga, como hace la
  ficha, con las mismas tolerancias.

## Limitaciones que quedan dichas

- Una carga puntual en un vértice que una junta parte actúa sobre el nudo, no sobre sus copias.
- Un revestimiento que cruza el extremo de una junta se ata a uno de sus lados. La interfaz
  revestimiento-junta es de la spec 016.

## El cierre de la spec

- Los RF, uno a uno, en `spec/features/015-juntas/tasks.md` (T20). Los criterios de la spec están
  marcados, salvo el OK de la propietaria a D3, D5–D10 y D12–D17, que sigue pendiente.
- La regla 7 se cumplió en cada parte (A, 22 de 22; B, 7 de 7; C, 11 de 11; D, 10 de 10). En esta
  parte, las tres correcciones se mutaron y sus tests las atrapan. La regla 12: lo que decide el
  resultado de una junta va con él (la integración, la tracción, la entrada, las rigideces, φmáx, la
  marca del SSR y los extremos; v0.0.55).
- `docs/motor/juntas.md`, con los casos. `plan_de_desarrollo.md` y `roadmap.md`, al día.
- Las fichas VER-STR-06, -26, -27 y -28 y VER-JNT-23 tienen su «Seguimiento», fuera del
  repositorio.
