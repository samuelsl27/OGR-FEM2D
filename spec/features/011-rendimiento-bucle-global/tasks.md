# Tareas — Spec 011, la parte del solver

> **Aprobadas por la propietaria el 2026-12-05** (`spec.md`, D1–D12;
> `plan.md`). Una tarea a la vez, cada una con la suite entera en verde y su commit.

## Paso A — en `main`, sin cambiar un bit

- [x] A1. **La medida de partida.** El método A/B de la spec 001 sobre la prueba del caso 017 con
  h = 0.25 y la del talud del caso 018 con h = 1 (D5), con el equipo sin carga y sus controles. Lo
  medido, en el changelog, **antes de cambiar nada**.

  *Hecho (2026-12-05)*: `poc/medida_solver.py`; 8.2 s y 12.1 s, válida.
- [x] A2. **Montar con un mapa** (D2). *Pasada al paso B el 2026-12-05* (decisión de la propietaria): SciPy suma los repetidos en un orden no reproducible, y el mapa no puede dar los mismos bits; va en B1, en Rust, con `faer`. Lo que decía: El mapa a la CSC de los grados libres, una vez por fase, y la
  suma en cada iteración.

  *Hecho cuando:* la matriz, las factorizaciones y los incrementos son bit a bit los de hoy en la
  suite y en las pruebas del SSR (test que compara los dos montajes en el mismo proceso); la A/B
  dice la ganancia. Mutaciones: el mapa sin los duplicados; el orden de la suma cambiado.
- [x] A3. **La rigidez elástica, una vez** (D3). Se guarda por geometría y por propiedades
  elásticas, para las pruebas del SSR.

  *Hecho cuando:* bit a bit como sin caché; otra geometría u otros E y ν no la reutilizan; la A/B
  dice la ganancia del SSR de los dos modelos de A1.

  *Hecho (2026-12-05)*: ×1.11 y ×1.13 por prueba, los mismos bits.

## Paso B — rama `dev/011-solver` (toca `rust/`)

- [x] B1. **`faer` en `rust/`** (D6): la dependencia (MIT, la versión fijada), el simbólico por
  patrón y la factorización numérica, y resolver; la rigidez elástica en Rust (D3); **y el montaje
  de la tangente con un mapa del patrón a la CSC de los grados libres (D2, desde la A2)**. Leer antes la
  documentación de `faer` sobre la reproducibilidad con hilos.

  *Hecho cuando:* resuelve lo que SuperLU en matrices simétricas y no simétricas de la suite, a la
  tolerancia de identidad; las ruedas se construyen en las tres plataformas.
- [x] B2. **La variante Rust lo usa** (`interface`, `compiled`); la referencia sigue con SuperLU.

  *Hecho cuando:* la identidad de D7 (las respuestas del SSR de la suite, los casos 005 a 015, las
  iteraciones contadas); los hilos, medidos (D8).

  *Hecho (2026-12-05, rama `dev/011-solver`)*: las mismas respuestas y factores; un hilo (los hilos no
  cambian bits, pero van más lentos); un NaN de `faer` ante una matriz singular, tratado como tangente
  singular.
- [x] B3. **La medida y la decisión** (D4). La A/B con el umbral fijado; lo medido, en el
  changelog y en ADR-0001. **La decide la propietaria con la medida delante**, y fusiona la rama si
  se adopta.

  *Hecho (2026-12-06)*: la propietaria eligió subir y fusionar si la CI pasaba. La primera CI dio
  un fallo en macOS, una carrera del test de la parada del SSR (arreglada, `CHANGELOG_v0.0.29.md`);
  la segunda, todo en verde. Fusionada en `main` y borrada la rama.

## La vuelta

- [x] C1. La 009, parte D, con el solver que quede. El plan de desarrollo y la fila de la 011, al
  día.

  *Hecho (2026-12-06)*: la parte D de la 009 se midió con `faer` (v0.0.30); el plan de desarrollo
  y la fila de la 011 dicen lo hecho, y lo que le deja la 009: con ψ = 0 el SSR no da un factor, y
  el coste de sus casos en el banco.
