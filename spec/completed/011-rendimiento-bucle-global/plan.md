# Plan de implementación — Spec 011

> **Hecho; la spec, cerrada por la propietaria el 2026-12-07.**

Dos partes: la del solver (pasos A, B y C, hechos en la v0.0.29 y la 009, parte D) y la de
robustez con ψ < φ (partes E a I, abajo).

## La parte del solver

> **Aprobado por la propietaria el 2026-12-05**, con las decisiones D1–D12 de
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

---

## La parte de robustez con ψ < φ

> **Aprobado por la propietaria el 2026-12-06** («ok»), con las decisiones D13–D26 de `spec.md`
> («Revisión del 2026-12-06: la robustez con ψ < φ»), todas con la opción recomendada.

### Enfoque

1. **Parte E, en `main` (v0.0.35)**: el retorno con término viscoso en la referencia en Python, solo
   en Mohr-Coulomb y en Drucker-Prager (D15, D16):
   - en cada superficie activa, Φ_k(σ) = η̄ Δγ_k;
   - η̄ = 0 sigue siendo el código de hoy, bit a bit;
   - η̄ cruza en la última columna de la tabla de materiales, así que la frontera no cambia;
   - las pruebas en un punto de Gauss (regla 8; D20, RF-15);
   - la variante de Rust rechaza η̄ > 0 desde `compiled.py`, con un error claro. **No toca `rust/`.**
2. **Parte F, en la rama `dev/011-viscoso` (v0.0.36)**: lo mismo en Rust, con su identidad frente a
   la referencia (ADR-0001), las ruedas de las tres plataformas y el congelado. La fusiona la
   propietaria con la CI en verde (D24).
3. **Parte G, en `main` (v0.0.37)**: el camino regularizado en `solve_stage` (D14, D18):
   - entra solo cuando el camino normal no converge;
   - con un argumento apagado por defecto en el motor (D23);
   - el estudio de los valores por defecto, con el protocolo escrito antes de medir (D19);
   - RF-10, RF-11, RF-12 y el agua (D20);
   - `test_nonassociated_v0016` cambiado a propósito;
   - el diagnóstico de la meseta (D26).
4. **Parte H, en `main` (v0.0.38)**: el modelo, el archivo, las operaciones, la ventana, el
   resultado, el informe, la interpretación y la ayuda (D22, reglas 2, 3, 7 y 12).
5. **Parte I, en `main` (v0.0.39)**: el SSR con el camino (D21), en el banco, y el cierre.

### Las ecuaciones (todas de `spec.md`, con su fuente)

- **Plano principal de Mohr-Coulomb**: Δγ = Φ(σ_trial) / (a + η̄), con a la de la ec. (8.72) de de
  Souza Neto et al. (2008). La forma de la ecuación es la de Hageman et al. (2021), ec. (17b), y de
  Souza Neto, ec. (11.97) con ϵ = 1.
- **Aristas y planos de Rankine**: el sistema de las superficies activas con η̄ sumado a la diagonal,
  un término por mecanismo. **Sin fuente para Mohr-Coulomb** (análogo: de Souza Neto, ecs.
  16.91–16.92); se dice en el código y en el resultado.
- **Cono de Drucker-Prager**: Δγ = Φ(σ_trial) / (G + K η η̄_ψ + η̄). Es Duretz et al. (2019), ec.
  (15), con H = 0, en la notación de de Souza Neto, ecs. (8.112)–(8.117). La tangente es la de
  Duretz, ec. (18), con H = 0.
- **El vértice con ψ = 0**: sigue rechazado.
- **El valor**: η̄ = κ · η̄_c, con η̄_c = E (sin φ − sin ψ)² / (4 (1 − ν²)) = 4 h_c (Vermeer y de
  Borst 1984, ec. 8.7). Para Drucker-Prager, la misma fórmula con los c, φ y ψ de Mohr-Coulomb a los
  que se ajusta el cono; el estudio lo comprueba con el tensor acústico (D17).
- **Cerrar** (D18): una actualización con du = 0 y las leyes sin viscosidad (η̄ = 0) deja el
  residuo ≤ la tolerancia de la fase.

### Qué se toca

