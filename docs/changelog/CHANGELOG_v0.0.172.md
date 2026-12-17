# v0.0.172 — Spec 036, parte C: los casos 092 a 094 y el cierre

Fecha: 2026-12-16.

## Qué hay

- **Caso 092** (VER-STR-27 con agua; validación, Jaeger 1960 en JCZ (3.28) con la tensión efectiva): la
  columna del 031 con una presión de poro constante p = σ₃/2, conforme y XFEM.
- **Caso 093** (la onda de corte a través de una junta; validación, la onda plana de JCZ 11.9–11.25 y la
  junta, deducida en `comprobaciones/onda_por_junta.py`): elástica, que desliza y pegada, conforme y XFEM.
  Es también el test dinámico con juntas que pedía 028-01.
- **Caso 094** (VER-CON-01 con una junta; validación, la serie de Terzaghi del 048 en cada capa): la
  columna drenada arriba y abajo con una junta XFEM impermeable en y = 3.1 m.
- Los tres, escritos antes de medir (T1b), con sus comprobaciones en
  `spec/completed/036-xfem-agua-y-dinamico/comprobaciones/` y sus modelos en `tests/_cases_036.py`.
- El «Seguimiento» de las fichas VER-XFM-11 a -15 y VER-DYN-10; `spec/pendientes.md` (resueltos 015-06,
  031-03, 036-00, 036-01, 036-03, 036-04 y las juntas de 028-01; nuevos 036-06 a 036-12);
  `plan_de_desarrollo.md`; la fila de de Borst (2017) y la ec. (5.23) de Wells (2001) en el índice de la
  bibliografía.

## Qué se encontró (medido)

- **092**: la meseta de σ₁ con la junta conforme, a 10⁻¹³ de la (3.28) con σ₃ − p; con la XFEM, a
  2·10⁻⁹ como mucho. La de sin agua queda a más del 24 %: la presión dentro de la junta decide.
- **093**: el mayor error de la velocidad de la cabeza en la ventana, sobre v₀: 1.4·10⁻⁴ (elástica),
  2.6·10⁻³ (desliza) y 1.4·10⁻³ (pegada), conforme y XFEM casi iguales y lo que daba el prototipo de una
  dimensión (1.3·10⁻⁴, 2.4·10⁻³, 1.3·10⁻³); la junta que desliza deja pasar c/Z = 0.0392 de los 0.1 m/s.
  Las seis corridas, 150 s en total.
- **094**: el instante, p = q a 10⁻¹⁰ y el cierre q/k_n a 1.7·10⁻¹² m; p/q a 0.14, 0.19 y 0.13 % de q y U
  a 6.5·10⁻⁴ como mucho (tolerancias del 048: 1 % y 0.01). La junta XFEM corta 12 elementos.
- **VER-XFM-11 a -15 no se reproducen**: ninguna da la geometría completa ni las propiedades de sus
  juntas; XFM-12 lleva su junta sin la presión del agua (aquí siempre la lleva, pendiente 036-06) y la
  figura 2(a) de XFM-15 contradice su texto.

## Tests

`tests/test_cases_092_094_v0172.py`: los tres casos, con `registro.caso`. `_cases_036.py`, sus modelos.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree, con el equipo muy cargado por otras
sesiones): **2959/2963** y una fuga. **La fuga era mía**: `comprobaciones/onda_por_junta.py` fijaba
`OPENBLAS_NUM_THREADS` y `OMP_NUM_THREADS` al importarse, y lo importa el test del 093; ahora solo al
correrlo como guion (regla 5). Los cuatro fallos: tres de reloj ya conocidos
(`test_the_default_grace_stops_between_stages`, `test_during_the_ssr` y `test_case_005`) y un
`MemoryError` de `test_005_kirsch` (la memoria del equipo); repetidos solos, en verde
(`test_cases_092_094_v0172`, `test_api_analysis_v0013`, `test_gui_ssr_progress_v0028`: 14/14 sin fugas;
`test_gui_cases_v0015` y `test_gui_interpret_v0015`: 21/22). **`test_case_005` sigue fallando solo**
(la primera apertura, 1.40 s): es de reloj, y **en `main` sin la spec (8d7f355) falla igual** (1.34 s, en
un worktree) con el equipo cargado por otras sesiones, como dice su propio comentario (0.6 s en un equipo
tranquilo). Las partes A, B y C van en un commit: la instantánea de A y B sola no pasa el censo de los
casos (tiene las carpetas 092–094 sin su test).
