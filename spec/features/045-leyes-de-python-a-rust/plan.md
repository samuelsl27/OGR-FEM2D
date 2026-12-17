# Plan — Spec 045, las leyes de Python a Rust

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` aún sin el OK de la propietaria. El qué y el
> porqué, en la spec; aquí, el cómo: los módulos, el orden y los riesgos.

## Enfoque

Ninguna fórmula nueva: cada ley se traduce de su referencia en Python (`engine/reference/<ley>.py`) a un módulo
de `rust/src/` con los mismos nombres y el mismo orden de operaciones (spec 001, T16), para que la identidad
salga a 1e-10 y, si se puede, bit a bit. Las fuentes de cada ley son las de su spec cerrada:

| Tipo | Ley | Referencia | Spec y fuente |
|---|---|---|---|
| 4 | Curva potencial | `power_curve.py` (418 líneas) | 020, D9–D10 |
| 5 | Elástica anisótropa | `anisotropic.py` (283) | 022, D9 |
| 6 | Duncan-Chang | `duncan_chang.py` (675) | 022, D30; Duncan y Chang (1970), Duncan et al. (1980) |
| 7 | Cam-Clay modificado | `cam_clay.py` (393) | 023, D1 |
| 8 | Endurecimiento y ablandamiento | `strain_hardening.py` (481) | 024, D1, D24 |
| 9 | Roca diaclasada | `jointed_rock.py` (677) y `joint.py` | 025, D13; Lourenço (1996) para la junta |

## La tabla (D2, D3)

- `interface.py`: `MATERIAL_WIDTH = 24`; `VISCOSITY` sigue siendo la última. `material_row` rellena con ceros.
- `Geometry` gana `law_data: np.ndarray | None` (float64, plano). `material_row` de una ley con tabla o
  familias escribe en dos columnas libres de su fila el comienzo y la longitud de su trozo; lo arma el mismo
  sitio que hoy arma `Geometry.laws` (`solver.py`, `_laws_with_tables`, línea 1158), una vez por fase.
  - El endurecimiento: (κ, φ, c) por fila, en el orden de su tabla.
  - La roca diaclasada: por familia, su ángulo y los números de su `JointLaw` en un orden fijo, documentado en
    `docs/motor/leyes.md`.
- `lib.rs`: `WIDTH = 24`; `integrate` y `update` reciben `law_data: Option<PyReadonlyArray1<f64>>`. Un `match`
  sobre el tipo con todos los tipos conocidos; el resto, `Err(())` (D3).
- `results/store.py`: `_write_materials` guarda `law_data`; `_read_materials` acepta 16 y 24 columnas y el
  atributo `families` de antes. El archivo del modelo no cambia (no cambia el modelo). El de resultados
  (`store.FORMAT_VERSION`, hoy 1): T1 decide si sube o si basta con leer los dos anchos.
- **Antes de tocar nada** (T1), `grep` de `MATERIAL_WIDTH`, `VISCOSITY`, `16` y `Geometry.laws` en `ogr_fem2d/`,
  `tests/`, `poc/` y `rust/`, para la lista de lo que supone el ancho.

## Las leyes

- **Un módulo por ley** (`power_curve.rs`, `anisotropic.rs`, `duncan_chang.rs`, `cam_clay.rs`,
  `strain_hardening.rs`, `jointed_rock.rs` y `joint_law.rs`), con `update` y `update_axisymmetric` donde la
  referencia los tiene.
- **Los estados** (spec 008, D2): Duncan-Chang 5, Cam-Clay 4, el endurecimiento 4, la roca diaclasada 2 + 4 F.
  Cada ley lee y escribe los suyos, como hoy en `lib.rs`.
- **Lo que el solver hace fuera de la variante** sigue igual: la primera corrección de Duncan-Chang con la
  tangente de incremento nulo (022, D30) y las marcas `reached` de la roca diaclasada (025, D10). T1 comprueba
  que llaman a la variante elegida y no a la referencia.
- **Brent** (D6): un `brent.rs` con la iteración de `scipy.optimize.brentq`, sus criterios de parada (`xtol`,
  `rtol`, `maxiter`) y su resultado cuando no converge, con la cita.
- **El `solve` y la pseudoinversa** de la roca diaclasada (D7): el 3 × 3 a mano, como `solve4` de
  `hoek_brown.rs`; la pseudoinversa, con la SVD de `faer`.
- **Después de cada ley**: se quita de `PYTHON_ONLY`, se quitan su nota del diálogo y del informe (D8) y se
  recompila (`maturin develop --release`).

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `ogr_fem2d/engine/interface.py` | ancho 24, `law_data`, `PYTHON_ONLY` que se vacía | RF-1, RF-2, RF-4 |
| `ogr_fem2d/engine/compiled.py` | pasa `law_data`; deja de desviar las leyes ya llevadas | RF-2 |
| `ogr_fem2d/engine/reference/solver.py` | arma `law_data` | RF-4 |
| `ogr_fem2d/results/store.py` | guarda y lee `law_data`; lee 16 columnas | RF-4, RF-5 |
| `rust/src/lib.rs` y módulos nuevos | las seis leyes, el `match` del tipo, Brent | RF-1, RF-3 |
| `rust/Cargo.toml` | la versión del crate (038, D11) | — |
| `ogr_fem2d/gui/dialogs/materials.py`, `model/report_messages.py`, `gui/i18n/` | las notas | RF-6 |
| `docs/motor/leyes.md` | la tabla de 24 columnas y `law_data` | — |
| `tests/` | identidad por ley; el tipo desconocido; el archivo de 16 columnas | todos |

## Estrategia de pruebas

- **Por ley, en un punto**: la nube de pruebas de `test_numpy_variant_v001.py` adaptada a cada ley (cada
  región de su retorno, las negativas), en las dos variantes, a 1e-10 (ADR-0001).
- **Por ley, en una malla**: el modelo pequeño de los tests de la ley (los `tests/_<ley>_0NN.py` que ya
  existen), con las dos variantes.
- **Los casos**: 055, 061, 062, 065, 066 y 067 con Rust, en el banco (`validacion/banco.py`) con el equipo
  libre.
- **El archivo**: ida y vuelta de `law_data`; un `.h5` de 16 columnas de antes se lee y reintegra donde se podía.

## Riesgos

- **La identidad de Brent y de la pseudoinversa** puede no salir bit a bit (orden de operaciones de `faer`
  frente a LAPACK). Se acepta a 1e-10 y se dice; si no llega, se para y se reporta (regla 6).
- **Hardening Soil queda solo en Python** hasta la 046: con él en la fase, todo sigue en Python.
- **El tamaño**: unas 2900 líneas de Python a traducir. Por eso una parte por grupo y la rama.
- **La CI de la rama** (D9) puede enseñar diferencias de coma flotante entre plataformas en Brent o en la SVD.
  Se miran antes de fusionar.
- **El cambio de ancho** puede romper tests o la variante de NumPy (`poc/vectorized`) que supongan 16. El
  `grep` de T1 los encuentra antes.
