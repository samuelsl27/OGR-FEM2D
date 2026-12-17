# v0.0.179 — Las specs 038 a 051, en borrador, y lo que encontró la reproducción

Fecha: 2026-12-17.

## Qué hay

- **Las carpetas de las specs 038 a 051**, en `spec/features/`, cada una con `spec.md`, `plan.md` y `tasks.md`.
  - La propietaria decidió que esta sesión monta la estructura y que cada spec se resuelve en su propia sesión.
  - Cada borrador recoge sus entradas de `spec/pendientes.md` (las de la §1 del plan de cierre y las REP que le
    tocan) y dice lo que hay hoy en el código y las fuentes.
  - Las decisiones van como propuestas, con su recomendación, para el OK de la propietaria al abrir la spec.
  - La 043 lleva además `reparto-fichas.md`, con la propuesta para las 201 fichas sin caso.
- **La spec 038, robustez del motor**:
  - abierta por la propietaria, con D1–D20 aprobadas el 2026-12-17 («Apruebo D1–D20»): `main` para lo de `rust/`
    y `cargo-mutants` instalado;
  - ampliada en borrador con D21–D30, sin aprobar, para REP-01 a REP-09;
  - el prototipo de T1, `comprobaciones/prototipo_vertice.py`, está escrito y sin correr. La primera corrida no
    llegó a calcular porque faltaba la raíz del repositorio en `sys.path`, y eso ya está corregido.
- **`spec/pendientes.md`**: REP-01 a REP-30, con su línea «Plan» y en los índices. El resumen dice ahora 492
  entradas: 206 abiertas, 52 resueltas y 234 cerradas sin hacer. Son lo que la reproducción a mano de los
  ejemplos del programa de referencia (fuera del repositorio) encontró sin entrada.
- **`spec/plan-de-cierre.md`**: nueva sección «La reproducción de los ejemplos», con el destino de cada REP, las
  dos entradas cerradas que un caso vuelve a pedir (018-08 y 029-04) y lo que encontraron los borradores.
- **El pedido a OGR-Core**, que sigue sin enviar: un punto 11 bis, para que el proceso de un trabajo no se caiga
  al escribir sus detalles (REP-02).

## Qué se encontró

- **016-01 no es solo c = 0**: el peso no arranca con c′ = 1–2 kPa (SLP-46), ni con 3 kPa en el pie de un talud
  (EJ-UNS-01).
- **En la reproducción, el SSR toma por rotura un fallo local** (REP-05): sus pruebas se paran en una capa
  delgada de la coronación.
- **REP-27 es un fallo de la spec 016, ya cerrada**: con un pilote o una interfaz no se pueden añadir ni borrar
  fases. Propuesta: una versión puntual.
- **Varias entradas ya están hechas, o casi**: INF-02, 022-02, 004-05 (menos los soportes), 018-15 en parte,
  024-07 probablemente, y 021-06.
- **REP-29 son solo rótulos** y REP-14 no es del motor.
- **I-60 es la regla de la 018, D3**, no 034-04 ni 034-05. 018-08 no necesita el núcleo.
- **El material propio de los elementos infinitos (I-19) no tiene entrada**: la reproducción lo atribuía a
  016-07 y 016-11, que son otra cosa.
- **La 040 y la 042 son demasiado grandes para una sesión.** Cada una propone cómo partirse.
- **La longitud de arco (044) puede no arreglar la meseta**: los casos ya van con el asiento impuesto.

Detalle en la sección «La reproducción de los ejemplos» de `spec/plan-de-cierre.md` y en cada borrador.

## Suite

Solo cambian documentos y la versión. **2961 de 2968**, con el equipo muy cargado por el lote de la reproducción
(el archivo de validación tardó 1718 s, frente a unos 450). Los 7 fallos son de carga:
- **cinco comparan con el reloj**: los dos de cancelar de `test_gui_compute_v0015`,
  `test_the_default_grace_stops_between_stages` (033-01) y `test_case_005` (017-18) dos veces;
- **dos se quedaron sin memoria**: el 074 y `test_the_reference_takes_it_too`, con «Unable to allocate».

La propietaria decidió el 2026-12-17 seguir aunque fallen en este equipo mientras dure la carga («los errores de
tiempo dan igual, el equipo está muy cargado»).
