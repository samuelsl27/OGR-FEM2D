# OGR FEM2D v0.0.45

**Spec 013, parte A: las vigas de los revestimientos en el motor.** En `main`; no toca `rust/`
(D11).

## Lo nuevo

- **La viga** (`engine/reference/beam.py`, `docs/motor/vigas.md`): Euler-Bernoulli de dos nudos y
  Timoshenko isoparamétrica de dos y de tres nudos (Crisfield 1991, cap. 7), en pequeños
  desplazamientos; la sección de uno o varios componentes centrados en el eje, por espesor o por A e
  I, en deformación plana con E/(1 − ν²) (Schwartz y Einstein 1980); los componentes plásticos por
  capas perfectamente plásticas con resistencia a tracción y a compresión (de Souza Neto et al.
  2008, Box 6.1 y 7.1; Crisfield §7.1.2), 100 capas por defecto; el reparto de N y M por componente.
- **La entrada del motor** (`engine/model.py`, `docs/motor/entrada.md`): `EngineModel.sections` y
  `beams` (cada viga con el índice del giro de cada nudo: la rótula y la unión rígida son datos),
  `Stage.beams_active`, `rotation_restraints` y `beam_loads`; siete reglas nuevas; un modelo puede
  tener vigas y ningún triángulo.
- **El solver y las fases** (`engine/reference/solver.py`, `engine/analysis.py`): los grados de giro
  después de los de los nudos; las vigas en las fuerzas internas, en la rigidez elástica (y en su
  clave guardada, spec 011), en el patrón de la tangente y en sus valores, para las dos variantes;
  una viga que entra, sin esfuerzos y con sus giros desde cero; una que sale, su fuerza como carga;
  el peso y las cargas de las vigas; las piezas con las vigas y los giros; por fase, los giros, el
  estado de cada viga, sus esfuerzos (N, V y M en los extremos por equilibrio del elemento, y en sus
  puntos, si plastificaron y el reparto por componente) y el momento de los giros impedidos. Sin
  vigas, los mismos números bit a bit (la suite entera).

## Tests

- `tests/test_beams_engine_v0045.py` (12): elementos (sólido rígido, la rigidez de Crisfield (7.87),
  el voladizo de Timoshenko con su teoría), sección (elástica, capas con 1 − 1/n², plástica total,
  compuesta), estática de las vigas rectas del caso 026 (exacta, con las dos variantes), la rótula y
  los giros, el peso, el colapso plástico del voladizo, Rust = referencia.
- `tests/test_beams_stages_v0045.py` (11): el anillo hidrostático (Schwartz y Einstein, ec. 2.4a),
  sin rigidez es el hueco sin él, P20 (la mitad de los esfuerzos con la mitad retenida), un
  revestimiento que sigue de una fase a otra, uno que vuelve, uno que sale, `stage_from`, uno suelto,
  la regla 7 y Rust = referencia con terreno.
- `tests/test_engine_input_v002.py`: las siete reglas nuevas en su tabla.
- `tests/_lined.py`: el túnel revestido del caso 025 y las vigas del caso 026.
- **Mutaciones**, 22 de 24 detectadas a la primera y 24 de 24 al final (en `tasks.md`).

## Lo que se encontró (regla 6)

- **Caso 025 (STR-07): M no se acerca a la fuente.** Con mallas cada vez más finas (hasta 128 × 64),
  N converge a −0.41 % de la ec. (2.4a) de Schwartz y Einstein (1980) y M a −12.6 % de max|M| con
  Euler-Bernoulli (−15.8 % con Timoshenko), lejos del 2 % escrito antes de medir. El programa de
  referencia dio −12.7 % en P03 y su manual dice 12.18 %: dos cálculos independientes convergen al
  mismo sitio. M es la diferencia pequeña 1 − 2a₂* + 2b₂* = 0.030, y la relación carga-desplazamiento
  del anillo de la fuente, ec. (A.24b), usa la curvatura (u″ + u)/R² sin el término de la extensión
  del anillo; con un revestimiento de t/R = 0.2 eso cambia M en ese orden (hipótesis, no comprobada).
  **No se ha tocado el caso**: se lleva a la propietaria con la T15.
- **Caso 026 (STR-16): una errata en el esperado escrito en la T0b**: V(L) de la viga 1 era el valor
  después del apoyo (0), no el de la viga (−wL/2), porque el script de la estática contaba la
  reacción del rodillo. Corregido antes de medir (el script y `esperado.json`, con su nota).
- **El suelo de redondeo con vigas** (`vigas.md`): la tolerancia de fase de los casos 025 y 026,
  10⁻¹⁰, no se alcanza; pasa a 10⁻⁸ antes de medir, con su nota en cada `esperado.json`.
- **El arco de Euler-Bernoulli (cuerdas) converge despacio**: 4.1 %, 2.5 %, 1.3 %, 0.69 % con 10, 20,
  40 y 80 vigas en el semicírculo del caso 026; el de Timoshenko curvo, 3·10⁻⁴ con 10.
