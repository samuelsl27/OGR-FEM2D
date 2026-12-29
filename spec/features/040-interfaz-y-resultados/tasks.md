# Tareas — Spec 040, interfaz y resultados

> **Borrador del 2026-12-17**, con D1–D43 de `spec.md` como propuestas y el plan de `plan.md`. Si se parte (D2),
> cada sesión copia aquí sus partes: 040a = A y B, 040b = C y D, 040c = E y G, 040d = F.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones de las partes (D42), T5 y T52.
> Se numeran al abrir, a partir de la que tenga `main` ese día; si se parte, cada sesión empieza su v0.0.N en la
> suya.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- la lista por componente de la guía de interfaz, pasada por cada componente que la parte toca;
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera, tiene dientes (falla antes y pasa después) y no usa `exec()`.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D43 y a las ocho dudas de la spec (la partición, REP-11/REP-13, I-44,
  REP-29, lo dinámico, 006-02, las revisiones y el pedido a OGR-GUI).
- [ ] T1. **Reproducir lo que el código no explica**, con la aplicación y los modelos de la reproducción (carpetas
  `fem2d/` de cada caso), sin cambiar nada. Cada uno, con su causa o «no se reproduce»:
  - I-23 y I-22 (Factors by Stage con 17 fases, STR-05);
  - I-78 e I-49 (la tabla de fases: lo escrito en una fila nueva, las casillas);
  - I-43 e I-65 (F9 y la ventana de cálculo que no se abre);
  - I-28 (la rueda), I-13 (los atajos tras Guardar como), I-26 (deshacer y lo excavado);
  - I-29 (Exportar del ensayo de laboratorio), I-47 (`solved: false`), I-57 (Compute Flow Only sin resultados);
  - I-39 (¿son las marcas del campo gravitatorio?).
- [ ] T2. **Medir y leer**:
  - con el equipo libre, cuánto tarda EJ-UNS-01 v4 (D5) y dónde se van los minutos de preparar STR-31 (D20);
  - la auditoría de unidades con `grep` (D4): la lista de campos, rótulos y textos del lienzo con una unidad SI
    escrita a mano, y la `Quantity` de E y c en Define Materials (plan);
  - JCZ, cap. 2: la ecuación de la transformación del tensor, para citarla (D32);
  - deducir por escrito la identidad de la pérdida de volumen y la regla de los decimales de la leyenda
    (`comprobaciones/`);
  - si D20 puede ir en un hilo con `session.call` (plan, riesgos);
  - cómo transforma Slip2D por clics (D26).
  - Lo que no salga como dice la spec se para y se reporta (regla 6).

## Parte A — v0.0.N: lo que cambia el número sin avisar

- [ ] T3. Variation with Depth convierte datum, tasa y corte, con la unidad en la cabecera (D3); su test con el
  caso 054 montado en pies y cu = 300 psf en la superficie de la cimentación.
- [ ] T4. La cota y la profundidad del agua de las grietas (`CrackWaterDialog`), con su test (D3).
- [ ] T5. La auditoría de T2, campo a campo (D4): flujo, retención, ajustes del agua, interfaces y lienzo; un test
  por diálogo (pies → SI → pies). Cubre I-72 (D1).
- [ ] T6. `ft/s` y `ft/d` en las unidades de permeabilidad (D4), con su test de lectura y escritura.
- [ ] T7. Los decimales de `fields.Number` (D4, I-35), con E = 1e-5.
- [ ] T8. El caudal axisimétrico rotulado como del anillo entero (D4, I-59).
- [ ] T9. El tiempo en la unidad del proyecto donde dice D5 (Interpretar, funciones de tiempo, consolidación);
  lo dinámico, rotulado en segundos.
- [ ] T10. Factors by Stage (D6): ancho mínimo y desplazamiento, cabeceras, la celda de la restricción, la
  traducción y pegar con tabuladores; su test con 17 fases.
- [ ] T11. El changelog (con la medida de EJ-UNS-01); la suite; el commit.

## Parte B — v0.0.N+1: los mensajes

- [ ] T12. `refresh` no lanza con un dibujo a medias; la barra y el trazo del contorno suelto (D8); el test de la
  corona de STR-02.
- [ ] T13. La ventana de problemas, Analysis > Check Model (D7), con la función de reglas de la 038 (D24) o con
  `project_validate` si no está.
- [ ] T14. El cálculo y el mallado rechazados la abren (D7); sus tests con I-14 (24 esquinas), I-32 e I-41.
- [ ] T15. Las frases con el dato y su diálogo (D9): I-42, I-63, I-66, I-70.
- [ ] T16. El registro del SSR (D10): no ensayar sin la fase base, y el sitio de cada ensayo que falla.
- [ ] T17. Los avisos térmicos con código (D11), su catálogo y su traducción; un `.h5` viejo se sigue leyendo.
- [ ] T18. El changelog; la suite; el commit.

