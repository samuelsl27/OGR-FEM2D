<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Copyright (C) 2026 Samuel Sáez López -->

# Pedido de OGR FEM2D a OGR-Core (2026-12-17)

> **Enviado a la sesión de OGR-Core el 2026-12-30, con el OK de la propietaria**. **Resueltos los puntos 11 bis,
> 11 ter y 14** en el núcleo v0.2.40 (FEM2D, desde su v0.0.190), **el punto 4** en la v0.2.41 (desde la v0.0.194), con la
> cara de rezume de una altura que baja (spec 048, D2), **y los puntos 1, 2, 3, 5, 6, 7, 9, 10, 11 y 13** en la v0.2.42
> (desde la v0.0.199). El 8 era una nota sin petición, y el 12 se hace en cada subida. **No queda nada por pedir de
> aquí**; lo que falta es usarlo en FEM2D (`spec/pendientes.md`). Qué se
> hacía, y cuándo, lo decidía ella con esa sesión (`AGENTS.md`: el código de `ogr_core` solo se cambia en OGR-Core, y aquí no se rodea). Sale
> del plan de cierre de lo pendiente (`spec/plan-de-cierre.md`, §3). Cada punto cita su entrada de
> `spec/pendientes.md`, que tiene el detalle y dónde está anotado. Lo que el núcleo no acepte se cierra en FEM2D
> como limitación dicha.
>
> FEM2D fija hoy `ogr-core v0.2.36` (desde su v0.0.181; antes, la v0.2.26 desde su v0.0.73). Mirado el 2026-12-29
> con la v0.2.36: siguen haciendo falta el punto 4 (`TransientStage` sigue con un solo `bcs` por etapa) y el 11 bis
> (`_write_json` sigue sin tratar lo que no se puede serializar).
>
> Mirado otra vez al enviarlo, el 2026-12-30, leyendo el código de la v0.2.38 y del `main` del núcleo (0.2.39.dev0,
> `4a23d0e`): siguen igual los puntos 1, 4, 7 (las `SPLINE`, las `ELLIPSE` y `skipped`), 9, 11 bis, 11 ter, 13 y 14.
> Los puntos 2, 3, 5, 6, 8 y 10 no se han vuelto a mirar.

## Lo que más desbloquea: el flujo

1. **El flujo con cuadriláteros, Q4 y Q8** (017-11 y 034-09). Hoy el flujo del núcleo solo admite triángulos
   lineales, así que FEM2D niega el agua y la advección térmica en su malla mapeada de cuadriláteros (spec 021, D12;
   spec 034, D22). Con T6, FEM2D parte cada triángulo en cuatro T3 para el flujo. **Para qué**: que la malla
   mapeada valga para el agua y el calor. Ningún caso de validación lo pide todavía.
2. **La permeabilidad relativa por elemento** (017-14). Donde la superficie libre corta un triángulo, la integral del
   caudal sobre una sección no conserva la masa (hasta un 10 % de diferencia entre verticales en el caso 040 de FEM2D);
   el balance por las reacciones sí cierra, a 1e-13. Un kr por elemento dado desde fuera también lo necesitaría el
   bloqueo de los poros por el hielo, que FEM2D ha cerrado por ahora.
3. **Condiciones de flujo que el núcleo no tiene** (017-07): la infiltración vertical, la altura total que varía
   linealmente a lo largo de un contorno y la presión intersticial impuesta. Hoy FEM2D usa las seis condiciones de su
   spec 017, D5.
4. **Condiciones de flujo que cambian con el tiempo dentro de una fase** (018-09). Hoy las condiciones cambian solo de
   una etapa a otra. **Para qué**: el desembalse rápido de la spec 048 de FEM2D (VER-SLP-120), aprobada el 2026-12-17;
   esa spec espera a este punto.
5. **La velocidad del flujo en los pasos intermedios de un transitorio** (034-08). Hoy el núcleo la da al final de cada
   fase, y FEM2D la toma constante en toda la fase para la advección del calor (se dice con el resultado; partir la fase
   lo acerca).

## El modelo y el intercambio

6. **Las condiciones de filtración de un `.ogr` por contorno** (017-15). Hoy van por nudo de la malla de Slip2D y FEM2D
   no puede traerlas al abrir el `.ogr` (su spec 017, D14).
7. **El lector DXF** (004-08 y 006-11): las `SPLINE` llegan aplanadas y las `ELLIPSE` no se leen; las regiones
   devuelven los vértices de su subdivisión movidos unos 10⁻⁹; y lo saltado (`skipped`) se cuenta en todo el dibujo, no
   por capa (ya anotado en `docs/consumidores.md` del núcleo como «sin pedir»: esto lo pide). FEM2D lo dice en el
   informe de la importación y toma los vértices dibujados.
