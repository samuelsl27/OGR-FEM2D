# Tareas — Spec 012, fases de construcción completas

> **Cerrada por la propietaria el 2026-12-07.** Todas las tareas hechas (v0.0.40 a v0.0.43); el
> fallo del informe con agua encontrado en la T11, corregido en la v0.0.44.
>
> **Aprobadas por la propietaria (2026-12-07)**, con D1–D13 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada una:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas
(`{etiqueta: (archivo, texto, sustituto)}`), anotadas aquí. Las tareas de interfaz cierran además
con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar
`rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas aprobados**, con D1–D13, en un commit propio, con
  `plan_de_desarrollo.md` al día en la fila y la sección de la 012.

  *Hecho cuando:* todo eso está en el commit.

  *Hecho (2026-12-07)*: OK de la propietaria a las cuatro decisiones de fondo (D1, D2, D3 y el
  alcance de D4/D5), elegidas entre las opciones propuestas; el resto sale de ellas.
- [x] T0b. **El caso 024 escrito antes de medir** (D11): `caso.md` y `esperado.json` con la fuente,
  los valores esperados (`comprobaciones/salencon_pi.py`, que con pi = 0 reproduce los del 002), la
  tolerancia y su porqué, el modelo, la malla del 002 y las dos fases; en `PENDING`.

  *Hecho cuando:* el caso está en un commit propio, antes de cualquier medida, y el test de los casos
  lo reconoce como pendiente.

  *Hecho (2026-12-07)*: `validacion/casos/024-salencon-relajacion`. **No va en `PENDING`**: su malla
  no está por fijar, es la del 002 (D11), y el censo de los casos pide que solo estén ahí los que no
  la tienen. Su test llega con la T15. Valores: fase 1, R0 = 1.225577 m y ur(a) = 0.00345953 m (sin
  zona de arista); fase 2, los del 002; con el reparto del campo, R0 sería 1.583722 m.

## Parte A — v0.0.40: el motor

- [x] T1. **La entrada del motor** (D1, D3): `Stage.element_material` y `Stage.held`, con sus
  reglas en `validate()` (`stage_material`: uno por elemento, que exista; `held`: uno por elemento,
  finito, de 0 a 1, solo en un elemento fuera que estuvo dentro o fuera desde la primera, que no
  sube mientras sigue fuera, y 0 antes de volver); `docs/motor/entrada.md`. Empieza
  `CHANGELOG_v0.0.40.md` y `docs/motor/fases.md`.

  *Hecho cuando:* cada regla rechaza lo suyo con su sitio; None es lo de hoy. Mutaciones: quitar
  cada comprobación.
- [x] T2. **Lo que entra** (D2): fuera `_not_yet`; un elemento que entra, con σ = 0 y variables
  nulas; un nudo que entra, con u = 0; `StageOutcome.entered_nodes` y `entered_elements`.

  *Hecho cuando:* sin nada nuevo, los mismos bits; identidades 5 (columna rellenada) y 6 (rellenar
  lo excavado) con la referencia y con Rust. Mutaciones: el elemento con la tensión de antes, el
  nudo con el desplazamiento de antes, sin el peso del relleno.
- [x] T3. **El material por fase** (D3): el material de cada fase en el bucle; σ se queda, las
  variables a cero; la proyección por puntos en `solve_stage`; el peso del material de la fase;
  `trial_model` con el material de cada fase.

  *Hecho cuando:* identidad 3 (sin cambio de carga, no se mueve; con otro peso, lo que manda el
  peso); un punto fuera de la superficie nueva vuelve a ella; las variables vuelven a cero; el SSR
  reduce el material de la fase. Mutaciones: sin proyección, variables conservadas, el peso del
  material del modelo, `trial_model` sin el de la fase.
- [x] T4. **La fuerza retenida** (D1): E al quitar un elemento (con la referencia, una vez), en el
  estado (`excavation_forces`); f(k) = f_ext − Σ held·E; `stage_from` con las fuerzas de antes.

  *Hecho cuando:* con held = 1 la fase no tiene carga; identidad 2 (λ veces Kirsch; λ y el resto =
  todo); identidad 1 (una fase o varias); el SSR con held, con 1 y W procesos. Mutaciones: el signo,
  E sin el peso, E con el estado del final de la fase, held aplicado a los nudos que salieron.
- [x] T5. **Las piezas** (D7): cada pieza conexa con sus propios grados; el error con sus
  elementos. Y la identidad 4 (soltar un apoyo = su reacción como carga, D6).

  *Hecho cuando:* identidades 4 y 7; los modelos que hoy pasan, siguen. Mutaciones: mirar solo el
  modelo entero; piezas por elemento y no por nudo.
- [x] T6. **Cierre de la parte A**: `docs/motor/fases.md` completo, el changelog, la versión
  0.0.40, la suite entera.

  *Hecho (2026-12-07, v0.0.40)*, T1 a T6 en un commit: `tests/test_stages_engine_v0040.py` (13
  tests, referencia y Rust); `docs/motor/fases.md`; `docs/motor/entrada.md`. Mutaciones, 15 de 15
  detectadas: el elemento que entra con su tensión; el nudo que entra con su desplazamiento; las
  variables conservadas al cambiar de material; sin proyección; el signo de held·E; E sin el peso;
  E con el peso de la fase en que sale; las restricciones del modelo entero y no por piezas; el
  peso del material del modelo; `trial_model` sin el material de la fase; y las cuatro reglas de
  `held` (activo, rango, sube, vuelve), más `same_data` ciego al material y a held. La «E con el
  estado del final de la fase» y «held en los nudos que salieron» no se pueden escribir: E se
  calcula antes de resolver, y la carga se recorta a los grados de la fase.

## Parte B — v0.0.41: el modelo, el archivo, las operaciones y los resultados

- [x] T7. **El modelo** (D2, D3, D10): `Assignment.materials` y `released`; fuera `reactivated`;
  las reglas de `released`; las ediciones de `stages.py` (volver, material por fase, liberar,
  insertar y borrar fases); los textos «hasta la spec 012».
- [x] T8. **El archivo** versión 7, que lee la 6; la huella; `docs/modelo/formato.md`.
- [x] T9. **La traducción** (`to_engine`): el material de cada fase, `held`, las piezas con sus
  regiones; `deciding_values` de las fases (regla 12); regla 7 sobre el modelo.
- [x] T10. **El resumen por fase** (D8) y **las operaciones**: `material_assign` por fase,
  `region_excavate`, `region_release`, `stage_summary`; el catálogo.
- [x] T11. **Los resultados**: `entered_nodes` y `held` en el `.h5`; el desplazamiento desde la
  colocación en las consultas; el resumen en el informe. Cierre de la parte B (changelog, 0.0.41).

  *Hecho (2026-12-07, v0.0.41)*, T7 a T11 en un commit: `tests/test_stages_model_v0041.py` (14
  tests). El desplazamiento de un nudo que entró ya es el de después de su colocación (lo pone el
  motor, D2): las consultas no tienen nada que calcular, y la interfaz lo dice (T14). En el informe
  van las tablas de cada región; el resumen completo, en su operación y en la ventana (T14).
  Mutaciones, 16 de 16 detectadas: las cuatro reglas de `released` y la del primer material; la
  huella con las tablas nulas; nada retenido y el material de la primera fase en la traducción;
  `released` sin escribir; las tablas sin su forma corta; liberar donde no está excavada; el
  resumen sin lo que entra; el `.h5` sin `held` y sin lo que entra; la pieza sin sus regiones; lo
  que decide sin lo que entra; el informe sin la fila de lo liberado. Sin escribir: el cambio de
  los ids por su lugar en la huella de `materials` (ningún test renombra un material de una tabla).
  Encontrado (regla 6, sin corregir): el informe de un modelo con superficies de agua sale con
  `TypeError` (changelog).

## Parte C — v0.0.42: la interfaz

- [x] T12. **El panel de asignación** sin el rechazo, y **el color por fase** en el lienzo.
- [x] T13. **El diálogo de la relajación** y su menú.
- [x] T14. **El resumen de las fases** y **el desplazamiento desde la colocación** en la
  interpretación; las traducciones; la lista de la guía. Cierre de la parte C (changelog, 0.0.42).

  *Hecho (2026-12-07, v0.0.42)*, T12 a T14 en un commit: `tests/test_gui_stages_v0042.py` (5
  tests); `gui/dialogs/stages.py`. Mutaciones, 6 de 6 detectadas: el lienzo con el primer material;
  el diálogo sin ordenar las celdas (se escapó a la primera versión: el test solo movía una celda
  hacia arriba y otra hacia abajo; ahora mueve dos hacia arriba); todas las celdas editables;
  `results_open` sin lo retenido; el resumen sin los cambios de material; el menú sin la
  relajación. La lista de la guía, en el changelog.

## Parte D — v0.0.43: el caso y el cierre

- [x] T15. **El caso 024** medido con su malla y en la suite.
- [x] T16. **El cierre**: los RF uno a uno, la regla 7 y la 12, `docs/motor/fases.md` con el
  convenio de D5, el plan de desarrollo, la hoja de ruta, la ficha VER-STR-02 y el changelog 0.0.43.

  *Hecho (2026-12-07, v0.0.43)*, T15 y T16 en un commit. El caso 024 cumple con la malla del 002:
  +0.96 % y −1.19 % en ur(a), R0 dentro de un elemento en las dos fases; liberarlo todo de una vez
  es el 002 bit a bit. El convenio de D5, en la cabecera de las specs 013 a 016. Cerrada por la
  propietaria el 2026-12-07.
