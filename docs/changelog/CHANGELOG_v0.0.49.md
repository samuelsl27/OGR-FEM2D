# OGR FEM2D v0.0.49

**Spec 014, parte A: los bulones en el motor.** En `main`; no toca `rust/` (D11).

## Lo nuevo

- **El bulón** (`engine/reference/bolt.py`, `docs/motor/bulones.md`): una cadena de barras de dos
  nudos (Crisfield 1991, §2.1) entre sus puntos (la cabeza, los cruces con los lados de la malla, la
  cola y el paso del tramo libre al de interfaz); cada punto, propio (su desplazamiento según el
  bulón) o **atado** a la roca con las funciones de forma de su elemento entero (el reparto de una
  fuerza puntual, Zienkiewicz y Taylor 2000, ec. 2.10); la **interfaz** a lo largo de una barra, de
  la energía ½∫kδ² ds, simétrica y con los términos que acoplan la barra y la roca (que el manual
  de la referencia no escribe), en 3 puntos de Gauss; el acero con su capacidad y su residual
  (frágil, con la marca y la repetición del escalón de la spec 008, D5 bis; perfectamente plástico
  si la residual es la capacidad), elástico a compresión; la interfaz perfectamente plástica en
  ±q_max (de Souza Neto et al. 2008, Box 6.1 y 7.1); el pretensado con sus dos modos (fuerza
  constante en la fase de instalación, por defecto, o con rigidez). Todo por metro fuera del plano.
- **Los cruces con la malla** (`model/bolts.py`): los lados que corta el bulón (con la curva del lado
  de un T6), los puntos y los elementos candidatos de cada punto y de cada barra; los cuatro tipos
  (anclado, adherido, con interfaz, anclaje) como bulones del motor.
- **La entrada del motor** (`engine/model.py`, `docs/motor/entrada.md`): `EngineModel.bolt_sections`
  y `bolts`, `Stage.bolts_active` y `bolt_loads`; seis reglas nuevas (`bolt_section`, `bolt`,
  `bolt_axisymmetric`, `bolts_active`, `bolt_host`, `bolt_load`).
- **El solver y las fases** (`engine/reference/solver.py`, `engine/analysis.py`): las vigas y los
  bulones, un grupo estructural; los grados propios de los bulones después de los giros; un bulón
  que entra, con sus barras a cero o a su pretensado y sus grados desde cero; uno que sale, su
  fuerza como carga; un bulón atado a un elemento excavado, rechazado con su nombre y su fase; los
  bulones unen las piezas a las que se atan; por fase, el estado de sus barras, sus fuerzas
  (`BoltForces`: el axil de cada barra, si está en su límite, si está marcada y si era una fuerza
  constante; τ, δ y si desliza en su interfaz; el desplazamiento según el bulón de cada punto) y
  los desplazamientos de sus grados. En el SSR entran sin reducir. Sin bulones, los mismos números
  bit a bit (la suite entera).

## Tests

- `tests/test_bolts_engine_v0049.py` (6): un punto atado reparte como una fuerza puntual (T3 y T6);
  la rigidez simétrica y el sólido rígido sin fuerzas (los cuatro tipos); **la barra con interfaz
  sobre roca rígida es su solución cerrada** (STR-12 con 53, 84 y 87 kN: la cabeza y N a 1e-4, los
  puntos que deslizan) y converge al acortar las barras; la interfaz acopla en los dos sentidos (las
  reacciones suman el arranque); **un adherido o un anclado en deformación homogénea**, N = EAε a
  redondeo y el campo de la roca intacto, con T3 y T6; Rust = referencia.
- `tests/test_bolts_stages_v0049.py` (13): la rotura frágil a la residual y la perfectamente
  plástica; la fuerza constante de la instalación (igual a dos fuerzas puntuales sin bulón) y el
  pretensado con rigidez; instalar y retirar sin más; los grados que entran desde cero y que vuelven
  a empezar; dos bloques unidos solo por bulones; los errores de un bulón atado a un elemento
  excavado y de una fuerza en un punto atado; `stage_from` y el SSR con un bulón; la regla 7 (k,
  q_max, EA, la residual, el pretensado y su modo); Rust = referencia.
- `tests/test_engine_input_v002.py`: las seis reglas nuevas en su tabla, con sus bordes.
- `tests/_bolted.py`: los bloques de STR-12 y STR-20 y el de la deformación homogénea.
- **Mutaciones**, 15 de 17 detectadas a la primera y 17 de 17 al final (en `tasks.md`).

## Lo que se encontró (regla 6)

- **Las erratas del manual de la referencia en STR-21** (en la revisión de la spec, dichas a la
  propietaria antes de corregirlas): ρb = rb/a por a/rb; en los anclados, (1 + ρb + β) por
  (1 + ρb + βρb) en el numerador de σr^b y el signo de C1. Con ellas corregidas, la forma cerrada
  coincide con la solución deducida aquí (`spec/completed/014-bulones/comprobaciones/carranza_torres.py`).
- **Un anclado solo necesita sus extremos en la malla**: al construir el bulón por sus cruces, un
  anclado que cruzaba un hueco (un puntal) se rechazaba; ahora solo se buscan sus dos extremos.
- **La ayuda se caía con un caso sin tolerancia** (el 029, una comparación, escrito en la T0b): la
  página de los casos leía la tolerancia absoluta de todo caso sin relativa; ahora dice «una
  comparación, sin tolerancia». La T0b se había comprobado solo con los tests de los casos, no con
  la suite entera.
- **El estado de deslizamiento del final de la fase**: la actualización sin deformación con que el
  solver cierra la fase daba τ justo en q_max sin «desliza»; se toma, como la plastificación de las
  vigas, la del último escalón convergido.