8. **Una nota, sin pedir cambio** (003-07): `generate_mesh` da un ángulo mínimo de 4.9° frente a su propio suelo de 25°
   (la malla de filtración de Slip2D). FEM2D usa `ogr_core.fem.refine` desde la v0.2.5.

## Procesos y programa congelado

9. **El hijo de un trabajo en un programa congelado** (006-08 y 032-12). El núcleo lanza el hijo con
   `sys.executable -m ogr_core.api.jobs.worker`, que un programa congelado no entiende. Ya está en `docs/consumidores.md`
   del núcleo como «sin decidir». FEM2D lo resuelve en su punto de entrada y en `packaging/launcher.py`, y quitaría ese
   apaño cuando el núcleo lo resuelva (por ejemplo, una función que el programa llame al empezar, como
   `multiprocessing.freeze_support`, o lanzar el hijo de otra manera cuando `sys.frozen`).
10. **Los límites del pool de `ogr_core.processes`** (009-09), baja prioridad: el evento de parada es uno para todo el
    pool (una prueba en marcha no se para sola); el pool se recorta por memoria pero nunca crece; y si la memoria libre
    no se conoce, no se recorta.
11. **Medir faer en el solver de filtración y el rendimiento del mallador** (011-15), baja prioridad: solo si un perfil
    de FEM2D lo señalara; hoy ninguno lo hace.

11 bis. **El proceso de un trabajo no debe caerse al escribir su resultado** (REP-02, añadido el 2026-12-17 con lo
    que encontró la reproducción de los ejemplos del programa de referencia). `ogr_core/api/jobs/worker.py`
    (`_write_json`) cae con «Object of type Problem is not JSON serializable» cuando los `details` de un rechazo
    llevan objetos que no sabe escribir, y el trabajo muere sin decir por qué. FEM2D ya no pasa `Problem` en
    los detalles (spec 038, D22, v0.0.186); al núcleo se le pide que escriba lo que no sepa serializar como texto (o que
    devuelva el error del rechazo sin el detalle) en lugar de caerse.

11 ter. **Cancelar un trabajo tarda lo que tarde `taskkill /T`** (añadido el 2026-12-29, v0.0.187 de FEM2D).
    `kill_tree` (`ogr_core/api/jobs/__init__.py`) mata el árbol con esa orden, que tardó 2,8 s en un equipo con 1471
    procesos abiertos. Un trabajo más corto acaba antes de que lo mate, y queda «done» tras pedir su cancelación. Tres
    tests de FEM2D fallan así; con una parada directa del proceso pasan las nueve repeticiones. Se le pide que pare
    primero el proceso del trabajo y después lo que haya abierto (con la lista de sus hijos tomada antes: parado el
    padre, `taskkill /T` ya no los encuentra por él).

    **Medidas del 2026-12-30, de la sesión de OGR-Core** (FEM2D v0.0.188, `fea2c01`; no repetidas en FEM2D): la suite
    entera contra el núcleo 0.2.39 da 3055 casos, 3050 pasan y 5 fallan, sin fugas. Los cinco cancelan un trabajo recién
    lanzado y lo encuentran ya terminado: `test_without_grace_the_tree_is_killed`, `test_edited_while_meshing_and_cancelled`,
    `test_meshes_through_the_job_and_cancels`, `test_a_shared_session_has_it_stopped_too` y
    `test_asks_once_and_stops_it`. Fallan igual con la v0.2.36 (3 de 3 veces con cada núcleo), así que no es un cambio de
    la 0.2.39. En ese equipo `taskkill /T` tardaba unos 2 s. **Para qué, además**: mientras pase, la suite de FEM2D no
    sale entera en verde en ese equipo. El fallo depende de su estado: en la corrida de la v0.0.188 en FEM2D, los tres
    tests que fallaron con la v0.0.187 pasaron.

## Administrativo

12. **La fila de FEM2D en `docs/consumidores.md` y en `suite.toml`** (TRA-04): que se corrija en cada subida de la
    fijación, como paso fijo de la sesión del núcleo. Hoy está bien (`v0.2.36`, mirado el 2026-12-29).
13. **El censo de licencias y las carpetas ocultas** (INF-05): ¿trae ya el núcleo la lista de carpetas ocultas? Si la
    trae, FEM2D retira la suya de sus tests. (Mirado el 2026-12-30: `docs/consumidores.md` dice que se arregló en los
    tests del núcleo, en la v0.2.3, y en `ogr_core.testing` no se ve nada que un programa pueda usar.)
14. **La cita de `correlate_pair`** (027-08): cita a «Iman y Conover» sin referencia completa (Iman y Conover, 1982).