| Archivo | Qué | Parte |
|---|---|---|
| `engine/reference/mohr_coulomb.py` | η̄ en el plano, en las aristas y en los retornos del corte (`_active_return`), y en sus derivadas (`principal_derivatives`, `_tangent`); el parámetro `viscosity` de la ley (0 por defecto), en la última columna de `table_row` | E |
| `engine/reference/drucker_prager.py` | η̄ en el retorno al cono y en su tangente | E |
| `engine/reference/hoek_brown.py`, la caída frágil | Rechazan η̄ > 0 con un mensaje (D15) | E |
| `engine/interface.py` | La última columna de `MATERIAL_COLUMNS` es η̄, documentada | E |
| `engine/compiled.py` | Rechaza η̄ > 0 hasta la parte F; después, nada | E, F |
| `rust/src/mohr_coulomb.rs`, `drucker_prager.rs`, `lib.rs` | Lo mismo que la referencia; la lectura de la columna | F |
| `engine/reference/solver.py` | `solve_stage(…, regularized=None)`: cargar con η̄, relajar a carga constante y cerrar; el error con la tendencia de la sobretensión; lo que da el resultado (`StageResult`); la proyección del SSR siempre con η̄ = 0 | G |
| `engine/model.py` (`Stage`), `engine/analysis.py` | Los ajustes (encendido, κ, ε_r, N_r) y su paso al solver | G |
| `engine/strength_reduction.py` | El camino en cada prueba (D21) | I |
| `model/` (modelo, archivo, `translate.py`, `report_messages.py`), `results/`, `report/`, `gui/` (Ajustes del cálculo, interpretación, ayuda), `gui/i18n/` | D22: ajustes, resultado y aviso completados | H |
| `docs/motor/convergencia.md`, `docs/motor/leyes.md`, `docs/motor/reduccion.md`, `docs/modelo/formato.md`, `docs/resultados/formato.md`, `docs/operaciones/catalogo.md` | Lo medido y lo decidido | G, H, I |
| `validacion/banco.py` | El anillo y el 002 de RF-10; el 019 con ψ = 0 (D21) | G, I |

### Pruebas

| Parte | Qué | Contra qué |
|---|---|---|
| E | Con η̄ = 0, cada región de MC (plano, aristas, corte, axisimetría) y de DP da los mismos bits que hoy | El código de hoy, en el mismo proceso |
| E | Plano y cono: Φ(σ) = η̄ Δγ; la tangente de DP es la de Duretz (18) con H = 0 | Hageman (17b); Duretz (15) y (18) |
| E | Las tangentes viscosas, frente a la derivada numérica de `update` | Identidad |
| E | La relajación con la deformación fija: la sobretensión baja según la ecuación del retorno y, si el punto no cambia de región, termina en el retorno sin viscosidad del mismo trial (plano, arista y corte); si cambia, en otro estado admisible (hallazgo de la E4) | El retorno validado (de Souza Neto, Box 8.4; Clausen 2007); la relajación de un punto, de Souza Neto (11.33) |
| E | El tensor acústico: det Q ≥ 0 en todas las direcciones con η̄ ≥ η̄_c, y negativo por debajo | Vermeer y de Borst (1984), ec. (8.7); `test_nonassociated_v0016` |
| F | Rust frente a la referencia, en un punto y en una fase | ADR-0001 |
| G | RF-10: el 002 de 16 × 64 y el anillo de 21 m de 16 × 48 con ψ = 0, en el 2 % | La solución del caso (spec 001, D8) y la del anillo finito |
| G | RF-11: la variante (b) del 008 a 1.05 (2 + π) c con el camino forzado, y la presión del 017 con ψ = 0 a 1.05 F_asociado, no convergen | de Souza Neto (7.178); Radenkovic (Yu 2006, §4.5.5) |
| G | RF-12: la suite y el banco (casos 001 a 023), los mismos bits | La versión anterior |
| G | El cierre: el estado relajado es solución del modelo sin viscosidad; con agua, también con f_int(p m) | Identidad |
| G | Cada ajuste mueve el número (regla 7) | — |
| I | F_hoy ≤ F ≤ F_asociado en la misma malla; el 019 con ψ = 0 y H/20 en el 5 % de 1.35 | Yu (2006); Griffiths y Lane (1999), una comparación |

### Riesgos

| Riesgo | Qué se hace |
|---|---|
| Las aristas sin fuente no convergen o dan un cierre que no se cumple | El cierre lo detecta (D18); se reporta antes de seguir (regla 6) y se buscan Rosati y Valoroso (2004) o Simo et al. (1988) |
| El umbral de MC no vale para el cono de DP | El estudio lo mide con el tensor acústico (D17); si no vale, se reporta |
| El camino por encima del colapso no termina y cuesta mucho, sobre todo en el SSR | N_r lo limita (D18); el coste se mide en el banco (D21) |
| El 019 con ψ = 0 no queda en el 5 % de Griffiths y Lane | Es una comparación: se anota, y lo decide la propietaria; no se toca la tolerancia |
| La CI de macOS o el congelado fallan con el Rust nuevo | La rama no se fusiona hasta que estén en verde (D24) |
| Un cambio de un bit en lo que hoy converge | Es un defecto del camino (D14): se reporta y se corrige antes de seguir |
