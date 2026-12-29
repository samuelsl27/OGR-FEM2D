# v0.0.185 — Spec 038, partes B y C: Rust sin pánicos, la rigidez elástica en Rust y el Q8 completo

Fecha: 2026-12-29.

## Qué hay

- **Un pánico de Rust ya no tumba el proceso** (D9, RF-6): cada función del motor compilado lo recoge y sale como
  un error de Python con su texto.
- **Un número que no es finito se rechaza con su motivo** (D9, RF-5; 011-12): el punto dice «the stress or the
  strain of the point is not a finite number», igual en la referencia, en NumPy y en Rust. Antes, un NaN hacía caer
  la ordenación de las tensiones principales en Rust.
- **La versión del motor compilado** (D11; INF-03): `ogr_fem2d._engine.__version__` es la del crate, que se sube con
  cada cambio en `rust/` (seguía en la 0.0.2). La regla está en `AGENTS.md`, y un test la vigila.
- **La rigidez elástica se ensambla en Rust** (D13; 002-06, 013-07), con la referencia como oráculo a 10⁻¹².
- **La regla completa de 3 × 3 para los cuadriláteros de 8 nudos** (D15, D17; 021-05), como opción: «Integration» en
  Mesh > Mesh Settings, solo con elementos de 8 nudos; `integration` en la API. La reducida sigue siendo el valor por
  defecto. El informe y la ventana dicen con cuál se calculó.
- **«Solo esta fase» se guarda como lo que es** (D29; REP-09): una fase añadida detrás ya no copia el material ni la
  excavación que se dieron a una sola fase; toma lo que la región tendría sin eso.
- **El formato del archivo es el 35**: `integration` en los ajustes de la malla, y `materials_under` y
  `excavated_under` en las asignaciones. Un archivo anterior se abre igual y conserva sus huellas.

## Qué se encontró

- **El caso 005** (28 066 T6): la rigidez elástica pasa de 15,4 a 1,6 s, y el cálculo entero de 22,1 a 8,5 s
  (medidos con otra carga en el equipo).
- **La regla completa no es «mejor»**. En el Kirsch del caso 057 (900 Q8) el error del desplazamiento radial es
  0,057 % con 2 × 2 y 0,146 % con 3 × 3. En la zapata de Prandtl del 059 con malla gruesa (h₀ = 0,5 m), la carga
  última sale 1,035 veces la exacta con 2 × 2 y 1,058 con 3 × 3: es más rígida en casi incompresible, como dicen
  las fuentes. Lo que da es la ausencia del modo de energía nula de un Q8 solo. Se repite con
  `comprobaciones/q8_reglas.py`, en la carpeta de la spec.
- Un estado que desborda no es siempre un rechazo: Drucker-Prager lo lleva a su vértice, que es finito, y
  Hoek-Brown lo rechaza con su propio motivo. El test admite las dos salidas.
- **Una región con parte de su fuerza retenida no puede volver** (spec 012): si se excavó «solo en esta fase» y
  retiene fuerza, la fase añadida detrás la mantiene excavada, como hasta ahora.
- Borrar un material mira solo el de la primera fase de cada región: uno que solo se usa en fases posteriores se
  borra y deja el modelo con un problema, que la validación dice. No se corrige aquí; va a `spec/pendientes.md`.
- **Un test que envuelve la variante de Rust** (`test_brittle_variant_v0022`) comparaba bit a bit, y desde que la
  rigidez elástica se ensambla en Rust el envoltorio la hacía en Python: los últimos bits cambiaban. Ahora la
  reenvía, como ya hacía con el solver lineal desde la spec 011.
- **Los modelos de los tutoriales** se han vuelto a escribir con sus pasos (`tutoriales/construir.py`), en el
  formato 35: la misma malla y los mismos resultados. `THIRD-PARTY-NOTICES.md` lleva la versión del crate.

## Tests

- `tests/test_rust_boundary_v0185.py` (11 tests): lo que no es finito, por componentes; los pánicos; el punto en
  axisimetría; dos tensiones principales iguales; la versión.
- `tests/test_elastic_rust_v0185.py` (6): la rigidez elástica contra la referencia, elemento a elemento.
- `tests/test_q8_full_integration_v0185.py` (10): los modos sin energía, la parcela, la opción y dónde se dice.
- `tests/test_this_stage_only_v0185.py` (11): «solo esta fase».

**Mutaciones de Python**: diez, las que nombran esos archivos, y cada una hace fallar un test. Una se escapaba (la
regla fuera de la clave de la rigidez guardada): el test mira ahora también que cada regla resuelva en una
iteración.

**Mutaciones de Rust** (D12; 007-08), con `cargo-mutants` y los tests de identidad de cada archivo:

| Archivo | Mutaciones | Un test falla | No compilan | Pasan |
|---|---|---|---|---|
| `mohr_coulomb.rs` | 990 | 896 | 63 | 31 |
| `hoek_brown.rs` | 577 | 494 | 28 | 55 |
| `lib.rs` | 466 | 212 | 248 | 6 |
| `drucker_prager.rs` | 297 | 285 | 9 | 3 |
| `triangle.rs` | 171 | 171 | 0 | 0 |
| `sparse.rs` | 117 | 14 | 101 | 2 |
| `elastic.rs` | 92 | 92 | 0 | 0 |
| **Total** | **2710** | **2164** | **449** | **97** |

La primera pasada dejó huecos de verdad, y los cierran tests nuevos: el término de cortante con las dos tensiones
del plano iguales (Mohr-Coulomb y Hoek-Brown), el modo y la tensión en axisimetría, la viscosidad en axisimetría con
el corte de tracción, los puntos de Hoek-Brown cerca del vértice, el tamaño de la matriz elástica y los no nulos de
la factorización. Las 97 que pasan se han mirado por grupos, y no se ha encontrado en ellas un número que cambie:

- el factor de una tolerancia, un empate (`<` por `<=`) o la elección del pivote;
- `|` por `^` entre bits que no coinciden nunca;
- el signo de los multiplicadores en Mohr-Coulomb: en los puntos de los tests nunca sale uno negativo en la región
  elegida, y esa comprobación no se ha visto decidir. Se queda como red;
- la salida anticipada de un Newton que, sin ella, se agota y se rechaza igual;
- en Hoek-Brown, el vértice se reconoce por sus dos planos y otra vez al final, si las líneas no convergen: quitar
  una de las dos comprobaciones da el mismo punto por la otra;
- la suma de la componente fuera del plano que decide si un punto no es finito: con ella sola desbordada, la ley ya
  devuelve un punto no finito y no se llega a esa línea;
- el número de hilos del solver lineal, que cambia el tiempo y no el resultado.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **3015/3016**, sin fugas ni tramos
muertos. Falla `test_gui_interpret_v0015::TestD15.test_case_005`, que compara con el reloj (1,38 s con otra suite y
las medidas al lado, para un límite de 1,0 s); en este equipo falla también en el árbol limpio de la v0.0.183.