## Parte C — v0.0.N+2: los diálogos

- [ ] T19. El desplazamiento y los botones fijos en los cinco diálogos de D12; el test en 1080 px.
- [ ] T20. Deshabilitar en lugar de ocultar (D13) en Hydraulic Property (Flow), Liner Properties y Mesh Setup;
  el mensaje de error con alto fijo.
- [ ] T21. Los cambios sin aplicar (D14) en Define Materials, Thermal Properties, Hydraulic Property (Flow),
  Hydraulic Properties y Liner Properties; el rechazo que se queda en su material.
- [ ] T22. La validación en línea de los diálogos térmicos y de las tablas, y los nueve mensajes con su casilla
  (D15, 033-19, I-84).
- [ ] T23. Los detalles de D16: «No thermal property», la tabla de componentes, Mesh Setup sin borrar lo
  graduado, el botón Mesh y los nudos por defecto.
- [ ] T24. El changelog; la suite; el commit.

## Parte D — v0.0.N+3: fases, cálculo y cola

- [ ] T25. Insertar y borrar fases con pilotes e interfaces (D17); su test. La fuerza en cabeza por fase (I-48).
- [ ] T26. Una sola tabla de fases (D18), con un paso de deshacer, nombres por defecto y Δt; Stage Times y
  Dynamic Stages abren la misma.
- [ ] T27. La sección Water de Define Materials (D19) y los avisos del agua que dicen dónde.
- [ ] T28. Preparar el cálculo sin congelar la ventana (D20), según lo que diga T2.
- [ ] T29. El progreso y la cola (D21); lo que T1 encuentre de F9.
- [ ] T30. El test de cancelar a media fase plástica desde la ventana (D22, 007-07).
- [ ] T31. El changelog; la suite; el commit.

## Parte E — v0.0.N+4: dibujar y elegir

- [ ] T32. El teclado al dibujar (D23): la tecla al campo, «a» para el arco; Enter vacío cuando OGR-GUI lo dé (o
  la alternativa, si se elige).
- [ ] T33. Resaltar lo que se va a tomar y elegir un tramo por un punto tecleado (D24); lo que T1 encuentre de la
  rueda y los atajos.
- [ ] T34. La vuelta entera de un contorno cerrado en revestimientos y condiciones, «Whole boundary», Esc y
  deshacer (D25).
- [ ] T35. Mover, copiar, girar y escalar con clics (D26), con su test por operación.
- [ ] T36. Importar y exportar las coordenadas en CSV (D27).
- [ ] T37. El changelog; la suite; el commit.

## Parte F — v0.0.N+5: interpretar y resultados

- [ ] T38. La leyenda con sus cifras (D28), con la regla de T2.
- [ ] T39. La vista de Interpretar (D29): encuadre, puntos tecleados, ejes con unidad, marcas del campo, orden de
  magnitudes, capas encendidas.
- [ ] T40. σn y τ a lo largo de una línea (D32): la identidad y el caso 005.
- [ ] T41. La pérdida de volumen (D33): la integral contra el campo impuesto, la identidad con ν = 0.495, la
  ventana y la ayuda.
- [ ] T42. Las repeticiones de la caída frágil en el `.h5` y el informe (D34).
- [ ] T43. La historia de un punto con el flujo, la temperatura y el tiempo (D35): el caso 045.
- [ ] T44. La estadística de las juntas y la exportación de las tablas a CSV (D36).
- [ ] T45. La presión del agua en las juntas, en el `.h5` y dibujada (D37): la hidrostática.
- [ ] T46. La deformada XFEM abierta y los docstrings corregidos (D38): la identidad con d_n.
- [ ] T47. El PDF del informe (D31).
- [ ] T48. El changelog; la suite; el commit.

## Parte G — v0.0.N+6: lo menor y el repaso

- [ ] T49. Lo de D39, uno a uno, cada uno con su test: carpeta de las ventanas de archivo, paleta del núcleo,
  símbolo del contorno infinito, Add Pile, borrar condiciones térmicas, funciones de tiempo vacías, el ensayo
  recordado, y lo que T1 encontrara de I-29 e I-47.
- [ ] T50. El pedido a OGR-GUI (D41), añadido en `spec/pedidos/` sin enviarlo.
- [ ] T51. La lista de la guía por cada componente de la 037 y de esta spec (D40, 037-01).
- [ ] T52. `pendientes.md`: las 31 entradas marcadas (029-02, 030-01, 031-14 y la parte de isolíneas de 005-01,
  resueltas por lo ya hecho; 005-01 y 005-02 en lo que se cierra sin hacer), y lo que quede fuera.
  *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: en el cierre de REP-22 y REP-25, I-11
  (ya resuelto) e I-01 (sin hacer), como dice D1.
- [ ] T53. Los criterios de finalización; el changelog; la suite; el commit.
