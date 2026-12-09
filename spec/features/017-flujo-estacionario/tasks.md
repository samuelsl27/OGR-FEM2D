# Tareas — Spec 017, flujo FEM estacionario

> **Escritas el 2026-12-08** con D1–D19 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan, tareas y la petición a OGR-Core** (`pedido_ogr_core_flujo.md`), con
  D1–D19, en un commit propio, con `plan_de_desarrollo.md` al día en la fila y la sección de la 017.
- [x] T0b. **Los casos 038 a 041 escritos antes de medir** (D15): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/presa_confinada.py`, `pozo_y_dique.py`), las tolerancias y
  su porqué; las mallas por fijar.

## Parte A — v0.0.63: el flujo sobre la malla y sus presiones en el análisis

- [x] T1. **El modelo** (D3–D5, D8, D9, D11): `PORE_FEM`, `Hydraulic`, `FlowCondition`,
  `FlowSettings`, `DischargeSection`; sus reglas; `gui/problems.py`. Empieza `CHANGELOG_v0.0.63.md`.
- [x] T2. **El archivo** versión 12, que lee la 11; la huella; las ediciones puras;
  `docs/modelo/formato.md`.
- [x] T3. **El flujo sobre la malla** (`model/flow.py`; D1, D5, D9, D18): la malla del flujo (T6
  partido, copias, renumeración), las condiciones en los nudos, las propiedades, el solver, el
  resultado por fase; la presión en los puntos.

  *Hecho cuando:* el flujo 1D y el campo lineal anisótropo, exactos con T3 y T6; capas; balance;
  el T6 partido = el T3; las condiciones con su prioridad; sin altura, error.
- [x] T4. **Las presiones en el análisis** (D6, D7, D12): el método `fem` en `stage_water`, el flujo
  por fase en `to_engine`, el peso saturado donde p > 0, la succión cortada; `deciding_values`.

  *Hecho cuando:* sin flujo, los mismos bits; flujo sin gradiente = nivel freático (p y F); la
  columna con flujo vertical.
- [x] T5. **Regla 7 y cierre de la parte A**: `docs/motor/flujo.md`, el changelog, la versión 0.0.63,
  la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.63). **Las operaciones del modelo del flujo se adelantan aquí
  desde la T8**: el censo de la suite pide una operación por cada edición pública. Lo encontrado:
  `TI-GRAV` no parte la columna de un material de flujo que pesa saturado (se niega, con su motivo).
  Medido: la columna con flujo vertical a 1e-12; el dique de Charnyi con la malla gruesa de los tests,
  +3.5 % con Gardner afilada y +43 % con k(ψ) constante. Mutaciones, 16 de 17 atrapadas: el reparto del
  T6 con una esquina cambiada; las copias aparte; el tramo sobre el vértice; la desconocida en un nudo
  de altura; media infiltración; el ángulo de K1 horario; el reuso de una fase con otras condiciones; la
  succión sin cortar; el primer sub-triángulo siempre; el signo del peso saturado; la relajación
  perdida; la propiedad fuera del archivo; la huella con el flujo sin material `fem`; los parámetros de
  la función anterior; las condiciones fuera de las tablas de fases. La que no: «el último
  sub-triángulo», equivalente (el central contiene los tres puntos de la regla del T6).

## Parte B — v0.0.64: resultados, consultas, operaciones, apertura e informe

- [x] T6. **El `.h5`** (D10): el grupo `flow` por fase; *solo el flujo* (D13); `docs/resultados/formato.md`.
- [x] T7. **El catálogo y las consultas**: las magnitudes; la sección, el balance, las líneas de
  flujo, la freática y la cara de rezume.
- [x] T8. **Las operaciones** (D13): `flow_run` y las consultas (las del modelo, hechas en la T5);
  `docs/operaciones/catalogo.md`.
- [x] T9. **La apertura de Slip2D** (D14) y **el informe** (D9, D12). Cierre de la parte B: el
  changelog, la versión 0.0.64, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.64). Lo encontrado: las líneas de corriente del núcleo
  dependen de la escala de la velocidad (`_exit` compara un tiempo con una longitud; reportado en
  `pedido_ogr_core_flujo.md`, y aquí las velocidades van divididas por la mayor); el aviso de D12 en
  los lados del modelo (precisado: solo el terreno); D13 precisada (`flow_run` sin escribir el `.h5`).
  Mutaciones, 6 de 6 atrapadas: la normal de la sección a la derecha; un lado compartido contado dos
  veces; las líneas sin la escala; el aviso en los lados; el *Simple* sin decirlo; la infiltración
  fuera del balance.

## Parte C — v0.0.65: la ventana

- [x] T10. **Las propiedades y los ajustes**: el método `fem` y la propiedad hidráulica en su
  diálogo; los ajustes del flujo.
- [x] T11. **Las condiciones del flujo** (herramienta y diálogo) y **las secciones de descarga**
  (dibujar y borrar), con sus símbolos; *calcular solo el flujo*.
- [x] T12. **La interpretación del flujo**: magnitudes, freática, cara de rezume, líneas de flujo,
  caudal de las secciones, balance. Cierre de la parte C: censos, la lista por componente, el
  changelog, la versión 0.0.65, la suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.65). Las partes B y C van en un mismo commit (el código de las
  dos se escribió a la vez; la suite entera, una vez sobre las dos). Lo encontrado: la fusión de los
  triángulos de la interpretación con la clave sin el flujo; el test de tiempo del caso 005 falla
  también en `HEAD` hoy (1.03–1.08 s; la máquina), sin tocar su umbral.

## Parte D — v0.0.66: los casos y el cierre

- [x] T13. **Los casos 038 y 040**: estudio de malla, medidos y en la suite.
- [x] T14. **El caso 041** (comparación) y **el 039** si ha llegado la axisimetría del núcleo (si no,
  queda en `PENDING` con su motivo).
- [x] T15. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/`, el plan de desarrollo
  y la hoja de ruta, las fichas con su «Seguimiento», S06 (duda 11), el changelog de la v0.0.66, la
  suite entera.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.66). 038 (0.13 % y 0.25 % de H, caudal +0.56 %) y 040
  (+2.66 %, y el sentido) en la suite; 041, comparación, SSR 1.145 (Duncan y Wright 1.138); 039 espera
  al núcleo. Lo encontrado: la sección no conservativa con la superficie libre (el 040 se mide por las
  reacciones) y el balance sin la cara de rezume (corregido); el pool del SSR roto con h = 8 ft en el
  041. Pendiente de la propietaria: cerrar la spec, D13 precisada, el pedido a OGR-Core.
