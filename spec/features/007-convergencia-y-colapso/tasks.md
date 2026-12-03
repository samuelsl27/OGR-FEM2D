# Tareas — Spec 007, tolerancia, colapso y escalones

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada una:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py`);
- el commit directo en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas
(`{etiqueta: (archivo, texto, sustituto)}`), anotadas aquí. Las tareas de interfaz cierran además
con la lista por componente de `spec/constitution/guia-de-interfaz.md`.

## Antes de programar

- [x] T0. **Spec, plan y tareas aprobados**, con D1–D14. Va en un commit propio. A la propietaria,
  las fuentes que faltan: Crisfield (1991), Hill (1950) o Prandtl (1921), Sloan y Randolph (1982).

  *Hecho cuando:* la propietaria ha dado el OK y las decisiones están anotadas como aprobadas en
  `spec.md` y `plan.md`. (Hecho el 2026-11-28: OK de la propietaria a D1–D14; las fuentes, pedidas,
  sin respuesta todavía: no bloquean la parte A.)

## Parte A — v0.0.16: el motor y STR-05

- [x] T1. **v0.0.16**, Tresca en un punto de Gauss (RF-12, D14). Empieza `CHANGELOG_v0.0.16.md`.
  Las boxes del retorno de Tresca de dSN §8.1, leídas y anotadas en el plan («Formulación»).

  *Hecho cuando:* Mohr-Coulomb con φ = ψ = 0 coincide con el retorno de Tresca escrito en el test a
  1e-12 en el plano y en las dos aristas; el corte simple en deformación plana llega a τ = c y se
  queda; ningún estado aleatorio pide el vértice; Rust da lo mismo que Python.
  (Hecho el 2026-11-28: a la primera, sin cambiar el motor; también la tangente frente a la derivada
  numérica. 5 tests; 10 mutaciones, 9 cazadas y 1 equivalente con φ = 0.)
- [x] T2. **El diagnóstico de la robustez** (D5, 1; regla 6), en
  `comprobaciones/diagnostico_robustez.py`: el caso 002 con 16 × 64 y el anillo con 16 × 48, ψ = 0°.

  *Hecho cuando:* el changelog dice, para cada uno, en qué incremento falla, por qué (puntos que
  piden el vértice, regiones que oscilan, con cuántos puntos), y qué pasa con 10, 20 y 40 escalones
  y con 4, 8 y 16 particiones; y la propietaria lo sabe antes de la T9. No cambia ningún código.
  (Hecho el 2026-11-28: ninguna de las 32 combinaciones converge; es una barrera de nivel de carga
  (0.86–0.90 en el 002, 0.96 en el anillo), con Newton que oscila y correcciones de hasta 0.65 m.
  Es de ψ = 0: con ψ = 5° los dos convergen sin particiones. **Anomalía**: una tangente singular
  (ψ = 1°) se escapa como `RuntimeError`, sin partir; corrección propuesta para la T3. RF-8,
  propuesto como hallazgo hasta tener Crisfield (1991).)
- [x] T3. `solver.py` y `analysis.py`: el progreso y la cancelación por iteración (D10); los
  incrementos con su estado y el factor alcanzado (D2); la marca del suelo de redondeo (D12); **una
  tangente singular cuenta como incremento que falla** (la anomalía de la T2, con el OK de la
  propietaria del 2026-11-28).

  *Hecho cuando:* bit a bit con y sin `progress` en los casos 001 a 007; `should_stop` para entre
  dos iteraciones y no deja fase a medias; una fase que no converge dice `reached` y `smallest`;
  un incremento que converge por el suelo queda marcado (con el caso de la v0.0.2); la tangente
  singular del 002 con ψ = 1° se parte y, agotadas las particiones, es una no convergencia con su
  motivo, y `calculate` la trata como una fase que falla.
  (Hecho el 2026-11-28: bit a bit con el `solver.py` anterior en el 002 y en los anillos; los
  incrementos son `Increment`, y `test_solver_v001` se adaptó al formato. 9 tests; 13 mutaciones,
  13 cazadas.)
- [x] T4. La lista de factores de carga (RF-6) y **el tamaño automático de Crisfield (1991), ec.
  (9.40)** (D3 modificada) en `Stage` y en `solve_stage`.

  *Hecho cuando:* en elástico, la misma solución que los escalones iguales; en Mohr-Coulomb mueve el
  número (regla 7); una lista que no crece, que no termina en 1 o vacía se rechaza con su motivo; el
  tamaño automático sigue (9.40) con sus límites (un test con las iteraciones conocidas de cada
  incremento) y cada parámetro mueve el número.
  (Hecho el 2026-11-28: la ec. (9.40) leída sobre la página («I_d ≃ 3»); el mínimo acota la regla,
  no las particiones. 7 tests; 15 mutaciones, 15 cazadas tras reforzar 3 que sobrevivían.)
- [x] T5. **El caso 008 escrito antes de medir** (D6, D7), en un commit propio: `caso.md`,
  `esperado.json` con la tolerancia del 2 % y los protocolos de los estudios de dominio, de malla y
  de los valores por defecto (D1, D3); `tests/_footing.py` con las dos variantes.

  *Hecho cuando:* el commit está hecho antes de la primera medida, y el modelo de la malla más
  gruesa se resuelve en sus dos variantes con la referencia y con Rust, iguales a 1e-12.
  (Hecho el 2026-11-28: el caso en `c35a218`; la identidad, con fases pequeñas que convergen (T5b).
  3 tests; 7 mutaciones, 7 cazadas.)
- [x] T5a. **La tolerancia del orden del Mohr-Coulomb** (hallazgo de la T5; Python, Rust y la
  variante NumPy), en la rama corta `dev/mc-tolerancia-orden` elegida por la propietaria.

  *Hecho cuando:* el estado de la T5 va a su arista; una nube de estados enormes no pide el vértice
  con φ = 0; Rust igual a la referencia; los casos, bit a bit; la CI en verde en las tres plataformas
  antes de fusionar en `main`.
- [x] T5b. **El diagnóstico de STR-05** (como la T2): en qué incremento y por qué se rompe Newton en
  la zapata rígida con la malla gruesa (puntos en arista, tangente singular, tamaño de las
  correcciones), reportado antes de seguir.
  (Hecho el 2026-11-28: es el tamaño del incremento. Con 80 escalones por fase converge hasta 4 δ_e;
  con incrementos grandes el residuo oscila en 2e-3 o la tangente sale singular. La CI de la rama
  sacó además dos fallos de la T3 con la tangente singular, corregidos: SuperLU revienta en macOS
  con filas sin rigidez, que ahora se detectan antes.)
- [x] T9 (adelantada por la propietaria el 2026-11-28, antes de la T6): la búsqueda lineal de
  Crisfield (1991), §9.2; abajo, en su sitio de antes, queda el cierre de RF-8.
  (Hecho el 2026-11-28: con los valores del libro, el anillo de 16 × 48 con ψ = 0 converge sin
  particiones (0.117 % frente a la solución exacta) y la zapata gruesa hasta 4 δ_e; el 002 de
  16 × 64 sigue sin converger. Sin búsqueda, bit a bit. 10 tests; 13 mutaciones, 13 cazadas.)
- [x] T6. **Los estudios de dominio y de malla** de la variante (a) (D7).
  (Hecho el 2026-11-28: W = D = 30 m, h0 = 0.25 m, g = 1.5^(1/4); P_lim = 1.0139 (2 + π) c, +1.39 %,
  meseta 0.000 %; 60 m cambia un 0.25 %. Con 20 escalones por fase, segunda enmienda de los ajustes
  de los estudios. Hallazgo de RF-8: la malla de 0.125 no llega al colapso.)

  *Hecho cuando:* la curva carga–asiento de tres mallas anidadas y de dos dominios está en el
  changelog; la malla y el dominio del caso son los primeros que cumplen el protocolo; la meseta
  está dentro del 2 %. Si no hay meseta o no cumple, es un hallazgo (plan, «Anomalías»): se para y
  se reporta.
- [x] T7. **El estudio de los valores por defecto** (D1, D3): tolerancia, escalones, iteraciones
  máximas y particiones, con el protocolo de la T5. Los valores elegidos, en `engine/model.py` y en
  `docs/motor/convergencia.md`.
  (En curso, 2026-11-28: la tolerancia sale 1e-7. En los escalones, ningún candidato cumple el
  protocolo (changelog, «T7 (en curso)»), y está pendiente de decisión. Las identidades de la T8 ya
  están en `tests/test_solver_settings_v0016.py`.)
  (Diagnóstico, 2026-11-29, en `comprobaciones/diagnostico_escalones.py` y en el changelog, «T7 y
  RF-8»: sin indicio de defecto. Con ψ = 0 el 002 se mueve hasta un 1 % con los escalones sin orden,
  por el flujo no asociado (Clausen 2007), y la referencia de 40 escalones es la que más se aparta
  del límite de escalones finos. El automático sin mínimo solo puede encoger.)
  (Hecho el 2026-11-29, con las decisiones de la propietaria: tolerancia 1e-7, **20 escalones
  iguales** (el 1.0 % del 002 con ψ = 0, hallazgo), **50 iteraciones** (enmienda: el criterio daba
  25), 4 particiones y la búsqueda lineal de los estudios. El protocolo no se retocó: las tablas, el
  hallazgo y la enmienda están en el changelog y en el `esperado.json` del caso 008. Los casos 001 a
  004, bit a bit; los 005 a 007 cambian 1e-13 (20 incrementos elásticos en lugar de uno). 9 tests;
  12 mutaciones, 12 cazadas. Hallazgo: con 20 escalones la suite pasaba de unos 13 a 53 minutos;
  por decisión de la propietaria, un modelo elástico se traduce con un escalón (`translate`), los
  casos 005 a 007 vuelven a ser bit a bit y la suite tarda 24 minutos.)

  *Hecho cuando:* las tablas del barrido están en el changelog; los valores salen del protocolo sin
  retocarlo; los casos 001 a 007 siguen bit a bit; cada ajuste tiene su test que mueve el número en
  STR-05 (RF-11).
- [x] T8. **La variante (b) y las identidades** (RF-2, D2).

  *Hecho cuando:* con los valores por defecto, las fases a 0.4, 0.8, 0.9 y 0.95 (2 + π) c convergen y
  la de 1.05 no, y dice hasta qué factor llegó; las identidades de la tabla (una iteración en
  elástico, independencia de escalones en elástico, descarga en una iteración, equilibrio de
  reacciones) en verde.
  (Hecho el 2026-11-29: en la malla del caso, 0.4 a 0.95 convergen y 1.05 no, y llega a q = 1.00375
  (2 + π) c; la meseta es de verdad (pendiente del asiento 1271 veces la elástica en 1.0035) y la
  fase de 1.05 no converge con ninguna tolerancia. Queda por debajo de la variante (a) porque las
  dos convergen a (2 + π) c y la flexible desde más cerca: +0.89, +0.39 y +0.17 % frente a +2.71,
  +1.39 y +0.67 % en las tres mallas. `comprobaciones/estudio_flexible.py`; 1 test; 3 de 5
  mutaciones cazadas, las 2 que sobreviven explicadas. Las identidades, ya en
  `test_solver_settings_v0016.py` desde la T7.)
- [x] T9. **La robustez** (RF-8, D5), con lo que dijo la T2: la búsqueda lineal de Crisfield (1991),
  §9.2, medida A/B. (La búsqueda ya está, arriba; aquí, el cierre de RF-8 con los valores por
  defecto de la T7 y el coste A/B.)
  (Diagnóstico, 2026-11-29, changelog, «T7 y RF-8»: las dos zapatas agotan iteraciones y
  particiones en la meseta y convergen con tolerancia 1e-7, 50 iteraciones y 8 particiones (la de h0 = 0.125,
  P_lim = 1.006697, +0.67 %); el 002 de 16 × 64 con ψ = 0 no converge
  con ninguna tolerancia y no hay remedio con fuente en la bibliografía. Por conseguir: van Langen y
  Vermeer (1990).)
  (Decisión de la propietaria, 2026-11-29: el 002 de 16 × 64 con ψ = 0 queda como **hallazgo
  aceptado** de RF-8. Falta para cerrar la tarea: el anillo de 16 × 48 y las dos zapatas con los
  valores por defecto de la T7, en un test, y el coste A/B.)
  (Medido el 2026-11-29, changelog, «T9 — RF-8 con los valores por defecto»: **anomalía**, el anillo
  de 16 × 48 con ψ = 0 no converge con ellos; con la búsqueda lineal converge con 5 y 10 escalones y
  no con 15 a 80. Las dos zapatas llegan a 16 δ_e y fallan en 24 δ_e por falta de particiones. El
  coste A/B, hecho (T10). **Pendiente de decisión.**)
  (Investigado a fondo el 2026-11-29, changelog, «RF-8 — Por qué no converge con ψ = 0»,
  `comprobaciones/diagnostico_no_asociado.py`: la causa es la pérdida de elipticidad del modelo con
  ψ < φ (Sabet y de Borst 2019; medida con el tensor acústico de la tangente del motor), que deja
  equilibrios inestables y un problema de complementariedad que Newton recorre en círculo. Ningún
  remedio de solver lo arregla (búsqueda lineal, retroceso, tangente anterior, rigidez elástica,
  tolerancia). Un prototipo fuera del motor sí converge en los dos casos: un término viscoso en el
  retorno y relajación a carga constante (anillo, +0.11 %; 002, +0.30 %). Se propone cerrar RF-8
  como hallazgo con esta causa y llevar el remedio a una spec propia. **Pendiente de decisión.**)
  (**Cerrada el 2026-11-29, por decisión de la propietaria**: RF-8 queda como hallazgo aceptado, con
  su causa. El anillo de 16 × 48 y el 002 de 16 × 64 con ψ = 0 no convergen con los valores por
  defecto porque con ψ < φ el problema pierde la elipticidad; no es un defecto del motor. Las dos
  zapatas quedan como están: llegan a la meseta en 16 δ_e y agotan las 4 particiones en 24 δ_e. El
  remedio medido, el término viscoso con relajación, pasa a la spec 011, que la propietaria amplía
  con la robustez del bucle con flujo no asociado. Test:
  `tests/test_nonassociated_v0016.py`, 8 tests: la tangente del motor contra Vermeer y de Borst
  (1984), ecs. (8.7) y (8.9), y los dos casos que se paran. 5 mutaciones, 4 cazadas; la que
  sobrevive es equivalente.)

  *Hecho cuando:* el caso 002 con 16 × 64 y el anillo con 16 × 48, ψ = 0°, convergen con los valores
  por defecto y cumplen su tolerancia; o el hallazgo está en el changelog con el diagnóstico, y la
  propietaria decide (la búsqueda lineal, con Crisfield, o otra spec).
- [x] T10. **Cierre de la parte A**: el coste A/B del bucle nuevo frente al de la v0.0.15, en el
  mismo proceso; la ficha STR-05 con su «Seguimiento»; `CHANGELOG_v0.0.16.md` con lo encontrado.
  (2026-11-29: el coste A/B, el mismo, de 0.97 a 1.02 y bit a bit, en `comprobaciones/coste_ab.py`;
  la ficha, con su «Seguimiento». Falta cerrar la T9.)
  (Cerrada el 2026-11-29 con la T9: la parte A, v0.0.16, está completa, con la suite entera en verde
  y los casos 001 a 008 dentro de su tolerancia.)

  *Hecho cuando:* todo lo de la parte A está en verde y los casos 001 a 008 dentro de su tolerancia.

## Parte B — v0.0.17: el modelo, las operaciones y la interfaz

- [x] T11. **v0.0.17**, los ajustes del cálculo en el modelo (D9): `SolverSettings`, el archivo
  versión 2 (que lee la 1), la edición pura, la traducción y `deciding_values` desde el modelo.

  *Hecho cuando:* un archivo de la v0.0.15 se abre con los valores por defecto; la huella cambia con
  cada ajuste; cada ajuste llega al `Stage` del motor; deshacer lo devuelve.
  (Hecho el 2026-11-29, en un commit con la T12: el censo de las operaciones pide la de cada edición.
  `SolverSettings` lleva además el tamaño automático y la búsqueda lineal. **Decisión tomada al
  programar, por confirmar**: en un modelo con todos los materiales elásticos cada fase se resuelve
  con un escalón diga lo que diga el modelo (la decisión de la T7 llevada a los ajustes nuevos): los
  escalones se guardan y cambian la huella, pero no llegan al motor mientras el modelo sea elástico,
  y con el resultado va el 1. Con una ley plástica llegan los siete (probado en la función; el
  modelo plástico es de la 008). La huella incluye los ajustes: los resultados de una versión
  anterior quedan obsoletos. `tests/test_solver_model_v0017.py`, 19 tests con los de la T12; 18
  mutaciones, 18 cazadas.)
- [x] T12. La operación de los ajustes (con el nombre de Slip2D si hace lo mismo), en la línea de
  órdenes y en el servidor MCP; el catálogo al día.

  *Hecho cuando:* un argumento desconocido o inválido da su error con su nombre; las herramientas
  siguen siendo exactamente el catálogo.
  (Hecho el 2026-11-29: `analysis_configure`, el nombre de la de OGR Slip2D que configura su
  análisis en una llamada tipada. Sin argumentos devuelve los ajustes; devuelve también lo que irá
  con el resultado. El catálogo, regenerado; la línea de órdenes y el servidor MCP la toman del
  registro.)
- [x] T13. El `.h5` con los incrementos (D11), el progreso por iteración y la cancelación dentro de
  la fase en `calculate` y en el trabajo (D10), y el informe (H2).

  *Hecho cuando:* los incrementos del `.h5` son los del motor; un `.h5` de la v0.0.15 se sigue
  leyendo; cancelar dentro de una fase deja `cancelled` con las fases anteriores; el informe dice los
  ajustes, las particiones y el factor alcanzado de una fase no convergida; `StageOutcome.increments`
  vuelve a entrar en la comparación (`compare=True`, lo dejó fuera la T3).
  (Hecho el 2026-11-29. Los incrementos por fase y, de la fase que no converge, `/failed` con el
  factor alcanzado, el menor incremento, sus incrementos y su historia; el error del motor lleva
  ahora `increments` y `stage_history`. El `.h5` no cambia de versión: son opcionales, como los
  recuperados. El trabajo escribe una iteración como mucho cada 0.1 s y lleva las últimas 200.
  `tests/test_results_increments_v0017.py`, 15 tests; 24 mutaciones, 24 cazadas. **Hallazgo, sin
  corregir**: una fase que no cambia nada después de una fase plástica se resuelve sobre el
  desequilibrio que dejó la anterior, con todos sus incrementos «por el suelo de redondeo»; hoy no
  le pasa a ningún modelo, y es para la 008 (changelog).)
- [x] T14. La interfaz: Análisis → Ajustes del cálculo; la ventana de cálculo con escalón, iteración
  y residuo, el registro por iteración y Cancelar dentro de la fase.

  *Hecho cuando:* pasan los censos (todo texto por `tr()` y traducido; toda acción en un menú); el
  diálogo lee del modelo y aplica por su operación; la ventana no se para más de 0.25 s con el
  progreso por iteración.
  (Hecho el 2026-11-29: el diálogo, con los valores por defecto del programa a la vista y sin
  valor por defecto para el tamaño automático ni para los factores; la ventana dice escalón,
  iteración, residuo y particiones, y registra cada iteración una vez; la interpretación dice cómo
  se resolvió la fase que se ve; la ayuda, al día. `tests/test_gui_solver_v0017.py`, 12 tests.
  Cancelar en mitad de una fase larga no se prueba en la ventana (el modelo es elástico): está en
  la T13, una capa más abajo. La lista por componente, en el changelog.)
- [x] T15. **El cierre de la spec**: el barrido de las reglas 7 y 12 sobre lo nuevo; los casos 001 a
  008; `CHANGELOG_v0.0.17.md`; la hoja de ruta al día.

  *Hecho cuando:* todos los criterios de finalización de `spec.md` están marcados.
  (Hecho el 2026-11-29. El barrido de la regla 12 encontró una cosa: los valores de la búsqueda
  lineal cambian el resultado y no iban con él; ahora van. El de la regla 7, nada. La tabla de los
  RF con su test, las decisiones por confirmar y el hallazgo sin corregir, en el changelog de la
  v0.0.17, «T15». Sin subir: la CI no se ha mirado.)
  (Subida el 2026-11-29, a petición de la propietaria. La CI, en verde en las tres plataformas a la
  tercera: run 46295194415, `bbd37de`. Las dos primeras, en rojo por un test de la T14 que medía el
  primer pintado de la ventana como si fuera una lectura; corregido el test, no el programa.)
  (**Spec cerrada el 2026-11-29 por la propietaria**, con las dos decisiones principales
  confirmadas: el escalón único de los modelos elásticos (T11) y los casos 005 a 007 en la versión 1
  del formato. El hallazgo de la T13, al borrador de la 008.)
