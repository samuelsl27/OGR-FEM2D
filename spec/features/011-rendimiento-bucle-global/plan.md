# Plan de implementación — Spec 011, la parte del solver

> **Propuesta del 2026-12-05, PENDIENTE DEL OK de la propietaria**, con las decisiones D1–D12 de
> `spec.md` («Revisión del 2026-12-05»). Va entre las partes C y D de la spec 009 (su D17): los
> casos del SSR se miden con el solver que va a quedar. La robustez con ψ < φ y la convergencia
> sobre la meseta siguen en la 011, para después.

## Enfoque

1. **Paso A, en `main`, sin dependencias nuevas y sin cambiar un bit** (D2, D3):
   - montar la tangente con un mapa precalculado a la CSC de los grados libres;
   - guardar la rigidez elástica de una fase para las demás pruebas del SSR;
   - comprobar que todo sale bit a bit como hoy, en la suite y en el banco;
   - medir la ganancia con el método A/B.
2. **Paso B, en la rama `dev/011-solver`** (D6 a D8, D11):
   - `faer` en `rust/`: una LU dispersa con el simbólico una vez por fase, y la rigidez elástica en
     Rust;
   - la variante Rust lo usa y la referencia sigue con SuperLU;
   - la A/B con el umbral de D4;
   - la identidad de D7;
   - los hilos, solo si no cambian ningún bit (D8);
   - ruedas y congelado en las tres plataformas. La propietaria decide con la medida delante, y
     fusiona.
3. **Vuelta a la 009, parte D**, con el solver que quede.

## Qué se toca

| Archivo | Qué | Paso |
|---|---|---|
| `engine/reference/solver.py` | `solve_stage`: el mapa de montaje (se calcula una vez por fase, desde `stiffness_pattern` y los grados libres) y la suma en cada iteración; la rigidez elástica, de una caché por geometría y propiedades elásticas | A |
| `engine/interface.py` | La variante puede dar su solver lineal (`factorize(values) -> solve`) y su rigidez elástica; sin ellos, los de la referencia | B |
| `rust/src/sparse.rs` (nuevo), `rust/src/lib.rs`, `rust/Cargo.toml` | `faer` (MIT, `sparse-linalg`); el simbólico por patrón y la factorización numérica por iteración; la rigidez elástica | B |
| `engine/compiled.py` | La variante Rust da su solver y su rigidez elástica | B |
| `poc/benchmark.py` o `validacion/banco.py` | La medida A/B en el mismo proceso, con sus controles (el método de la spec 001) | A y B |
| `docs/motor/convergencia.md`, `docs/decisiones/ADR-0001-lenguaje-motor.md` | Lo medido y lo decidido; la nota de ADR-0001 sobre `faer` | A y B |

## Pruebas

| Paso | Qué | Contra qué |
|---|---|---|
| A | El montaje nuevo, bit a bit el de hoy: matriz, factorización e incrementos, en las fases de la suite y en las pruebas del SSR | El montaje de hoy (`coo_tocsr`), en el mismo proceso |
| A | La caché de la rigidez elástica no cambia ningún bit, y otra geometría u otros E y ν no la reutilizan | Sin caché |
| B | `faer` resuelve lo que resuelve SuperLU, en matrices de la suite simétricas y no simétricas | SuperLU, a la tolerancia de identidad |
| B | Las identidades del SSR (009, T6) y la tabla de pruebas, con las mismas respuestas | La referencia |
| B | Los casos 005 a 015 dentro de su tolerancia, sin tocar su `esperado.json` | Su fuente |
| B | Con 1, 2 y 8 hilos, el mismo resultado bit a bit (si no, un hilo: D8) | Con 1 hilo |
| B | La rigidez elástica de Rust frente a la de la referencia | La referencia, a la tolerancia de identidad |

## Riesgos

| Riesgo | Qué se hace |
|---|---|
| El paso A no da los mismos bits (otro orden de suma) | Se busca el orden de `coo_tocsr`; si no se consigue, se dice y no se adopta en A |
| `faer` cambia de API entre versiones | Se fija la versión exacta en `Cargo.toml` |
| La LU de `faer` no llega al ×1.5 con un hilo | Se mide Cholesky con la tangente simétrica (D6); si tampoco, se queda SuperLU y se anota |
| Las ruedas de macOS ARM o el congelado fallan con `faer` | La rama no se fusiona hasta que estén en verde (D11) |
| Un incremento en el límite de la tolerancia cambia de iteraciones o de respuesta | Se cuenta y se dice (D7); si cambia una respuesta del SSR de la suite, es un hallazgo y se reporta antes de seguir |