- [x] T16. **El caso 039 con la axisimetría del núcleo** (OGR Core 0.2.24, su árbol `0f679b1`, sin
  etiqueta): la opción al solver, la conversión a anillo entero en un solo sitio, el caso medido.

  *Hecho el 2026-12-08* (CHANGELOG_v0.0.67). Pared +0.15 %, h(r) 0.037 %, caudal +0.64 % con T6
  graduada (2 m, 0.1 m hasta r = 2 m). Con el núcleo fijado (0.2.23) se sigue negando, y la suite lo
  comprueba así; con el árbol del núcleo, los tests del 039 y del anillo corridos a mano (el runner no
  acepta un 0.2.24 sin `.devN` con `--dev-core`). Mutaciones, 4 de 4: el caudal del vértice sin /2π;
  los aplicados sin ×2π; la sección sin r; la infiltración aplicada sin r. Falta: subir la fijación a
  la etiqueta v0.2.24 (commit propio, con el OK de la propietaria) y correr la suite entera con ella.
  *Hecho el 2026-12-09* (v0.0.68, `077048b`): 1855 de 1855 con 0.2.24; subido, CI en verde.

*Cerrada el 2026-12-09 por la propietaria*, que aprobó D1–D19, D13 precisada y la medida del 040
por las reacciones. Pendiente en OGR-Core (no bloquea): la fila de FEM2D en `docs/consumidores.md` y
el hallazgo de las líneas de corriente (`pedido_ogr_core_flujo.md`).
