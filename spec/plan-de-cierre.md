<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Copyright (C) 2026 Samuel Sáez López -->

# Plan para cerrar lo pendiente

> **Aprobado por la propietaria el 2026-12-17**, sección a sección (§«Las respuestas»), y aplicado en la v0.0.178.
> Con las 37 specs cerradas y en `spec/completed/`, este plan dice qué se hace con cada una de las **413 entradas
> que estaban abiertas** en [`pendientes.md`](pendientes.md). Allí, cada entrada lleva ya su línea «Plan» (adónde va)
> o «Cierre» (por qué se cierra). Las tablas de las §2 a §5 son el triaje tal como se propuso; la §1, lo que quedó.

## Las respuestas (2026-12-17)

| Sección | Pregunta | Respuesta |
|---|---|---|
| §5 | ¿Se cierran sin acción las 49 propuestas? | «Sí, todas» |
| §2.a | ¿Se cierran sin hacer las 102 en que la recomendación era no hacerlo? | «Sí, todas» |
| §2.b | ¿Se hacen como se propone las 73 en que la recomendación era hacerlo, con el OK a D1–D25 de la 031 y a D1–D22 de la 032? | «Sí, todas» |
| §3 | ¿Un pedido a OGR-Core, otro a OGR-GUI y una nota a OGR Slip2D, en `spec/pedidos/`, sin enviar nada sin su OK? | «Sí, así» |
| §4 | ¿Se buscan las fuentes de las listas A y B y se cierra el resto como «sin fuente»? | «Sí, así» |
| §2.c | ¿Una ficha solo se monta como caso si el programa hace su función y tiene una referencia externa? | «Sí, así» |
| §1 | ¿Las specs 038 a 051, en ese orden? | «Sí, así» |

Ajustes al aplicarlo, dichos al presentar cada sección: 004-02 se cierra aquí y se entrega a Slip2D (su recomendación
lo decía); los drenes (019-09, 036-02), el levantamiento por helada (030-07) y el no drenado dinámico (028-14) se
cierran con las entradas de la §2.a que los reunían; 020-13 va a la 038 con 016-01 y 011-06 a la 044 con 007-04;
017-08, 036-07 y 031-07 se cierran porque su condición (abrir XFM-13, conseguir Dight 1982) no se cumple. Seis
entradas abiertas que no estaban en los índices (009-10, 029-11, 030-09, 031-14, 032-16 y 036-05) se cierran como
registros de un reparto, salvo 031-14, que va a la 040. **Resultado**: 234 cerradas sin hacer, 3 resueltas por el
OK (031-01, 031-02, 032-01) y 176 abiertas: 121 en una spec, 35 a la espera de una fuente y 20 en un pedido.

## El procedimiento

1. **Una spec cerrada no se reabre** (`AGENTS.md`, 2026-12-17): lo pendiente se resuelve en specs nuevas, la 038
   y siguientes, que en su revisión dicen qué identificadores recogen y enlazan su origen; un fallo de una spec
   cerrada se corrige en una versión puntual que cita su identificador.
2. **Cada entrada acaba de una de dos maneras**: «(resuelto en spec NNN, vX.Y.Z)», como hasta ahora, o
   **«(cerrado sin hacer: decisión de la propietaria, fecha)»**, con una línea del porqué. Ninguna se borra.
   Cuando no quede ninguna abierta, lo pendiente está terminado.
3. **Este triaje** reparte las 407 entradas en cinco acciones (tabla de abajo). Cada entrada se clasificó leyendo
   su texto entero en `pendientes.md` y, cuando era ambiguo, su origen. Si una entrada tiene varias
   dependencias, cuenta la que hay que levantar primero.
4. **La propietaria responde en bloque**: basta con decir «de acuerdo con todo salvo …» en cada sección. Lo
   que apruebe se anota en `pendientes.md` (las que se cierran, con su fecha; las demás, con la spec que
   las recoge), y se abren las specs nuevas en el orden de la §«Las specs nuevas».
5. **Lo que queda bloqueado por una fuente** se revisa cuando llegue la fuente o en bloque cada cierto
   tiempo; lo que se decida no buscar se cierra sin hacer.

## El triaje en cifras

| Área | Hacer ya | Decide la propietaria | Falta una fuente | Pedir a OGR-Core u OGR-GUI | Cerrar sin acción | Total |
|---|---:|---:|---:|---:|---:|---:|
| Motor | 5 | 8 | 6 | 2 | 2 | 23 |
| Rust | 6 | 10 |  |  | 1 | 17 |
| Flujo y agua | 1 | 22 | 9 | 4 | 2 | 38 |
| Térmico | 2 | 12 | 19 | 2 | 5 | 40 |
| Juntas, XFEM y sostenimiento | 2 | 21 | 18 | 1 | 3 | 45 |
| Dinámico | 1 | 7 | 10 |  | 1 | 19 |
| Leyes y SSR | 2 | 33 | 20 | 1 | 9 | 65 |
| Malla, modelo e intercambio | 4 | 14 | 4 | 4 | 5 | 31 |
| Interfaz y resultados | 10 | 13 |  | 1 | 3 | 27 |
| Validación | 13 | 16 | 26 |  | 13 | 68 |
| Operativo | 6 | 19 |  | 4 | 5 | 34 |
| **Total** | **52** | **175** | **112** | **19** | **49** | **407** |

De las 175 decisiones, **en 102 la recomendación es no hacerlo y cerrarla**, y en 73 hacerla
(entera o en parte). Si se aceptan las recomendaciones, se cierran sin hacer unas 151 entradas y quedan para specs nuevas unas 125, más lo que traigan las fuentes y el núcleo.

## 1. Las specs nuevas

En este orden. Primero, los fallos conocidos del motor; después, lo operativo, la interfaz, el agua y el térmico, las
juntas y las leyes, y la validación, que necesita la máquina libre; luego las grandes, cada una con su alcance; los
instaladores, al final de todo. Cada spec sigue el ciclo de siempre y, al abrirla, se leen el origen de cada
entrada que recoge y lo que diga su línea «Plan». Lo que llegue de las fuentes (§4) o de los pedidos (§3) entra en
la spec de su área si sigue abierta, o en una nueva.

### Spec 038 — Robustez del motor (14)

> **Hecha el 2026-12-29** (v0.0.184 a v0.0.186), en `spec/completed/038-robustez-del-motor/`. Resuelve estas 14 y
> REP-01 a REP-05, REP-07 a REP-09 y REP-31. REP-06 sigue abierta, con otro diagnóstico, y lo que la spec deja
> fuera está en `pendientes.md` como 038-01 a 038-10.

| Id | Qué | Qué hacer |
|---|---|---|
| [002-06](pendientes.md#p-002-06) | Un pánico de Rust tumba la suite, y la rigidez de Rust en elástico no se vigila | Convertir los pánicos de Rust en excepción de Python que no tumbe el runner, y añadir un test que compare la rigidez elástica de Rust con la de Python. |
| [007-08](pendientes.md#p-007-08) | Mutaciones en `rust/` sin hacer | Pasar mutaciones al código de rust/ (p. ej. cargo-mutants) contra la identidad con la referencia en Python; recompilar. |
| [011-09](pendientes.md#p-011-09) | Las pruebas del 019 con H/40 que fallan, sin diagnosticar | Diagnosticar en un worktree, cuando no corra la suite, por qué fallan las pruebas 1.35156 y 1.35938 del 019 con H/40 (más de 1 h cada una). |
| [011-12](pendientes.md#p-011-12) | El Mohr-Coulomb de Rust se cae con un NaN | Cambiar el unwrap de partial_cmp de mohr_coulomb.rs:621 por un error y añadir un test con NaN; mantener el rodeo de solve_stage. |
| [011-13](pendientes.md#p-011-13) | La memoria del SSR en muchos procesos | Medir el pico de memoria por proceso de un SSR fino y comprobar que workers_for_memory lo recorta; si no basta, pedirlo a OGR-Core. |
| [012-08](pendientes.md#p-012-08) | Un elemento que entra en plástico con σ = 0 y c = 0 no tiene rigidez a cortante | ¿Abrir una spec de robustez para c = 0 (rigidez a cortante con σ = 0) junto a 016-01? Recomiendo: sí; es fallo conocido del motor en Rust (ley de Mohr-Coulomb). |
| [013-07](pendientes.md#p-013-07) | El coste de las capas en Python y la rama de Rust | Medir el coste de las 100 capas por punto en el 025/026; proponer la rama corta de Rust solo si pesa. |
| [015-13](pendientes.md#p-015-13) | STR-06 con desplazamiento impuesto no es robusto | Corregir en rust/ la vuelta al vértice de Mohr-Coulomb con ψ = 0 (de Souza Neto, Perić y Owen 2008 y Clausen 2007, ya en Bibliografía) y medir STR-06 con desplazamiento impuesto. Misma raíz que 016-01. |
| [015-14](pendientes.md#p-015-14) | El rendimiento de una red con miles de juntas | Medir mallado y cálculo de una red con miles de juntas (script de banco); solo si sale lento, abrir el paso a Rust. |
| [016-01](pendientes.md#p-016-01) | Dos fallos del motor encontrados en el caso 037 | Corregir en rust/ el vértice de Mohr-Coulomb con c′ = 0 y tensión nula (de Souza Neto 2008, Clausen 2007) y la tangente singular de juntas c = 0 sin tracción; quitar el rodeo c = 0.1 del 054. |
| [020-13](pendientes.md#p-020-13) | Mohr-Coulomb con c = 0 en una superficie libre | Fallo del motor sin corregir: conseguir Abbo y Sloan (1995, MC hiperbólico) o Clausen et al. (2007, retorno al vértice); mientras, avisar si c=0 en superficie libre. |
| [021-05](pendientes.md#p-021-05) | Otros elementos e integraciones | ¿Regla 3×3 opcional para Q8 (modo de energía nula, STR-13/29)? Recomiendo: sí, Zienkiewicz y Taylor basta; Q9, B-bar, orden superior y adaptativo, cerrar. |
| [027-07](pendientes.md#p-027-07) | Coste del ensamblaje elástico | Llevar a rust/ el ensamblaje de la rigidez elástica (33 de 47 s en el caso 005) para que la variante compilada no delegue en Python. |
| [INF-03](pendientes.md#p-inf-03) | `rust/Cargo.toml` sigue en 0.0.2 | Subir la versión de rust/Cargo.toml (sigue en 0.0.2) a la del programa y añadir un test que ate las dos; recompilar. |

### Spec 039 — Operativo y documentación (14)

> **Hecha el 2026-12-31** (v0.0.197 y v0.0.198), en `spec/completed/039-operativo-y-documentacion/`. Resuelve estas
> 14 y el aviso de E casi nulo; el estado de las fichas (011-14 y 022-02), escrito con el OK de la propietaria. La
> 039-01, que quedó abierta, resuelta en la v0.0.200.

| Id | Qué | Qué hacer |
|---|---|---|
| [006-09](pendientes.md#p-006-09) | El tamaño del congelado | Mirar qué arrastra el congelado sin interfaz en Linux (519 MB frente a 120 MB) y excluirlo en packaging; la 032 ya está cerrada. |
| [008-09](pendientes.md#p-008-09) | Avisos del cierre de la 008 | Robustecer los dos tests de reloj de la interfaz que fallan a veces en la CI; el margen del 013 y el coste de Rust ya están aceptados. |
| [010-14](pendientes.md#p-010-14) | Criterios de finalización sin marcar | Marcar los cinco [ ] de criterios de finalización según el T17 de CHANGELOG_v0.0.34; la spec ya está cerrada por ella, es documental. |
| [011-14](pendientes.md#p-011-14) | El estado de las filas de `00_INDICE.md` | ¿Pasar las 14 fichas de PENDIENTE a VALIDADO o CON DIFERENCIAS? Recomiendo: sí, con una propuesta por ficha preparada aquí para que ella la apruebe (las fichas están fuera del repositorio). |
| [017-01](pendientes.md#p-017-01) | Criterios de finalización sin marcar | Marcar los seis criterios de finalización de la 017 remitiendo a los RF de CHANGELOG_v0.0.66.md; es documental y la spec ya está cerrada. |
| [017-18](pendientes.md#p-017-18) | El test de reloj del caso 005 falla | ¿Subir el umbral de test_case_005 (mide 1.03–1.39 s frente a 1 s)? Recomiendo: sí, a 1.5 s: falla siempre por el equipo, no por el programa. |
| [020-15](pendientes.md#p-020-15) | Hallazgos aceptados y observaciones técnicas | Dos ya resueltos (v0.0.82) y E0≈0 en la ayuda; documentar en la ayuda el límite de memoria de la LU con varios estudios y el pool desde stdin en Windows, y cerrar. |
| [022-02](pendientes.md#p-022-02) | «Seguimiento» de las fichas | ¿Escribe ella el «Seguimiento» de VER-STR-14, -15 y -29? Recomiendo: preparar un borrador para que ella lo copie a las fichas y cerrar. |
| [032-05](pendientes.md#p-032-05) | La CI de Linux y macOS, en rojo por el tutorial 01 | ¿Mirar el registro de la CI de Linux/macOS (regla: CI solo si ella lo pide)? Recomiendo: sí, leer tutorials.differences con gh y ajustar la tolerancia si es solo math.acos. |
| [033-01](pendientes.md#p-033-01) | El test de cancelación compara con el reloj fuera del tramo en serie | ¿Pasar test_the_default_grace_stops_between_stages a SERIAL_LANE? Recomiendo: sí; compara con el reloj y solo falla con el equipo cargado. Misma raíz que 037-09. |
| [037-09](pendientes.md#p-037-09) | El test intermitente del SSR: `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr` | ¿Seguir investigando test_during_the_ssr? Recomiendo: pasarlo a SERIAL_LANE (como 033-01) y cerrar los procesos huérfanos; investigar solo si falla en serie. |
| [INF-01](pendientes.md#p-inf-01) | El registro del benchmark no dice con cuántos hilos cargó NumPy | ¿Registrar en el benchmark los hilos con que cargó NumPy y decirlo en el veredicto? Recomiendo: sí; es pequeño y lo pide la regla 12. |
| [INF-02](pendientes.md#p-inf-02) | En la CI, un sistema caído deja a los otros dos sin probar | ¿Desacoplar los tres sistemas en wheels.yml para que un fallo no deje sin probar a los otros? Recomiendo: sí (fail-fast: false o trabajos independientes), como platform.yml. |
| [INF-04](pendientes.md#p-inf-04) | Restos en el entorno local | Borrar ~gr_slip2d-0.1.204.dist-info del Python del sistema y renormalizar la copia de trabajo a LF (git add --renormalize o checkout limpio). |

### Spec 040 — Interfaz y resultados (19)

> **Hecha el 2027-01-01** (v0.0.202 a v0.0.208), en `spec/completed/040-interfaz-y-resultados/`, sin partirla.
> Resuelve estas 19, las 12 de la reproducción (REP-10 y REP-15 a REP-25) y, con ellas, REP-27 y REP-29. De la 005-01
> y la 005-02 se cierran sin hacer las magnitudes por fórmula, las trayectorias de tensiones, imprimir y animar. Deja
> cuatro entradas nuevas: 040-01 a 040-04.

| Id | Qué | Qué hacer |
|---|---|---|
| [005-01](pendientes.md#p-005-01) | Datos de usuario por expresión, líneas de flujo de tensiones e isolíneas | ¿Datos por expresión, líneas de flujo de tensiones e isolíneas? Recomiendo: comprobar si la 033 ya hizo isolíneas; las otras dos, solo si se piden (spec de interpretación). |
| [005-02](pendientes.md#p-005-02) | Animación e informes en PDF o impresos | ¿Informe en PDF, imprimir y animar resultados? Recomiendo: PDF sí (desde el HTML ya hecho); impresión y animación no por ahora. |
| [005-03](pendientes.md#p-005-03) | Tensiones normal y tangencial sobre la línea de una consulta | ¿Tensiones normal y tangencial a lo largo de una consulta? Recomiendo: sí; es girar el tensor recuperado a la dirección de la línea, barato y útil. |
| [006-02](pendientes.md#p-006-02) | Pérdida de volumen de la excavación | ¿Calcular la pérdida de volumen (área de la cubeta de asiento entre el área excavada)? Recomiendo: sí, con esa definición dicha; útil en túneles. |
| [007-07](pendientes.md#p-007-07) | Cancelar en mitad de una fase larga, sin probar en la ventana | Test de la ventana que cancele en mitad de una fase plástica larga (modelo plástico de usuario), además del de la capa inferior. |
| [008-07](pendientes.md#p-008-07) | Cuántos incrementos repitió la caída frágil no llega al `.h5` | Guardar StageResult.repeats en el .h5 con el resultado y decirlo en el informe de la fase. |
| [018-12](pendientes.md#p-018-12) | La historia de un punto no admite las magnitudes del flujo | Añadir las magnitudes del flujo (carga, presión, velocidad) a la historia de un punto; barato y sin dependencias. |
| [018-15](pendientes.md#p-018-15) | Requisitos no funcionales sin cumplir | ¿Unidades de tiempo del proyecto? Recomiendo: sí, solo en la GUI (entrada y salida en s, h o días; interno en s); y medir EJ-UNS-01. |
| [027-04](pendientes.md#p-027-04) | Estadística de las juntas y exportación a Excel | ¿Estadística de juntas y exportación a Excel? Recomiendo: juntas sí (como bulones y revestimientos); Excel no, el CSV basta y evita una dependencia nueva. |
| [029-01](pendientes.md#p-029-01) | Avisos del motor térmico en inglés | Traducir los avisos del motor térmico en las notas (translate.thermal_values), como ya se hace en la ventana; con test. |
| [029-02](pendientes.md#p-029-02) | La ventana térmica no se ha revisado a mano | Revisar en pantalla el menú Térmico, diálogos e interpretación (lanzando la aplicación, con capturas) y anotar defectos. |
| [030-01](pendientes.md#p-030-01) | Diálogos de la dilatación no revisados a mano | Revisar en pantalla los campos α de los diálogos de dilatación (con la aplicación y capturas), junto con 029-02. |
| [031-14](pendientes.md#p-031-14) | La ventana XFEM no se ha revisado en pantalla | Revisar a mano la ventana XFEM en pantalla, con la 029-02. |
| [033-19](pendientes.md#p-033-19) | Diálogos térmicos sin validación en línea | Añadir validación en línea a los diálogos térmicos, con el mismo mecanismo que usen otros diálogos que ya la tengan. |
| [036-11](pendientes.md#p-036-11) | La presión de cada punto de junta en el `.h5` | Guardar analysis.joint_pressures en el .h5 por punto de junta y dibujarla como el resto de resultados de junta. |
| [037-01](pendientes.md#p-037-01) | El repaso de la guía de interfaz, componente a componente | Pasar la lista de guia-de-interfaz.md por cada componente nuevo de la 037 y marcar el criterio. |
| [037-03](pendientes.md#p-037-03) | La deformada no abre las juntas XFEM | ¿Abrir las juntas XFEM en la deformada subdividiendo los elementos cortados? Recomiendo: sí, los resultados ya guardan las copias; si no, cerrar con la leyenda. |
| [037-04](pendientes.md#p-037-04) | Transformaciones de contornos por clics | Añadir mover, copiar, girar y escalar contornos con el ratón (D10), reutilizando los diálogos por valores y el arrastre de vértices. |
| [037-05](pendientes.md#p-037-05) | Importar y exportar coordenadas en la tabla de un contorno | Añadir Importar y Exportar coordenadas (CSV) a la tabla de gui/dialogs/boundary_edit.py, como pide D10. |

### Spec 041 — Agua, consolidación y térmico (10)

> **Hecha el 2027-01-02** (v0.0.209 a v0.0.212), en `spec/completed/041-agua-consolidacion-y-termico/`. Resuelve estas 10 (de la
> 019-07, el exceso inicial; la cavitación y el caudal del exceso se cierran sin hacer) y comprueba REP-29, que ya lo
> estaba. Deja dos entradas abiertas: 041-02 y 041-03.

| Id | Qué | Qué hacer |
|---|---|---|
| [010-11](pendientes.md#p-010-11) | El embalse en un lado que el nivel corta | Partir el lado en el punto de corte del nivel e integrar la presión exacta en el tramo mojado; añadir una identidad. Puede mover números de casos con embalse. |
| [018-04](pendientes.md#p-018-04) | El almacenamiento derivado de la elasticidad | ¿Consolidación desacoplada (Ss de la elasticidad)? Recomiendo: sí, validable con Terzaghi 1D (deducido en comprobaciones/terzaghi.py), que en 1D es exacta. Misma raíz que 019-03 y 019-11. |
| [019-03](pendientes.md#p-019-03) | Consolidación desacoplada | ¿Consolidación desacoplada? Recomiendo: sí, con 018-04 en una sola tarea, validada con Terzaghi 1D (exacta en 1D). |
| [019-07](pendientes.md#p-019-07) | Cavitación, exceso inicial impuesto y caudal impuesto del exceso | ¿Cavitación, exceso inicial y caudal del exceso? Recomiendo: sí el exceso inicial impuesto (validable con Terzaghi, p0 uniforme); no la cavitación ni el caudal sin caso. |
| [019-10](pendientes.md#p-019-10) | U (grado de consolidación) como resultado | ¿Dar U como resultado? Recomiendo: sí, por disipación del exceso (U = 1 − ∫pe/∫pe0), que no necesita asiento de referencia. |
| [019-12](pendientes.md#p-019-12) | Término S ∂pₛ/∂t omitido | ¿Incluir S ∂pₛ/∂t (no exacto con Kw finito)? Recomiendo: sí; es un término de la ecuación de masa (de Borst 2017); test con Kw finito y pₛ que cambia. |
| [020-03](pendientes.md#p-020-03) | Agua de la grieta por nivel freático o piezométrica | ¿Agua de la grieta por nivel freático o piezométrica? Recomiendo: sí, el núcleo ya tiene water_level_at; validar con un caso sintético comparado con Slip2D. |
| [029-03](pendientes.md#p-029-03) | Temperatura que varía a lo largo de un contorno | ¿Temperatura que varía a lo largo de un tramo? Recomiendo: sí, interpolación lineal en el tramo con test analítico (campo lineal exacto); THM-02 quedaría como comparación. |
| [034-04](pendientes.md#p-034-04) | Curva de agua no congelada desde la curva de retención | ¿Hacer la curva no congelada desde la retención (Dall'Amico 2011, ecs. 17 y 19) sin caso que la mueva? Recomiendo: sí, junto con 034-05, verificada con la identidad analítica. |
| [034-05](pendientes.md#p-034-05) | El contenido de agua desde el flujo | ¿Tomar θ y S_r del flujo de la 018? Recomiendo: sí, en la misma tanda que 034-04; el θ por fase ya existe y no parece pedir nada al núcleo. |

### Spec 042 — Juntas, XFEM, leyes y modelo (24)

> **Hecha el 2027-01-02** (v0.0.213 a v0.0.217), en `spec/completed/042-juntas-xfem-leyes-y-modelo/`. Resuelve estas 24, las
> siete de la reproducción y REP-30, salvo la 031-05, que se cierra sin hacer. Deja abiertas de la 042-02 a la
> 042-05 (la 042-01 y la 042-06, resueltas en la v0.0.218 y la v0.0.219). VER-SLP-99 ya tiene su caso, el 101 (comparación).

| Id | Qué | Qué hacer |
|---|---|---|
| [003-08](pendientes.md#p-003-08) | Una mutación sobrevive en `pslg` | Buscar una geometría (vacío cuyo punto candidato caiga en un casquete de arco) que mate la mutación de pslg; si no existe, documentarla como equivalente. |
| [004-06](pendientes.md#p-004-06) | Un punto sobre la cuerda de un arco cuenta como fuera de la región | Aplicar el arreglo propuesto: contar el casquete del lado del arco cuando el punto cae sobre la cuerda; test con la asignación original del caso 007. |
| [006-01](pendientes.md#p-006-01) | Contorno externo automático | ¿Contorno externo automático con regla de tamaño propia y dicha? Recomiendo: sí, como ayuda opcional que avisa de que el tamaño no tiene fuente. |
| [006-05](pendientes.md#p-006-05) | Un tramo en común entre dos contornos | ¿Resolver un tramo común entre contornos como lado compartido en vez de rechazarlo? Recomiendo: sí; evita rechazos al dibujar e importar. Hacerlo en model/cuts.py con tests. |
| [008-04](pendientes.md#p-008-04) | Opciones de corte a tracción en Hoek-Brown | Hoek y Martin (2014) ya está conseguido. ¿Añadir el corte a tracción de Hoek-Brown según esa fuente, con un caso? Recomiendo: leerla primero; sí si da una regla explícita. |
| [012-07](pendientes.md#p-012-07) | Una mutación sin escribir | Escribir la mutación de los ids por su lugar en la huella de materials y un test que renombre un material de una tabla. |
| [015-03](pendientes.md#p-015-03) | La rigidez normal no lineal de Bandis | ¿Añadir kn(σn) de Bandis con JCZ ecs. 12.18–12.20, ya disponibles? Recomiendo: sí si es barato en Rust; si no, cerrar (ningún caso lo pide). |
| [016-06](pendientes.md#p-016-06) | La presión de agua en la interfaz | Añadir un test y un caso deducido (revestimiento circular con presión de agua exterior, Lamé) para la presión que el motor pone desde la 036 (D2). Ver 015-06. |
| [020-07](pendientes.md#p-020-07) | Propiedades variables | ¿Qué variaciones traer del núcleo? Recomiendo: DiscreteFunction y la distancia al talud (RF-6) con un caso sintético; φ, residual y HB variables, y E con consolidación, cerrar. |
| [020-10](pendientes.md#p-020-10) | Clavos (SLP-99) | ¿Qué spec cierra VER-SLP-99 (clavos en SSR)? Recomiendo: sí, un caso SSR con el bulón con interfaz de la 014, comparado con Slip2D. |
| [021-06](pendientes.md#p-021-06) | Malla mapeada: limitaciones | Añadir la razón de crecimiento por segmento y las ventanas en la malla mapped; el círculo de cuatro arcos queda resuelto con núcleo cuadrado (decirlo en la ayuda). |
| [022-03](pendientes.md#p-022-03) | Duncan-Chang: lo que no se trae | ¿Traer φ variable con σ3 (Duncan et al. 1980, págs. 30–31, ya disponible)? Recomiendo: sí; el módulo volumétrico en rotura, sin fuente, cerrar. |
| [022-08](pendientes.md#p-022-08) | Banco de ensayos: lo que falta | Añadir al banco el corte directo de junta (RF-7 de la 015, VER-JNT-22/23; el 032 ya lo hace fuera); el no drenado con u y guardar ensayos, decidir aparte. |
| [023-01](pendientes.md#p-023-01) | Variantes de Cam-Clay no hechas | ¿Cam-Clay original, G = g p0′ y M(θ)? Recomiendo: G = g p0′ sí (fuente ya está, §9.7.2); original y M(θ) cerrar salvo caso (Peric 2006 no está). |
| [024-07](pendientes.md#p-024-07) | Probeta con las dos direcciones en deformación | Comprobar con un test de la probeta a volumen constante si v0.0.138 lo resolvió; si sí, cerrar; si no, corregir. |
| [028-01](pendientes.md#p-028-01) | RF-5 hecho solo en parte: ningún test dinámico lleva bulones ni juntas (las juntas, resuelto en spec 036, v0.0.172: caso 093; los bulones, abierto) | Las juntas ya las cubre el caso 093 (036). Añadir un test de fase dinámica con bulones por el mismo camino del solve_stage. |
| [028-09](pendientes.md#p-028-09) | Historias en los revestimientos | ¿Historias en el tiempo de los esfuerzos de las vigas? Recomiendo: sí, no pide fuente y reutiliza el registro de historias de puntos. |
| [031-05](pendientes.md#p-031-05) | XFEM con cuadriláteros | ¿XFEM con Q4/Q8? Recomiendo: sí solo si se quiere coherencia con la 021; se probaría contra el mismo modelo en T6. Si no, cerrar. |
| [031-10](pendientes.md#p-031-10) | XFEM con el probabilístico y con los elementos infinitos | ¿Probabilístico y elementos infinitos con XFEM? Recomiendo: infinitos sí si es solo levantar la negativa con test; probabilístico no (puntos variables por elemento). |
| [031-11](pendientes.md#p-031-11) | RF-10: el SSR con XFEM no tiene test propio | Test del SSR con juntas XFEM comparando su factor con el de la misma junta conforme en la misma geometría (deben coincidir). |
| [036-08](pendientes.md#p-036-08) | La junta plástica junto a un elemento acoplado | ¿Junta plástica junto a elemento acoplado con la presión media de sus caras (de Borst 2017, pág. 13)? Recomiendo: sí, con un caso propio sencillo antes de VER-XFM-13. |
| [036-09](pendientes.md#p-036-09) | Contornos dinámicos sobre el lado de un elemento cortado | ¿Levantar la negativa de D6 con un reparto por partes como _cut_edge_forces? Recomiendo: sí, validado con la identidad junta cerrada igual a sin junta. |
| [036-10](pendientes.md#p-036-10) | XFEM con deformación térmica | ¿XFEM con deformación térmica? 036-12 ya se corrigió (v0.0.173). Recomiendo: sí, validado con la identidad expansión libre con junta cerrada igual a sin junta. |
| [037-08](pendientes.md#p-037-08) | Lo físico que falta en los diálogos | ¿En qué spec van muelles estáticos y cargas/restricciones nuevas? Recomiendo: una spec pequeña de muelles estáticos sobre NodeElement; comprobar si las juntas con agua ya las cubre la 036. |

### Spec 043 — Validación y banco (y el reparto de las 201 fichas) (21)

| Id | Qué | Qué hacer |
|---|---|---|
| [001-06](pendientes.md#p-001-06) | El resultado de Mohr-Coulomb depende del número de escalones | Buscar una fuente con criterio de independencia de escalones (no está en dSN ni Crisfield). Si no aparece, cerrar como limitación: cada caso fija sus escalones. Misma raíz que 007-05. |
| [002-05](pendientes.md#p-002-05) | Caso 003 a lo largo del radio, contra el medio infinito | Caso nuevo con el contorno esférico mucho más lejano, comparando σR, σt y ur de R = a a 5 m contra Lamé en medio infinito (VER-STR-09). |
| [007-05](pendientes.md#p-007-05) | El criterio de escalones no se cumple en el caso 002 con ψ = 0 | Recalcular la referencia del caso 002 con ψ = 0 con muchos más escalones (160–320) para ver si converge; si no, cerrar como hallazgo. Misma raíz que 001-06. |
| [010-05](pendientes.md#p-010-05) | VER-SLP-104 no sirve como validación | ¿Descartar SLP-104 y corregir la ficha (φ′ = 25°, psf)? Recomiendo: sí; buscar otro caso para PESO-SAT y AGUA-EXT solo si ningún caso cerrado los cubre ya. |
| [013-04](pendientes.md#p-013-04) | El momento del caso 025 es solo informativo | Comprobar la hipótesis calculando M del 025 con la curvatura (u″ + u)/R² de la ec. A.24b de Schwartz y Einstein (1980), que ya está; la decisión (M informativo) se mantiene. |
| [016-02](pendientes.md#p-016-02) | El SSR del caso 037, sin medir | ¿Medir el SSR del 037 cuando se corrija 016-01, o dejarlo cerrado como hallazgo (círculos A/B)? Recomiendo: medirlo tras 016-01 como comparación con Slip2D; si la cara de 39° domina, cerrar. |
| [017-05](pendientes.md#p-017-05) | El caso 041 (SLP-36), comparación incompleta | Medir el F de OGR Slip2D en el mismo modelo y reproducir el BrokenProcessPool con la malla de 8 ft (es un fallo, no se cierra). |
| [018-13](pendientes.md#p-018-13) | El caso 047 (SLP-67), en `PENDING` | Hacer el estudio de malla del 047 y meter su SSR en la suite como comparación; la diferencia del 6–14 % queda como hallazgo (Huang y Jia no publican ks ni θ(ψ)). |
| [020-05](pendientes.md#p-020-05) | El dominio del pseudoestático | Escribir la regla «cada caso con sismo mide su dominio» en la guía de casos de validación y cerrar; Kontoe et al. (2013) completo es opcional. |
| [021-01](pendientes.md#p-021-01) | Plasticidad con cuadriláteros | Repetir los casos ya validados de DP, HB, curva potencial y MC (Q4 axisimetría) con Q4/Q8 y abrir VALIDATED donde cumplan; arrastra 025-07. |
| [021-10](pendientes.md#p-021-10) | Casos del índice que nombran cuadriláteros | Revisar qué fichas EL-Q4/EL-Q8 cerraron las specs posteriores y cerrar las demás como «no lo necesitan por la física» o pasarlas a 021-01. |
| [022-01](pendientes.md#p-022-01) | Las zapatas 063 y 064 fuera de tolerancia | Correr las pruebas largas (063 r=3,4 con cuatro escalones; 064 r=4) y probar la hipótesis de K0; luego fijar malla o cerrar como hallazgo. Las mallas de 1970 quizá no existan. |
| [023-02](pendientes.md#p-023-02) | T3 y Q4, y ningún caso de contorno | ¿Un caso de contorno con Cam-Clay y T3/Q4? Recomiendo: sí, con un problema de Potts y Zdravković (1999), ya disponible; cubre también 024-03 (T3/Q4). |
| [025-07](pendientes.md#p-025-07) | Q8 con una matriz de Hoek-Brown | Tras abrir HB con Q8 (021-01), ensayar la roca diaclasada con matriz HB en Q8. |
| [025-08](pendientes.md#p-025-08) | Comparación entre la junta difuminada y la discreta | ¿Un caso de comparación (no validación) difuminada frente a discreta en la columna del 031/067? Recomiendo: sí, como comparación interna sin solución publicada, porque ambas ya existen. |
| [028-12](pendientes.md#p-028-12) | DYN-05, DYN-06 y DYN-07 | DYN-05 tiene solución analítica (Timoshenko modal, Chopra): hacer su caso. DYN-07 como comparación aproximada de 1 GDL. DYN-06 solo compara con MIDAS: cerrar. |
| [032-06](pendientes.md#p-032-06) | Página del caso 037 retenida | ¿Cambiar el nombre comercial en caso.md y en la clave de esperado.json del caso 037 por «el programa de referencia»? Recomiendo: sí; es un renombrado sin cambio de cifras. |
| [032-07](pendientes.md#p-032-07) | El banco sin correr: 19 casos «no medidos en esta versión» | Correr validacion/banco.py --jobs 8 con el registro cuando la máquina esté libre (no con otra suite en marcha) y regenerar las páginas; cubre también 033-02. |
| [032-08](pendientes.md#p-032-08) | Casos 037, 063 y 064 pendientes | ¿037, 063 y 064 siguen en PENDING como hallazgos aceptados? Recomiendo: sí, marcarlos en el registro como «hallazgo aceptado» con su motivo, en lugar de buscar una malla que no existe. |
| [033-18](pendientes.md#p-033-18) | Kersten (1949) sin leer a fondo | Leer Kersten (1949) en las páginas localizadas y comparar el caso 086 con sus ensayos; añadirlo a la ficha VER-THM-11. |
| [035-07](pendientes.md#p-035-07) | Requisitos no funcionales del borrador | Medir cancelación y tamaño de modelo.h5 con un transitorio de 4 años, comprobar que kelvin se convierte en un único sitio y testear el termosifón apagado; la nieve va con 035-08. |

### Spec 044 — Longitud de arco y la meseta de colapso (3)

| Id | Qué | Qué hacer |
|---|---|---|
| [007-01](pendientes.md#p-007-01) | Longitud de arco | ¿Control por longitud de arco? Recomiendo: sí, junto con 007-04; da el post-pico del ablandamiento (024) y la meseta de colapso. Spec propia. |
| [007-04](pendientes.md#p-007-04) | No converge sobre la meseta de colapso con flujo asociado y mallas finas | Fallo conocido: no converge en la meseta con mallas finas y flujo asociado. ¿Atacarlo (longitud de arco 007-01 o control por desplazamiento)? Recomiendo: sí, en la misma spec. |
| [011-06](pendientes.md#p-011-06) | La meseta de colapso con flujo asociado | Buscar fuente posterior a Clausen (2007) sobre la meseta de colapso con flujo asociado; los casos 008, 009, 013 y 014 cumplen con sus mallas actuales. Fallo conocido: no cerrar. |

### Spec 045 — Las leyes de Python a Rust (rama `dev/…`) (5)

| Id | Qué | Qué hacer |
|---|---|---|
| [020-01](pendientes.md#p-020-01) | La curva potencial en Rust | ¿Llevar la curva potencial a rust/? Recomiendo: sí, en una sola rama dev/ junto con las leyes PYTHON_ONLY (022-07, 023-05, 024-05, 025-05); el 055 tarda una hora. |
| [022-07](pendientes.md#p-022-07) | La anisótropa y Duncan-Chang en Rust | ¿Llevar los tipos 5 y 6 a rust/? Recomiendo: sí, en la misma rama dev/ que 020-01, 023-05, 024-05 y 025-05. |
| [023-05](pendientes.md#p-023-05) | Cam-Clay en Rust | ¿Llevar Cam-Clay (tipo 7) a rust/? Recomiendo: sí, en la rama dev/ común de las leyes PYTHON_ONLY. |
| [024-05](pendientes.md#p-024-05) | La ley en Rust y la tabla | ¿Tipo 8 a rust/ y ensanchar la tabla de 16 columnas? Recomiendo: sí, ensanchar una vez para 024-05 y 025-05 en la rama dev/ común. |
| [025-05](pendientes.md#p-025-05) | La ley en Rust | ¿Tipo 9 a rust/? Recomiendo: sí, en la rama dev/ común, con la tabla ensanchada de 024-05. |

### Spec 046 — HS-Small, y después Hardening Soil en Rust (3)

| Id | Qué | Qué hacer |
|---|---|---|
| [026-01](pendientes.md#p-026-01) | HS-Small (pequeñas deformaciones) | ¿Abrir una spec de HS-Small? Recomiendo: sí, la fuente (Benz 2007) ya es local y resolvería también la comparación 068 F (026-06). |
| [026-05](pendientes.md#p-026-05) | La ley en Rust y el rendimiento | ¿Llevar Hardening Soil (tipo 10) a rust/? Recomiendo: sí tras decidir HS-Small (026-01); además investigar el túnel c=10 kPa que no converge, fallo abierto. |
| [026-06](pendientes.md#p-026-06) | Comparación con los internos de Benz (068 F) | Misma raíz que 026-01: las tablas de Benz son de HS-Small. Recomiendo: resolverla dentro de la spec de HS-Small; sin ella, dejar como comparación. |

### Spec 047 — Cam-Clay con la consolidación acoplada (1)

| Id | Qué | Qué hacer |
|---|---|---|
| [023-03](pendientes.md#p-023-03) | Cam-Clay con otras funciones | ¿Cam-Clay con acoplamiento, SSR, infinitos y variaciones? Recomiendo: acoplamiento de la 019 sí (uso típico, con caso); SSR y el resto, cerrar. |

### Spec 048 — Desembalse rápido (espera las condiciones que cambian dentro de una fase, pedidas a OGR-Core) (1)

| Id | Qué | Qué hacer |
|---|---|---|
| [010-08](pendientes.md#p-010-08) | Desembalse rápido y exceso de presión por carga | ¿Hacer el desembalse rápido con el transitorio (018) y la consolidación (019) en vez de las funciones de equilibrio límite del núcleo? Recomiendo: sí, con VER-SLP-120 como caso. |

### Spec 049 — Exportar una fase al `.ogr` de OGR Slip2D (2)

| Id | Qué | Qué hacer |
|---|---|---|
| [004-01](pendientes.md#p-004-01) | Exportar una fase a OGR Slip2D | ¿Abrir una spec para exportar una fase al .ogr de Slip2D? Recomiendo: sí, es el intercambio natural de la suite (FEM frente a equilibrio límite). |
| [004-05](pendientes.md#p-004-05) | Lo que la apertura de un `.ogr` de Slip2D no trae | ¿Qué más traer del .ogr de Slip2D (grietas, soportes, sismo, búsquedas, curva potencial)? Recomiendo: soportes y sismo si tienen equivalente FEM; el resto cerrar (el informe ya lo dice). |

### Spec 050 — Cargas y nivel de agua como variables aleatorias (1)

| Id | Qué | Qué hacer |
|---|---|---|
| [027-02](pendientes.md#p-027-02) | Variables no admitidas | ¿Qué variables aleatorias añadir (cargas, agua, soportes, geometría, campos)? Recomiendo: cargas y nivel de agua con caso Monte Carlo propio; campos aleatorios solo con fuente. |

### Spec 051 — Instaladores, al final de todo (3)

| Id | Qué | Qué hacer |
|---|---|---|
| [032-02](pendientes.md#p-032-02) | Instaladores en pausa | ¿Cuándo se reanudan los instaladores? Recomiendo: al cerrar el resto de pendientes, en una tanda con 032-03 y 032-04, porque packaging/ y release.yml ya están escritos. |
| [032-03](pendientes.md#p-032-03) | El `.msi` tiene dos comprobaciones pendientes | ¿Idioma del .msi? Recomiendo: español, como la interfaz. Después, correr check_installers.py --scope user --only msi en un terminal normal para (a). Va con 032-02. |
| [032-04](pendientes.md#p-032-04) | macOS y Linux sin correr en la CI | ¿Lanzar release.yml a mano (sin etiqueta) para probar .pkg/.deb/.rpm? Recomiendo: sí, a mano, al reanudar instaladores (032-02); macOS sin máquina como en la 027. |

### La reproducción de los ejemplos (2026-12-17)

La reproducción a mano de los ejemplos y casos de verificación del programa de referencia
(`Referencias/Ejemplos/2026_12_17_Reproduccion_RS2/00_NECESIDADES.md`, fuera del repositorio) encontró 30 cosas sin
entrada. Van a `pendientes.md` como REP-01 a REP-30 y a estas specs (propuesta de la reproducción, §8):

| Spec | Lo que recoge |
|---|---|
| 038 | [REP-01](pendientes.md#p-rep-01) a [REP-09](pendientes.md#p-rep-09): fallos de código (el SSR, el proceso, el mallador), la validación que no ve lo que el cálculo rechaza, el SSR que toma un fallo local por rotura, y la asignación «solo esta fase» que da un F equivocado sin avisar. Además, SLP-46 y EJ-UNS-01 como modelos de prueba de 016-01 (también falla con c = 1–3 kPa) y Hoek-Brown frágil con m_g = 0 (STR-03) |
| 040 | [REP-10](pendientes.md#p-rep-10) (las unidades de la variación con la profundidad: cambia el resultado), [REP-15](pendientes.md#p-rep-15) a [REP-25](pendientes.md#p-rep-25) (la interfaz, por temas) |
| 041 | [REP-29](pendientes.md#p-rep-29) |
| 042 | [REP-11](pendientes.md#p-rep-11) a [REP-14](pendientes.md#p-rep-14) (restricciones y juntas por defecto), [REP-26](pendientes.md#p-rep-26) a [REP-28](pendientes.md#p-rep-28) |
| decide la propietaria | [REP-30](pendientes.md#p-rep-30) (gravedad con superficie real en axisimetría; la 010, D6, la excluye) |

**Dos entradas cerradas el 2026-12-17 porque «ningún caso lo pide» tienen ahora un caso, y un caso pide algo sin entrada**. Una spec cerrada no
se reabre: si la propietaria las quiere, entran como entradas nuevas en la spec que se dice, que las lleva en sus
dudas:
- [018-08](pendientes.md#p-018-08), empezar un transitorio desde un nivel freático (EJ-UNS-01), en la 041;
- [029-04](pendientes.md#p-029-04), convección en un nudo con perímetro (EJ-THM-01), en la 041;
- el material propio de los elementos infinitos (I-19, STR-03), en la 042. La reproducción lo atribuía a
  [016-07](pendientes.md#p-016-07) y [016-11](pendientes.md#p-016-11), pero esas son el elemento infinito de orden
  superior y los casos dejados fuera: si se quiere, es una entrada nueva.

**Las carpetas de las specs 038 a 051** se montaron el mismo día en `spec/features/`, cada una con `spec.md`,
`plan.md` y `tasks.md` en borrador, para resolverlas una a una en sesiones aparte (decisión de la propietaria del
2026-12-17). La 038 tiene D1–D20 aprobadas; las demás llevan sus decisiones para el OK al abrirlas.

**Lo que encontraron los borradores** (2026-12-17), para cuando se abra cada spec:
- **REP-27 (las fases con un pilote o una interfaz)**: es un fallo de la spec 016, ya cerrada.
  `model/stages.py`, `_each_stage_table`, no alarga lo instalado de pilotes e interfaces, así que con uno de ellos
  no se puede añadir ni borrar una fase. La 040 (D17) y la 042 lo recogen las dos. Por la regla de `AGENTS.md`,
  propongo una **versión puntual** antes de ellas.
- **REP-29 son solo rótulos**: el caudal ya es el del anillo entero (017, D2, caso 039). Está en la 041 y la 040
  lo menciona.
- **REP-14 no es del motor**: el modelo de XFM-15 solo fija y, y entero puede deslizar en x. Lo que engaña es el
  texto del aviso. Está en la 042.
- **I-60 no es 034-04 ni 034-05**: es la regla de la 018, D3, la retención exigida en todo transitorio. **018-08
  no necesita el núcleo**: ya se pasa `initial_head` por nudo. Las dos van en las dudas de la 041.
- **Ya hechas o casi**:
  - INF-02 (la CI por plataforma), 022-02 (el «Seguimiento») y 004-05 (lo que trae la apertura del `.ogr`,
    menos los soportes);
  - 018-15 en parte (`Model.time_unit`, de la 037);
  - 024-07 probablemente (v0.0.138);
  - 021-06 (`graded_radii`).

  Lo dicen sus specs (039, 042, 049 y 040), y cada una se cierra con el OK al abrirla.
- **La 044 puede no arreglar la meseta**: los casos ya van con el asiento impuesto, donde la longitud de arco no
  aporta (011, D26). Su D2 pide un prototipo antes de programar.
- **Demasiado grandes para una sesión**: la 040 (propone 040a a 040d) y la 042 (tres sesiones, o partirla).
- **La tabla de 16 columnas** no basta para la 024: la 045 propone 24 columnas más un vector aparte para las
  tablas de la 024 y la 025.

### La reproducción, terminada (2026-12-29)

El lote del programa de referencia terminó el 2026-12-29, con 681 de los 690 modelos completos. El análisis de sus
datos está en [`analisis-reproduccion-2026-12-29.md`](analisis-reproduccion-2026-12-29.md), y con él se completaron
los borradores 038 a 051, cada uno con párrafos marcados «Completado con la reproducción terminada (2026-12-29, sin
aprobar)». Ninguna spec se ha resuelto.

**Entradas nuevas en `pendientes.md`**:

| Spec | Lo que recoge |
|---|---|
| 038 | [REP-31](pendientes.md#p-rep-31): el SSR puede tomar por rotura llegar al tope de iteraciones (SLP-12, SLP-18) |
| 052 (nueva) | [REP-32](pendientes.md#p-rep-32) a [REP-39](pendientes.md#p-rep-39): investigar, sin tocar el motor, lo que la reproducción dejó sin explicar: los 11 SRF en duda, los avisos de convergencia, STR-31, THM-01, XFM-15, el manual frente al modelo distribuido, el traductor y la cota superior de EJ-UNS-01 |

**Spec nueva**: la **052, contraste con la reproducción** (`spec/features/052-contraste-con-la-reproduccion/`), en
borrador. Se abre antes de cerrar la 043, porque sus conclusiones deciden qué fichas del reparto pasan de «en duda» a
«con caso».

**Lo que cambia en todos los borradores**:
- La carpeta de la reproducción se llama ahora `Referencias/Ejemplos/2026_12_17_Reproduccion_RS2`.
- Las versiones se numeran al abrir cada spec, a partir de la que tenga `main` ese día. Las que la 038 tenía fijadas
  (v0.0.179 a v0.0.182) ya estaban usadas.
- El núcleo fijado es `ogr-core` v0.2.36, tanto en FEM2D, desde la v0.0.181, como en Slip2D.

**Decididas el 2026-12-29 por encargo de la propietaria** (§7 del análisis, con el porqué):
- **D-A**: la carpeta se sigue citando por su ruta, como la única cita permitida.
- **D-B**: la 052 va como spec propia, abierta antes de cerrar la 043.
- **D-C**:
  - 018-08: el inicio desde un nivel freático entra en la 041 (D18); el campo por material sigue cerrado.
  - 029-04 sigue cerrada; EJ-THM-01 se mide en la 041 con los tubos como huecos (D19, T24).
  - I-19 queda fuera: el material distinto de STR-03 va a REP-37 (052).

## 2. Las decisiones de la propietaria

Cada fila lleva la pregunta y mi recomendación. Basta con contestar «de acuerdo salvo …».

### 2.a. Recomiendo no hacerlo y cerrarla (102)

**Motor** (4)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [007-02](pendientes.md#p-007-02) | El tamaño automático del incremento no tiene valores por defecto | ¿Fijar valores por defecto propios para el tamaño automático de Crisfield? Recomiendo: no; mantener el modo programado por defecto y exigir el mínimo. Cerrar. |
| [007-03](pendientes.md#p-007-03) | Rigidez añadida en las direcciones singulares (Clausen 2007, cap. 8) | ¿Probar la rigidez añadida de Clausen (2007, cap. 8)? Recomiendo: no salvo un caso que no converja con búsqueda lineal; la fuente dice que falta trabajo. |
| [011-03](pendientes.md#p-011-03) | La relajación a carga constante, sin la fuente del método | ¿Basta la identidad de cierre (D18) sin la fuente primaria? Recomiendo: sí, cerrar; pedir Zienkiewicz y Cormeau (1974) solo junto con 011-02. |
| [011-08](pendientes.md#p-011-08) | El tope de relajaciones en el SSR y su coste | ¿Bajar el tope N_r = 1000 del SSR regularizado? Recomiendo: mantener 1000 (Griffiths y Lane), pues un tope menor cambia el criterio; el coste se dice con el resultado. |

**Rust** (4)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [001-01](pendientes.md#p-001-01) | Paralelismo del motor en hilos (rayon) | ¿Paralelizar el motor en hilos? Recomiendo: no; con faer varios hilos van más lentos y el SSR ya reparte en procesos. Cerrar con la decisión. |
| [002-03](pendientes.md#p-002-03) | El bucle global en Rust (P4) | ¿Llevar el bucle global a Rust? Recomiendo: no; el perfil da como mucho un 14 % (SuperLU domina, 011 D9). Cerrar con la decisión. |
| [TRA-01](pendientes.md#p-tra-01) | Métodos explícitos (diferencias finitas, elementos discretos) | ¿Abrir métodos explícitos (diferencias finitas, discretos)? Recomiendo: no; cerrar como horizonte del ADR-0001, fuera del alcance de un programa de elementos finitos implícito. |
| [011-11](pendientes.md#p-011-11) | Lo que el solver no adoptó | ¿Bucle a Rust, Newton modificado, hilos, Cholesky? Recomiendo: no; cerrar con D6–D10 (≤14 % de ganancia, cambia el criterio); reabrir si un perfil nuevo lo pide. |

**Flujo y agua** (14)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [010-06](pendientes.md#p-010-06) | Interpoladores de Chugh y de Chugh modificado (el defecto del programa de referencia) | ¿Buscar la fuente de Chugh y pedirlo al núcleo? Recomiendo: no; ningún caso lo pide y TPS e IDW bastan. Cerrar. |
| [010-07](pendientes.md#p-010-07) | Succión: presión negativa sobre el nivel (u ≥ 0, `allow_suction` rechazado) | ¿Llevar el χ de Bishop (018) a superficies y rejilla de la 010? Recomiendo: no; quien quiera succión usa el método fem; u ≥ 0 es conservador. Cerrar. |
| [017-06](pendientes.md#p-017-06) | La permeabilidad variable en el espacio (PERM-VAR) | ¿Campo de permeabilidad variable en el espacio sin referencia? Recomiendo: no; los materiales por capas lo cubren; cerrar EJ-SEE-03/04 por esa vía. |
| [017-10](pendientes.md#p-017-10) | Drenes y pozos | ¿Drenes y pozos? Recomiendo: no, salvo que se abra XFM-13; unir con 019-09 y 036-02 en una sola entrada. |
| [017-12](pendientes.md#p-017-12) | Permeabilidad función de la deformación | ¿Permeabilidad función de la deformación sin referencia (EJ-SEE-02)? Recomiendo: no; cerrar hasta que aparezca un caso con referencia. |
| [017-13](pendientes.md#p-017-13) | `TI-GRAV` con un material de flujo que pesa saturado | ¿TI-GRAV con la superficie real del flujo? Recomiendo: no; mantener la negativa con su motivo y cerrar (ningún caso lo pide). |
| [018-07](pendientes.md#p-018-07) | χ solo en los materiales del método `fem` | ¿Succión en los métodos que no son fem? Recomiendo: no; sin flujo no hay campo de succión; cerrar como decisión de diseño (D8). |
| [018-08](pendientes.md#p-018-08) | El campo inicial por material | ¿Pedir a OGR-Core el campo inicial por material? Recomiendo: no mientras ningún caso lo pida; el estacionario de la primera fase lo cubre; cerrar. |
| [018-10](pendientes.md#p-018-10) | Un dominio del flujo que cambia con el tiempo | ¿Dominio de flujo que cambia entre fases de un transitorio? Recomiendo: no mientras ningún caso lo pida; mantener la negativa y cerrar. |
| [018-11](pendientes.md#p-018-11) | Otras cosas fuera de alcance | Comprobar si hielo/térmico (033–035) y TER-SEB (balance de Saito-Šimůnek, 035) ya lo cubren y cerrar esas partes; ¿el resto? Recomiendo: cerrar sin caso. |
| [019-06](pendientes.md#p-019-06) | Transitorio de la 018 y consolidación en el mismo modelo | ¿Transitorio de la 018 y consolidación en el mismo modelo? Recomiendo: no; el flujo acoplado es la consolidación; mantener la negativa y cerrar. |
| [019-08](pendientes.md#p-019-08) | Cargas no lineales en el tiempo dentro de una fase | ¿Cargas no lineales en el tiempo dentro de una fase de consolidación? Recomiendo: no mientras ningún caso lo pida; varias fases con rampas ya lo aproximan. |
| [019-11](pendientes.md#p-019-11) | Permeabilidad intrínseca y almacenamiento derivado de la elasticidad | ¿Permeabilidad intrínseca con viscosidad? Recomiendo: no, salvo acoplamiento con la temperatura; el almacenamiento elástico va con 018-04. |
| [019-13](pendientes.md#p-019-13) | Restricciones de la fase acoplada | ¿Levantar restricciones de la fase acoplada? Recomiendo: cerrar la del T3 (LBB, correcta) y las juntas; Q8/Q4 acoplado solo con fuente (Lewis y Schrefler) si se quiere la malla mapeada. |

**Térmico** (9)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [029-09](pendientes.md#p-029-09) | Capacidad en tabla | ¿Capacidad ρc(T) en tabla? Ningún caso la pide. Recomiendo: cerrar; si se quiere, es interpolación sencilla con test propio. |
| [029-13](pendientes.md#p-029-13) | Nudos sin temperatura | ¿Temperatura en nudos propios de revestimientos e infinitos? Recomiendo: cerrar; la 030 ya toma la del nudo de la malla en su sitio y ningún caso lo pide. |
| [030-02](pendientes.md#p-030-02) | α anisótropo | ¿Dilatación anisótropa (ZT 4.29-4.31)? Recomiendo: cerrar; ningún caso la pide. Si se quiere, su test analítico (expansión libre) es trivial. |
| [033-08](pendientes.md#p-033-08) | Levantamiento por helada y α del hielo | ¿Levantamiento por helada y α con el hielo, sin fuente ni caso? Recomiendo: no; cerrar como fuera de alcance (es un modelo de segregación entero, coste L). |
| [033-11](pendientes.md#p-033-11) | Calor latente de vaporización, sales e histéresis | ¿Calor latente de vaporización, sales e histéresis sin fuente ni caso? Recomiendo: no; cerrar como fuera de alcance. |
| [033-16](pendientes.md#p-033-16) | Agua y hielo solo en los materiales del terreno | ¿Agua y hielo en revestimientos, sin fuente ni caso? Recomiendo: no; cerrar. La parte «la junta no aísla» ya la resolvió la 035 (v0.0.166–0.0.167). |
| [034-01](pendientes.md#p-034-01) | Convección natural (duda 2) | ¿Abrir spec de convección natural con petición de flotabilidad a OGR-Core? Recomiendo: no; un solo caso cualitativo con parámetros ajustados no lo justifica; cerrar. |
| [034-02](pendientes.md#p-034-02) | Bloqueo de los poros por el hielo (duda 3) | ¿Spec propia de bloqueo por hielo, con petición a OGR-Core (kr por elemento y acoplamiento en dos sentidos)? Recomiendo: aplazar hasta tener un caso que cierre; fuentes ya hay. |
| [035-11](pendientes.md#p-035-11) | La evaporación calculada, las emisividades por fórmula y Monin-Obukhov | ¿Emisividades por fórmula y Monin-Obukhov sin caso, y evaporación que pide flujo acoplado? Recomiendo: no; cerrar hasta que un caso lo pida. |

**Juntas, XFEM y sostenimiento** (12)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [013-02](pendientes.md#p-013-02) | Tipos y opciones de revestimiento fuera (RF-10) | ¿Pretensado, holgura, propiedades por fase, hormigón armado, cercha de cable? Recomiendo: no; ningún caso los pide y dos no tienen fuente. Cerrar. |
| [013-03](pendientes.md#p-013-03) | Sin residual en las capas; cortante elástico | ¿Residual y cortante plástico en las capas? Recomiendo: no; ningún caso lo pide y Owen y Hinton (1980) falta. Cerrar. |
| [014-01](pendientes.md#p-014-01) | El cable de cordón simple (RF-4) | ¿Bulón de cable de cordón simple (Moosavi 1997, tesis)? Recomiendo: no; ningún caso lo pide y los cuatro tipos bastan. Cerrar. |
| [014-05](pendientes.md#p-014-05) | La interacción bulón-junta (Dight 1982) | ¿Interacción bulón-junta (Dight 1982)? Recomiendo: no; aplazado ya en 015 y 031, ningún caso lo pide y falta la fuente. Cerrar. |
| [014-07](pendientes.md#p-014-07) | Sin residual en la interfaz; acero sin límite a compresión | ¿Residual de adherencia y límite del acero a compresión? Recomiendo: no; ni fuente ni caso. Cerrar. |
| [015-07](pendientes.md#p-015-07) | Juntas en axisimetría | ¿Juntas en axisimetría sin caso que las pida? Recomiendo: no; cerrar como limitación dicha (el rechazo ya existe) y reabrir si llega un caso. |
| [015-11](pendientes.md#p-015-11) | Limitaciones que quedan dichas | ¿Corregir la carga puntual sobre copias y el revestimiento en el extremo de junta? Recomiendo: no; dejarlas como limitación con un aviso en la validación del modelo; ningún caso lo pide. |
| [015-15](pendientes.md#p-015-15) | La reducción de Barton-Bandis en el SSR sin fuente; el tope de 70° para Slip2D | ¿Pedir el tope de 70° a OGR-Core? Recomiendo: no desde FEM2D (es cosa de Slip2D); la reducción tan φ/F queda dicha con el resultado; cerrar. |
| [020-11](pendientes.md#p-020-11) | Geosintéticos con grieta | ¿Casos de grieta con geosintético (SLP-90)? Recomiendo: no; SLP-90 está «sin documentar cómo se modela» (020-09). Cerrar. |
| [031-04](pendientes.md#p-031-04) | XFEM en axisimetría | ¿XFEM en axisimetría? Recomiendo: no; cerrar con la negativa, como las juntas de la 015 (D14), sin caso que lo pida. |
| [031-13](pendientes.md#p-031-13) | Hallazgo de la red: el extremo cerrado de la conforme frente al abierto de la XFEM | ¿Qué hacer con la diferencia del 24 % (extremo cerrado conforme frente a abierto XFEM)? Recomiendo: documentarla en la ayuda y cerrar. |
| [036-06](pendientes.md#p-036-06) | La junta «seca» | ¿Junta «seca» en totales sin fuente, solo por una comparación (VER-XFM-12)? Recomiendo: no; cerrar. |

**Dinámico** (5)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [019-15](pendientes.md#p-019-15) | Dinámico y licuefacción | ¿Spec propia de licuefacción y no drenado dinámico (VER-DYN-18)? Recomiendo: no por ahora; si sí, primero fuente (p. ej. Beaty y Byrne 2011, UBCSand) y caso. |
| [020-04](pendientes.md#p-020-04) | Alcance del sismo | ¿Ampliar el sismo pseudoestático a cargas, estructuras y agua (hidrodinámica, exceso de presión)? Recomiendo: no sin un caso que lo pida; cerrar como limitación dicha. |
| [020-12](pendientes.md#p-020-12) | Sismo dinámico, acelerogramas y Newmark | ¿Newmark en FEM2D? Recomiendo: no, es de equilibrio límite (Slip2D); el filtro y la corrección de línea base del registro sí, con fuente (Boore y Bommer 2005). |
| [028-02](pendientes.md#p-028-02) | Licuefacción | ¿Abrir una spec de licuefacción (no drenado en dinámico)? Recomiendo: no por ahora; solo con fuente de ley (p. ej. PM4Sand o UBCSAND) y VER-DYN-18 reproducible. |
| [028-08](pendientes.md#p-028-08) | Grandes deformaciones | ¿Dinámico con grandes deformaciones? Recomiendo: no; cerrar como fuera de alcance, sin fuente ni caso y con coste muy alto. |

**Leyes y SSR** (24)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [002-01](pendientes.md#p-002-01) | K variable con la profundidad en la tensión gravitatoria | ¿Admitir K(z) en el campo gravitatorio como definición propia sin fuente? Recomiendo: no hasta que un caso lo pida; cerrar como fuera de alcance. |
| [004-04](pendientes.md#p-004-04) | Tensión de campo propia de cada material y tensiones residuales | ¿Campo inicial por material y tensiones residuales? Recomiendo: no hasta que un caso lo pida; cerrar como fuera de alcance. |
| [008-01](pendientes.md#p-008-01) | Una ley de usuario cargada desde código externo | ¿Ley de usuario cargada desde código externo? Recomiendo: no; pide ABI, frontera de seguridad y licencia, y ningún caso lo pide. Cerrar. |
| [008-02](pendientes.md#p-008-02) | Convertir una envolvente no lineal (curva potencial) a Hoek-Brown generalizado | ¿Convertir la curva potencial a Hoek-Brown generalizado? Recomiendo: no; la 020 dice que no sirve para el SSR. Cerrar salvo que SLP-31 lo exija. |
| [008-06](pendientes.md#p-008-06) | La caída frágil: sin algoritmo con fuente, y el resultado depende de la malla | ¿Regularizar la caída frágil (dependencia de la malla) con una fuente nueva, o cerrarla como limitación dicha con su aviso? Recomiendo: cerrar; regularizar sería spec propia. |
| [009-06](pendientes.md#p-009-06) | Reglas propias sin fuente en el SSR | ¿Aceptar D5, D10 y D12 como reglas propias dichas con el resultado? Recomiendo: sí y cerrar; antes mirar si Zhang et al. (2022), ya leído en la 020, sostiene D5. |
| [011-05](pendientes.md#p-011-05) | Hoek-Brown y los materiales con caída frágil, sin camino regularizado | ¿Camino regularizado para Hoek-Brown y caída frágil? Recomiendo: no ahora; ningún caso lo pide y el rechazo (E3) avisa; cerrar salvo que aparezca fuente viscosa de HB. |
| [011-10](pendientes.md#p-011-10) | Un resultado único con ψ < φ, y otros modelos | ¿Abrir una spec de regularización (Cosserat, no local) y longitud de arco? Recomiendo: no; cerrar como fuera de alcance, la dependencia de la malla con ψ < φ ya se dice. |
| [019-05](pendientes.md#p-019-05) | SSR no drenado o sobre una fase acoplada | ¿SSR sobre una fase acoplada sin validación? Recomiendo: no; basta el SSR sobre la fase estática posterior con el exceso congelado; cerrar. |
| [020-02](pendientes.md#p-020-02) | Otras formas de grieta | ¿Otras formas de grieta? Recomiendo: no; la discreta ya se dibuja como junta (decirlo en la ayuda) y la franja sustituida es otro modelo. Cerrar. |
| [020-06](pendientes.md#p-020-06) | c y W de la curva potencial | ¿Curva potencial con c≠0 o W≠0? Recomiendo: no; comprobar que al abrir el .ogr se avisa de que llega elástico y cerrar. |
| [020-08](pendientes.md#p-020-08) | Otros criterios de equilibrio límite | ¿Traer SHANSEP, Barton-Bandis, hiperbólico, razón vertical y función por puntos? Recomiendo: no, cero casos y son de equilibrio límite; cerrar (SHANSEP solo si un caso lo pide). |
| [022-04](pendientes.md#p-022-04) | Duncan-Chang con otras funciones | ¿Duncan-Chang con SSR, no drenado, consolidación, infinitos y variaciones? Recomiendo: no, sin fuente ni caso; cerrar como negación dicha. |
| [022-05](pendientes.md#p-022-05) | Otras elasticidades no lineales y viscoelásticas | ¿Otras elasticidades no lineales y viscoelásticas de T07a §3? Recomiendo: no, sin caso ni fuente; cerrar. |
| [022-06](pendientes.md#p-022-06) | Anisotropía: lo que falta | ¿Plasticidad anisótropa, orientación por punto y combinaciones? Recomiendo: no, ningún caso lo pide y la 025 cubre la resistencia por planos; cerrar. |
| [023-06](pendientes.md#p-023-06) | Casquete común con la 024 y la 026 | ¿Pieza común de elástica volumétrica y endurecimiento con la 026? Recomiendo: no, cerrar; reabrir si surge un tercer uso. |
| [023-07](pendientes.md#p-023-07) | Sustepping de Sloan | ¿Sustepping de Sloan (1987)? Recomiendo: no, sin tangente consistente y Borja basta; cerrar. |
| [024-02](pendientes.md#p-024-02) | Mecanismos y elasticidades no hechos | ¿Casquete, corte a tracción, MC con casquete y otras elasticidades? Recomiendo: no, Hardening Soil de la 026 ya trae casquete; cerrar. |
| [024-03](pendientes.md#p-024-03) | La ley con otras funciones | ¿La ley con SSR, acoplamiento y variaciones? Recomiendo: no, sin fuente; T3/Q4 junto con el caso de contorno de 023-02. |
| [025-01](pendientes.md#p-025-01) | Rigidez propia de los planos | ¿Rigidez propia de los planos (kn, ks, JCZ cap. 12)? Recomiendo: no, sin caso; cerrar. |
| [025-02](pendientes.md#p-025-02) | Otros criterios | ¿Criterios anisótropos de T07c §5 y junta hiperbólica? Recomiendo: no, sin caso ni fuente (Mercer 2012, 2013); cerrar. |
| [025-03](pendientes.md#p-025-03) | Orientación, axisimetría, agua y más familias | ¿Orientación por buzamiento, axisimetría, agua en planos, más de 3 familias? Recomiendo: no, ningún caso lo pide; cerrar. |
| [025-04](pendientes.md#p-025-04) | La ley con otras funciones | ¿Roca diaclasada con acoplamiento, viscoso de la 011 y camino regularizado? Recomiendo: no sin caso; cerrar. |
| [026-09](pendientes.md#p-026-09) | Modelo de usuario cargado desde código externo | ¿Cargar leyes de usuario desde código externo (RF-8 de la 008)? Recomiendo: no; cerrar como fuera de alcance (seguridad, mantenimiento y validación imposibles). |

**Malla, modelo e intercambio** (9)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [003-01](pendientes.md#p-003-01) | Malla radial alrededor de un hueco elíptico | ¿Malla radial para un hueco elíptico? Recomiendo: no; el mallador de calidad ya malla elipses y ningún caso lo pide. Cerrar. |
| [003-02](pendientes.md#p-003-02) | Refinamiento adaptativo por estimación de error | ¿Refinamiento adaptativo por error (SPR como estimador)? Recomiendo: no ahora; dos specs lo dejaron fuera y ningún caso lo pide. Si se quiere, spec propia. |
| [003-03](pendientes.md#p-003-03) | Suavizado y mallas anisótropas | ¿Suavizado y mallas anisótropas? Recomiendo: no; ningún caso lo pide. Cerrar como fuera de alcance. |
| [004-03](pendientes.md#p-004-03) | Condiciones y cargas por nudo | ¿Condiciones y cargas por nudo de la malla? Recomiendo: no; se perderían al remallar y ningún caso lo pide. Cerrar. |
| [006-03](pendientes.md#p-006-03) | Mallas por regiones avanzadas, e importar o exportar de programas ajenos a la suite | ¿Mallas por regiones avanzadas e intercambio con programas ajenos? Recomiendo: no; cerrar salvo que se pida un formato concreto. |
| [010-10](pendientes.md#p-010-10) | Lo que la apertura de un `.ogr` de Slip2D no trae | ¿Traer del .ogr de Slip2D filtración por nudo, desembalse, B-bar, transitorio, φb? Recomiendo: no; ningún caso lo pide y D3 ya avisa de lo que no trae. Cerrar. |
| [014-08](pendientes.md#p-014-08) | Un patrón de soportes común sobre polilíneas | ¿Proponer a OGR-Core un patrón de soportes común sobre polilíneas? Recomiendo: no hasta que Slip2D lo pida; cerrar. |
| [021-02](pendientes.md#p-021-02) | Lo que se niega con cuadriláteros | ¿Abrir cuadriláteros a juntas, estructuras, flujo y consolidación? Recomiendo: no, la malla mapeada con T6 lo cubre; cerrar. El flujo pediría Q4/Q8 a OGR-Core. |
| [021-04](pendientes.md#p-021-04) | Mezcla de triángulos y cuadriláteros | ¿Mezclar tipos de elemento en un modelo? Recomiendo: no, sin caso y obliga a cambiar la interfaz de variantes (k fija); cerrar. |

**Interfaz y resultados** (5)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [006-10](pendientes.md#p-006-10) | La cola de cálculos | ¿Hace falta una cola real de cálculos? Recomiendo: no por ahora; si se quiere, pedirla a OGR-Core (hoy rechaza con Busy). Cerrar con job_list. |
| [006-12](pendientes.md#p-006-12) | Propuestas a OGR Slip2D | ¿Llevar a la sesión de Slip2D las propuestas de paleta y puntos relativos y polares? Recomiendo: entregarlas y cerrarlo aquí; no es trabajo de FEM2D. |
| [025-09](pendientes.md#p-025-09) | Postproceso y núcleo | ¿Dibujar los planos de las familias en el postproceso y armonizar Barton-Bandis? Recomiendo: no armonizar (dos métodos, dicho) y dibujar los planos solo si se pide; cerrar. |
| [037-06](pendientes.md#p-037-06) | Imprimir y *Page Setup* | ¿Imprimir y Page Setup? Recomiendo: no; exportar a PNG y copiar bastan; cerrar. |
| [037-07](pendientes.md#p-037-07) | Animación y vídeo; perfil de suelo y sondeos; árbol del proyecto | ¿Animación y vídeo, perfil de suelo y sondeos, árbol del proyecto? Recomiendo: no; cerrar. El DXF real ya está en model/import_dxf.py. |

**Validación** (8)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [005-04](pendientes.md#p-005-04) | Superconvergencia de la recuperación no asegurada | ¿Usar los puntos óptimos de Z&T para el SPR? Recomiendo: no tocar la regla del motor (002 D1); cerrar como hallazgo y no afirmar superconvergencia. |
| [011-07](pendientes.md#p-011-07) | La malla del caso 013, como opción | ¿Pasar el caso 013 a 0.25 m (+1.096 %)? Recomiendo: no; cumple con 0.5 m (+1.884 %) y cambiar la malla es cambiar el caso; dejar la opción anotada. |
| [012-06](pendientes.md#p-012-06) | Casos con fases que piden otras specs | ¿Construir VER-JNT-21 como comparación? Recomiendo: no y cerrar; EXC-01 (026 D24), XFM-16 (031) y SEE-02 (sin referencia) ya están descartados. Duplica 013-08 y 014-04. |
| [028-13](pendientes.md#p-028-13) | DYN-16 y DYN-17 | DYN-16 (DEEPSOIL) y DYN-17 (FLAC) solo comparan con otros programas. ¿Hacer comparaciones leídas en figuras? Recomiendo: no; cerrar como no validables. |
| [033-14](pendientes.md#p-033-14) | Ejemplos EJ-THM-01 y EJ-THM-02 | ¿Montar EJ-THM-01 y -02 como ejemplos sin criterio? Recomiendo: no como validación; montarlos solo como tutoriales si sirven al usuario, si no cerrar. |
| [034-06](pendientes.md#p-034-06) | Ejemplos EJ-THM-03, -04 y -05 | ¿Montar EJ-THM-03, -04 y -05 sin referencia? Recomiendo: no; cerrar (EJ-THM-04 depende además de 034-02). |
| [035-06](pendientes.md#p-035-06) | Ejemplos EJ-THM-07 y -08 | ¿Montar EJ-THM-07 y -08 sin referencia («ninguna validación posible»)? Recomiendo: no; cerrar. |
| [035-13](pendientes.md#p-035-13) | Los casos de los contornos especiales que no se montan | ¿Aceptar comparaciones con datos digitalizados de gráficas para VER-THM-10, -13, -14? Recomiendo: no; cerrar esas fichas y EJ-THM-07/-08 como no validables. |

**Operativo** (8)

| Id | Qué | Pregunta y recomendación |
|---|---|---|
| [INF-06](pendientes.md#p-inf-06) | Ajustes del repositorio y la receta del README sin probar | ¿Activar delete_branch_on_merge? Recomiendo: no hace falta (commits directos en main). La receta del README, probarla en la próxima máquina limpia o cerrarla. |
| [006-04](pendientes.md#p-006-04) | El servidor MCP sin OAuth | ¿OAuth en el servidor MCP? Recomiendo: no; el servidor es local por stdio y OAuth solo tiene sentido con transporte HTTP. Cerrar. |
| [032-09](pendientes.md#p-032-09) | Dos modelos de ayuda en la suite | ¿Un solo modelo de ayuda en la suite? Recomiendo: mantener la ayuda local sin red en FEM2D (funciona sin conexión) y cerrar; unificar con la web es trabajo de la web. |
| [032-10](pendientes.md#p-032-10) | Las ruedas no se publican en el índice de Python | ¿Publicar en PyPI? Recomiendo: no ahora; cerrar como fuera de alcance hasta que ogr-core y ogr-gui se publiquen (petición a sus sesiones). |
| [032-11](pendientes.md#p-032-11) | El empaquetado se repite en cada programa | ¿Pieza común de empaquetado? Recomiendo: no desde FEM2D; si los programas Block traen instalador (tercer programa, criterio de D2), proponerlo a OGR-Core; si no, cerrar. |
| [032-13](pendientes.md#p-032-13) | Firmar y notarizar | ¿Firmar y notarizar (cuentas de pago Microsoft y Apple)? Recomiendo: no por ahora; cerrar como fuera de alcance, el README ya explica cómo abrirlos. |
| [032-14](pendientes.md#p-032-14) | Otras plataformas y tiendas | ¿macOS Intel, ARM, winget, Homebrew, Flathub? Recomiendo: no; cerrar como fuera de alcance hasta que haya usuarios que lo pidan. |
| [032-15](pendientes.md#p-032-15) | Lo demás fuera de la distribución | ¿CLI/MCP en el instalador, PDF, servicio alojado, web, instalador de la suite, otros idiomas? Recomiendo: cerrar todo como fuera de alcance de FEM2D; el instalador de la suite es de la suite. |

### 2.b. Recomiendo hacerlo, entero o en parte (73)

Aprobadas todas; cada una está en su spec de la §1.

**Motor** (4)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [007-01](pendientes.md#p-007-01) | Longitud de arco | ¿Control por longitud de arco? Recomiendo: sí, junto con 007-04; da el post-pico del ablandamiento (024) y la meseta de colapso. Spec propia. | L |
| [007-04](pendientes.md#p-007-04) | No converge sobre la meseta de colapso con flujo asociado y mallas finas | Fallo conocido: no converge en la meseta con mallas finas y flujo asociado. ¿Atacarlo (longitud de arco 007-01 o control por desplazamiento)? Recomiendo: sí, en la misma spec. | L |
| [012-08](pendientes.md#p-012-08) | Un elemento que entra en plástico con σ = 0 y c = 0 no tiene rigidez a cortante | ¿Abrir una spec de robustez para c = 0 (rigidez a cortante con σ = 0) junto a 016-01? Recomiendo: sí; es fallo conocido del motor en Rust (ley de Mohr-Coulomb). | L |
| [021-05](pendientes.md#p-021-05) | Otros elementos e integraciones | ¿Regla 3×3 opcional para Q8 (modo de energía nula, STR-13/29)? Recomiendo: sí, Zienkiewicz y Taylor basta; Q9, B-bar, orden superior y adaptativo, cerrar. | M |

**Rust** (6)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [020-01](pendientes.md#p-020-01) | La curva potencial en Rust | ¿Llevar la curva potencial a rust/? Recomiendo: sí, en una sola rama dev/ junto con las leyes PYTHON_ONLY (022-07, 023-05, 024-05, 025-05); el 055 tarda una hora. | M |
| [022-07](pendientes.md#p-022-07) | La anisótropa y Duncan-Chang en Rust | ¿Llevar los tipos 5 y 6 a rust/? Recomiendo: sí, en la misma rama dev/ que 020-01, 023-05, 024-05 y 025-05. | M |
| [023-05](pendientes.md#p-023-05) | Cam-Clay en Rust | ¿Llevar Cam-Clay (tipo 7) a rust/? Recomiendo: sí, en la rama dev/ común de las leyes PYTHON_ONLY. | M |
| [024-05](pendientes.md#p-024-05) | La ley en Rust y la tabla | ¿Tipo 8 a rust/ y ensanchar la tabla de 16 columnas? Recomiendo: sí, ensanchar una vez para 024-05 y 025-05 en la rama dev/ común. | M |
| [025-05](pendientes.md#p-025-05) | La ley en Rust | ¿Tipo 9 a rust/? Recomiendo: sí, en la rama dev/ común, con la tabla ensanchada de 024-05. | M |
| [026-05](pendientes.md#p-026-05) | La ley en Rust y el rendimiento | ¿Llevar Hardening Soil (tipo 10) a rust/? Recomiendo: sí tras decidir HS-Small (026-01); además investigar el túnel c=10 kPa que no converge, fallo abierto. | L |

**Flujo y agua** (8)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [010-08](pendientes.md#p-010-08) | Desembalse rápido y exceso de presión por carga | ¿Hacer el desembalse rápido con el transitorio (018) y la consolidación (019) en vez de las funciones de equilibrio límite del núcleo? Recomiendo: sí, con VER-SLP-120 como caso. | L |
| [017-08](pendientes.md#p-017-08) | Juntas permeables o impermeables (JUNTA-HID) | ¿Juntas que cortan o conducen el agua? Recomiendo: solo si se abre XFM-13 o un caso XFM; la fuente (de Borst 2017) está; el flujo es del núcleo: habría que pedirlo a OGR-Core. | L |
| [018-04](pendientes.md#p-018-04) | El almacenamiento derivado de la elasticidad | ¿Consolidación desacoplada (Ss de la elasticidad)? Recomiendo: sí, validable con Terzaghi 1D (deducido en comprobaciones/terzaghi.py), que en 1D es exacta. Misma raíz que 019-03 y 019-11. | M |
| [019-03](pendientes.md#p-019-03) | Consolidación desacoplada | ¿Consolidación desacoplada? Recomiendo: sí, con 018-04 en una sola tarea, validada con Terzaghi 1D (exacta en 1D). | M |
| [019-07](pendientes.md#p-019-07) | Cavitación, exceso inicial impuesto y caudal impuesto del exceso | ¿Cavitación, exceso inicial y caudal del exceso? Recomiendo: sí el exceso inicial impuesto (validable con Terzaghi, p0 uniforme); no la cavitación ni el caudal sin caso. | M |
| [019-10](pendientes.md#p-019-10) | U (grado de consolidación) como resultado | ¿Dar U como resultado? Recomiendo: sí, por disipación del exceso (U = 1 − ∫pe/∫pe0), que no necesita asiento de referencia. | S |
| [019-12](pendientes.md#p-019-12) | Término S ∂pₛ/∂t omitido | ¿Incluir S ∂pₛ/∂t (no exacto con Kw finito)? Recomiendo: sí; es un término de la ecuación de masa (de Borst 2017); test con Kw finito y pₛ que cambia. | M |
| [020-03](pendientes.md#p-020-03) | Agua de la grieta por nivel freático o piezométrica | ¿Agua de la grieta por nivel freático o piezométrica? Recomiendo: sí, el núcleo ya tiene water_level_at; validar con un caso sintético comparado con Slip2D. | M |

**Térmico** (3)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [029-03](pendientes.md#p-029-03) | Temperatura que varía a lo largo de un contorno | ¿Temperatura que varía a lo largo de un tramo? Recomiendo: sí, interpolación lineal en el tramo con test analítico (campo lineal exacto); THM-02 quedaría como comparación. | S |
| [034-04](pendientes.md#p-034-04) | Curva de agua no congelada desde la curva de retención | ¿Hacer la curva no congelada desde la retención (Dall'Amico 2011, ecs. 17 y 19) sin caso que la mueva? Recomiendo: sí, junto con 034-05, verificada con la identidad analítica. | M |
| [034-05](pendientes.md#p-034-05) | El contenido de agua desde el flujo | ¿Tomar θ y S_r del flujo de la 018? Recomiendo: sí, en la misma tanda que 034-04; el θ por fase ya existe y no parece pedir nada al núcleo. | M |

**Juntas, XFEM y sostenimiento** (9)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [015-03](pendientes.md#p-015-03) | La rigidez normal no lineal de Bandis | ¿Añadir kn(σn) de Bandis con JCZ ecs. 12.18–12.20, ya disponibles? Recomiendo: sí si es barato en Rust; si no, cerrar (ningún caso lo pide). | M |
| [020-10](pendientes.md#p-020-10) | Clavos (SLP-99) | ¿Qué spec cierra VER-SLP-99 (clavos en SSR)? Recomiendo: sí, un caso SSR con el bulón con interfaz de la 014, comparado con Slip2D. | M |
| [031-01](pendientes.md#p-031-01) | Falta el OK de la propietaria a D1–D25 y a los hallazgos | ¿Aprueba D1-D25 y los hallazgos de la 031? Recomiendo: sí, los RF están hechos y 081-083 cumplen; luego marcar los criterios. | S |
| [031-02](pendientes.md#p-031-02) | D25: condiciones de contorno sobre las copias, para su OK | ¿Aprueba D25 (contorno sobre las copias, distinto de Wells 2001)? Recomiendo: sí, ya implementado; misma raíz que 031-01. | S |
| [031-05](pendientes.md#p-031-05) | XFEM con cuadriláteros | ¿XFEM con Q4/Q8? Recomiendo: sí solo si se quiere coherencia con la 021; se probaría contra el mismo modelo en T6. Si no, cerrar. | M |
| [031-07](pendientes.md#p-031-07) | Bulón que cruza una junta XFEM | ¿Abrir el bulón que cruza una junta (aplazado desde la 015)? Recomiendo: tratar 015 y XFEM juntos en una spec, si hay fuente; si no, cerrar. | L |
| [031-10](pendientes.md#p-031-10) | XFEM con el probabilístico y con los elementos infinitos | ¿Probabilístico y elementos infinitos con XFEM? Recomiendo: infinitos sí si es solo levantar la negativa con test; probabilístico no (puntos variables por elemento). | M |
| [036-08](pendientes.md#p-036-08) | La junta plástica junto a un elemento acoplado | ¿Junta plástica junto a elemento acoplado con la presión media de sus caras (de Borst 2017, pág. 13)? Recomiendo: sí, con un caso propio sencillo antes de VER-XFM-13. | M |
| [036-10](pendientes.md#p-036-10) | XFEM con deformación térmica | ¿XFEM con deformación térmica? 036-12 ya se corrigió (v0.0.173). Recomiendo: sí, validado con la identidad expansión libre con junta cerrada igual a sin junta. | M |

**Dinámico** (2)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [028-09](pendientes.md#p-028-09) | Historias en los revestimientos | ¿Historias en el tiempo de los esfuerzos de las vigas? Recomiendo: sí, no pide fuente y reutiliza el registro de historias de puntos. | S |
| [036-09](pendientes.md#p-036-09) | Contornos dinámicos sobre el lado de un elemento cortado | ¿Levantar la negativa de D6 con un reparto por partes como _cut_edge_forces? Recomiendo: sí, validado con la identidad junta cerrada igual a sin junta. | M |

**Leyes y SSR** (9)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [008-04](pendientes.md#p-008-04) | Opciones de corte a tracción en Hoek-Brown | Hoek y Martin (2014) ya está conseguido. ¿Añadir el corte a tracción de Hoek-Brown según esa fuente, con un caso? Recomiendo: leerla primero; sí si da una regla explícita. | M |
| [020-07](pendientes.md#p-020-07) | Propiedades variables | ¿Qué variaciones traer del núcleo? Recomiendo: DiscreteFunction y la distancia al talud (RF-6) con un caso sintético; φ, residual y HB variables, y E con consolidación, cerrar. | M |
| [022-03](pendientes.md#p-022-03) | Duncan-Chang: lo que no se trae | ¿Traer φ variable con σ3 (Duncan et al. 1980, págs. 30–31, ya disponible)? Recomiendo: sí; el módulo volumétrico en rotura, sin fuente, cerrar. | M |
| [023-01](pendientes.md#p-023-01) | Variantes de Cam-Clay no hechas | ¿Cam-Clay original, G = g p0′ y M(θ)? Recomiendo: G = g p0′ sí (fuente ya está, §9.7.2); original y M(θ) cerrar salvo caso (Peric 2006 no está). | M |
| [023-03](pendientes.md#p-023-03) | Cam-Clay con otras funciones | ¿Cam-Clay con acoplamiento, SSR, infinitos y variaciones? Recomiendo: acoplamiento de la 019 sí (uso típico, con caso); SSR y el resto, cerrar. | L |
| [026-01](pendientes.md#p-026-01) | HS-Small (pequeñas deformaciones) | ¿Abrir una spec de HS-Small? Recomiendo: sí, la fuente (Benz 2007) ya es local y resolvería también la comparación 068 F (026-06). | L |
| [027-02](pendientes.md#p-027-02) | Variables no admitidas | ¿Qué variables aleatorias añadir (cargas, agua, soportes, geometría, campos)? Recomiendo: cargas y nivel de agua con caso Monte Carlo propio; campos aleatorios solo con fuente. | L |
| [027-05](pendientes.md#p-027-05) | Las estimas puntuales al núcleo | ¿Quiere OGR Slip2D las estimas puntuales? Recomiendo: preguntarlo a la sesión de Slip2D; si sí, pedirlas a OGR-Core y quitar model/statistics.py; si no, cerrar. | S |
| [037-08](pendientes.md#p-037-08) | Lo físico que falta en los diálogos | ¿En qué spec van muelles estáticos y cargas/restricciones nuevas? Recomiendo: una spec pequeña de muelles estáticos sobre NodeElement; comprobar si las juntas con agua ya las cubre la 036. | M |

**Malla, modelo e intercambio** (5)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [004-01](pendientes.md#p-004-01) | Exportar una fase a OGR Slip2D | ¿Abrir una spec para exportar una fase al .ogr de Slip2D? Recomiendo: sí, es el intercambio natural de la suite (FEM frente a equilibrio límite). | L |
| [004-02](pendientes.md#p-004-02) | Que OGR Slip2D abra un `.ogrfem2d` | ¿Pedir a la sesión de Slip2D que lea el .ogrfem2d? Recomiendo: entregarle docs/modelo/formato.md como propuesta y cerrarlo aquí; no es trabajo de este repositorio. | S |
| [004-05](pendientes.md#p-004-05) | Lo que la apertura de un `.ogr` de Slip2D no trae | ¿Qué más traer del .ogr de Slip2D (grietas, soportes, sismo, búsquedas, curva potencial)? Recomiendo: soportes y sismo si tienen equivalente FEM; el resto cerrar (el informe ya lo dice). | M |
| [006-01](pendientes.md#p-006-01) | Contorno externo automático | ¿Contorno externo automático con regla de tamaño propia y dicha? Recomiendo: sí, como ayuda opcional que avisa de que el tamaño no tiene fuente. | M |
| [006-05](pendientes.md#p-006-05) | Un tramo en común entre dos contornos | ¿Resolver un tramo común entre contornos como lado compartido en vez de rechazarlo? Recomiendo: sí; evita rechazos al dibujar e importar. Hacerlo en model/cuts.py con tests. | M |

**Interfaz y resultados** (8)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [005-01](pendientes.md#p-005-01) | Datos de usuario por expresión, líneas de flujo de tensiones e isolíneas | ¿Datos por expresión, líneas de flujo de tensiones e isolíneas? Recomiendo: comprobar si la 033 ya hizo isolíneas; las otras dos, solo si se piden (spec de interpretación). | M |
| [005-02](pendientes.md#p-005-02) | Animación e informes en PDF o impresos | ¿Informe en PDF, imprimir y animar resultados? Recomiendo: PDF sí (desde el HTML ya hecho); impresión y animación no por ahora. | M |
| [005-03](pendientes.md#p-005-03) | Tensiones normal y tangencial sobre la línea de una consulta | ¿Tensiones normal y tangencial a lo largo de una consulta? Recomiendo: sí; es girar el tensor recuperado a la dirección de la línea, barato y útil. | S |
| [006-02](pendientes.md#p-006-02) | Pérdida de volumen de la excavación | ¿Calcular la pérdida de volumen (área de la cubeta de asiento entre el área excavada)? Recomiendo: sí, con esa definición dicha; útil en túneles. | M |
| [018-15](pendientes.md#p-018-15) | Requisitos no funcionales sin cumplir | ¿Unidades de tiempo del proyecto? Recomiendo: sí, solo en la GUI (entrada y salida en s, h o días; interno en s); y medir EJ-UNS-01. | M |
| [027-04](pendientes.md#p-027-04) | Estadística de las juntas y exportación a Excel | ¿Estadística de juntas y exportación a Excel? Recomiendo: juntas sí (como bulones y revestimientos); Excel no, el CSV basta y evita una dependencia nueva. | M |
| [037-02](pendientes.md#p-037-02) | La propuesta a OGR-GUI, por llevar | ¿Llevar propuesta-ogr-gui.md a la sesión de OGR-GUI? Recomiendo: sí; el código ya está con tests y evita que cada programa lo repita. | S |
| [037-03](pendientes.md#p-037-03) | La deformada no abre las juntas XFEM | ¿Abrir las juntas XFEM en la deformada subdividiendo los elementos cortados? Recomiendo: sí, los resultados ya guardan las copias; si no, cerrar con la leyenda. | M |

**Validación** (8)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [010-05](pendientes.md#p-010-05) | VER-SLP-104 no sirve como validación | ¿Descartar SLP-104 y corregir la ficha (φ′ = 25°, psf)? Recomiendo: sí; buscar otro caso para PESO-SAT y AGUA-EXT solo si ningún caso cerrado los cubre ya. | S |
| [011-14](pendientes.md#p-011-14) | El estado de las filas de `00_INDICE.md` | ¿Pasar las 14 fichas de PENDIENTE a VALIDADO o CON DIFERENCIAS? Recomiendo: sí, con una propuesta por ficha preparada aquí para que ella la apruebe (las fichas están fuera del repositorio). | M |
| [016-02](pendientes.md#p-016-02) | El SSR del caso 037, sin medir | ¿Medir el SSR del 037 cuando se corrija 016-01, o dejarlo cerrado como hallazgo (círculos A/B)? Recomiendo: medirlo tras 016-01 como comparación con Slip2D; si la cara de 39° domina, cerrar. | M |
| [023-02](pendientes.md#p-023-02) | T3 y Q4, y ningún caso de contorno | ¿Un caso de contorno con Cam-Clay y T3/Q4? Recomiendo: sí, con un problema de Potts y Zdravković (1999), ya disponible; cubre también 024-03 (T3/Q4). | M |
| [025-08](pendientes.md#p-025-08) | Comparación entre la junta difuminada y la discreta | ¿Un caso de comparación (no validación) difuminada frente a discreta en la columna del 031/067? Recomiendo: sí, como comparación interna sin solución publicada, porque ambas ya existen. | M |
| [026-06](pendientes.md#p-026-06) | Comparación con los internos de Benz (068 F) | Misma raíz que 026-01: las tablas de Benz son de HS-Small. Recomiendo: resolverla dentro de la spec de HS-Small; sin ella, dejar como comparación. | M |
| [032-06](pendientes.md#p-032-06) | Página del caso 037 retenida | ¿Cambiar el nombre comercial en caso.md y en la clave de esperado.json del caso 037 por «el programa de referencia»? Recomiendo: sí; es un renombrado sin cambio de cifras. | S |
| [032-08](pendientes.md#p-032-08) | Casos 037, 063 y 064 pendientes | ¿037, 063 y 064 siguen en PENDING como hallazgos aceptados? Recomiendo: sí, marcarlos en el registro como «hallazgo aceptado» con su motivo, en lugar de buscar una malla que no existe. | S |

**Operativo** (11)

| Id | Qué | Pregunta y recomendación | Coste |
|---|---|---|---|
| [INF-01](pendientes.md#p-inf-01) | El registro del benchmark no dice con cuántos hilos cargó NumPy | ¿Registrar en el benchmark los hilos con que cargó NumPy y decirlo en el veredicto? Recomiendo: sí; es pequeño y lo pide la regla 12. | S |
| [INF-02](pendientes.md#p-inf-02) | En la CI, un sistema caído deja a los otros dos sin probar | ¿Desacoplar los tres sistemas en wheels.yml para que un fallo no deje sin probar a los otros? Recomiendo: sí (fail-fast: false o trabajos independientes), como platform.yml. | S |
| [017-18](pendientes.md#p-017-18) | El test de reloj del caso 005 falla | ¿Subir el umbral de test_case_005 (mide 1.03–1.39 s frente a 1 s)? Recomiendo: sí, a 1.5 s: falla siempre por el equipo, no por el programa. | S |
| [022-02](pendientes.md#p-022-02) | «Seguimiento» de las fichas | ¿Escribe ella el «Seguimiento» de VER-STR-14, -15 y -29? Recomiendo: preparar un borrador para que ella lo copie a las fichas y cerrar. | S |
| [032-01](pendientes.md#p-032-01) | Falta el OK a D1–D22, a las herramientas de D2 y al archivo de D13 | ¿Aprueba D1-D22, Inno Setup 6 y WiX 7.0.1 (D2) y .claude/commands/release.md (D13)? Recomiendo: sí, ya implementado; luego marcar el criterio. | S |
| [032-02](pendientes.md#p-032-02) | Instaladores en pausa | ¿Cuándo se reanudan los instaladores? Recomiendo: al cerrar el resto de pendientes, en una tanda con 032-03 y 032-04, porque packaging/ y release.yml ya están escritos. | S |
| [032-03](pendientes.md#p-032-03) | El `.msi` tiene dos comprobaciones pendientes | ¿Idioma del .msi? Recomiendo: español, como la interfaz. Después, correr check_installers.py --scope user --only msi en un terminal normal para (a). Va con 032-02. | S |
| [032-04](pendientes.md#p-032-04) | macOS y Linux sin correr en la CI | ¿Lanzar release.yml a mano (sin etiqueta) para probar .pkg/.deb/.rpm? Recomiendo: sí, a mano, al reanudar instaladores (032-02); macOS sin máquina como en la 027. | S |
| [032-05](pendientes.md#p-032-05) | La CI de Linux y macOS, en rojo por el tutorial 01 | ¿Mirar el registro de la CI de Linux/macOS (regla: CI solo si ella lo pide)? Recomiendo: sí, leer tutorials.differences con gh y ajustar la tolerancia si es solo math.acos. | S |
| [033-01](pendientes.md#p-033-01) | El test de cancelación compara con el reloj fuera del tramo en serie | ¿Pasar test_the_default_grace_stops_between_stages a SERIAL_LANE? Recomiendo: sí; compara con el reloj y solo falla con el equipo cargado. Misma raíz que 037-09. | S |
| [037-09](pendientes.md#p-037-09) | El test intermitente del SSR: `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr` | ¿Seguir investigando test_during_the_ssr? Recomiendo: pasarlo a SERIAL_LANE (como 033-01) y cerrar los procesos huérfanos; investigar solo si falla en serie. | S |

### 2.c. Las fichas sin caso

Fuera de las 407 entradas, **201 de las 274 fichas** no tienen caso (`pendientes.md`, §«Fichas»). Propuesta:
convertir en caso solo las fichas cuya función ya hace el programa y que tienen una referencia externa (solución
cerrada o valor publicado que no sea el resultado de otro programa); las que piden una función que se cierre
sin hacer, o que solo se comparan con otro programa, se marcan «sin caso: …» con el motivo. El reparto ficha a
ficha se prepara para la spec 042 cuando la propietaria apruebe el criterio.

## 3. Lo que hay que pedir a OGR-Core u OGR-GUI (19)

Se redactaría **un solo pedido** por repositorio, con la evidencia de cada punto, para la sesión de OGR-Core y
la de OGR-GUI (aquí no se rodea). Lo que el núcleo no acepte se cierra como limitación dicha.

| Id | Qué | Qué pedir | Coste |
|---|---|---|---|
| [003-07](pendientes.md#p-003-07) | `generate_mesh` del núcleo cae por debajo de su propio suelo | Mandar la nota a OGR-Core: generate_mesh da 4.9° frente a su suelo de 25° (malla de filtración de Slip2D). FEM2D ya usa refine. | S |
| [INF-05](pendientes.md#p-inf-05) | La lista de carpetas ocultas del censo de licencias | Preguntar a OGR-Core si su censo de licencias ya trae la lista de carpetas ocultas; si la trae, retirar la propia de los tests. | S |
| [004-08](pendientes.md#p-004-08) | Límites del lector DXF y de las regiones del núcleo | Pedir a OGR-Core leer ELLIPSE y SPLINE como curva y no mover los vértices de su subdivisión; o aceptarlo como límite dicho. | M |
| [006-06](pendientes.md#p-006-06) | El ángulo del enganche ortogonal no hace nada | Pedir a OGR-GUI que conecte ortho_snap_angle_deg; después poner el diálogo de enganche en un menú. | S |
| [006-08](pendientes.md#p-006-08) | El programa congelado no puede ser el hijo de un trabajo del núcleo | Pedir a OGR-Core que lance el hijo de forma compatible con un congelado (sigue con sys.executable -m, comprobado en api/jobs); el arreglo local queda mientras. | S |
| [006-11](pendientes.md#p-006-11) | El informe del DXF no dice de qué capa era lo que no se leyó | Pedir a OGR-Core que su lector DXF cuente lo saltado (skipped) por capa; después decirlo en el informe de la importación. | S |
| [009-09](pendientes.md#p-009-09) | Límites del pool de procesos del núcleo | Pedir a OGR-Core (ogr_core.processes) parada por tarea y pool que crezca; baja prioridad, ningún caso lo pide; si no lo aceptan, cerrar como limitación. | M |
| [TRA-04](pendientes.md#p-tra-04) | Las filas de este programa en otros repositorios | Pedir a las sesiones de OGR-Core y OGR-GUI que corrijan la fila de FEM2D en docs/consumidores.md y suite.toml con la fijación actual (v0.2.26); mejor como paso fijo de cada subida. | S |
| [011-15](pendientes.md#p-011-15) | El rendimiento del flujo del núcleo y del mallador | Pedir a OGR-Core medir faer en su solver de filtración y el rendimiento del mallador; baja prioridad, solo si un perfil de FEM2D muestra ahí el cuello. | M |
| [017-07](pendientes.md#p-017-07) | Condiciones de flujo que el núcleo no tiene | Pedir a OGR-Core la infiltración vertical, la altura total lineal en un contorno y la presión intersticial impuesta (condiciones básicas del flujo). | M |
| [017-11](pendientes.md#p-017-11) | Flujo con cuadriláteros | Pedir a OGR-Core el flujo sobre Q4/Q8, para que la malla mapeada de la 021 valga también para el agua. | M |
| [017-14](pendientes.md#p-017-14) | La sección de descarga con superficie libre no conserva la masa | Pedir a OGR-Core kr por elemento para que la integral de sección sea conservativa; mientras, decir en la GUI que la medida exacta son las reacciones. | M |
| [017-15](pendientes.md#p-017-15) | Las condiciones de filtración de Slip2D no se traen | Pedir a OGR-Core una forma de traer las condiciones de filtración de un .ogr por contorno y no por nudo de la malla de Slip2D. | M |
| [018-09](pendientes.md#p-018-09) | Condiciones que cambian dentro de una fase | Pedir a OGR-Core condiciones de flujo función del tiempo dentro de una fase; útil para el desembalse rápido (SLP-120). | M |
| [027-08](pendientes.md#p-027-08) | Fuentes no presentes | Pedir a OGR-Core completar la cita de Iman y Conover (1982) en correlate_pair. Las demás fuentes no hacen falta (nada se programa con ellas): cerrar esa parte. | S |
| [032-12](pendientes.md#p-032-12) | El hijo de un trabajo en el programa congelado | Pedir a OGR-Core (con su OK) que resuelva el arranque del proceso hijo de un trabajo en el programa congelado; luego retirar el apaño de packaging/launcher.py. | M |
| [034-08](pendientes.md#p-034-08) | Con flujo transitorio, la velocidad es la del final de la fase | Pedir a OGR-Core la velocidad del flujo en los pasos intermedios del transitorio; mientras, partir la fase ya acerca el resultado. | M |
| [034-09](pendientes.md#p-034-09) | Advección con cuadriláteros | Pedir a OGR-Core flujo con Q4 y Q8 (misma raíz que la negativa de la 021, D12); después la advección con cuadriláteros es directa. | L |
| [036-07](pendientes.md#p-036-07) | El flujo a lo largo de la junta y una presión propia dentro de ella | Pedir a OGR-Core elementos de flujo 1D a lo largo de las juntas (ley cúbica, de Borst 2017); antes, decidir si merece la pena sin caso con datos. | L |

## 4. Lo que espera una fuente (112)

Ninguna se puede hacer sin la fuente. **Propuesta: la propietaria elige qué fuentes se buscan de verdad** (las
de `pendientes.md`, §«Las fuentes por conseguir», desbloquean más); las demás entradas se cierran sin hacer
ahora y se reabren si la fuente aparece.

**Lo que se decidió** (2026-12-17): se buscan solo las fuentes de dos listas; las entradas de las demás se cerraron
«sin fuente», con la fuente que haría falta anotada en su línea «Cierre».

- **Lista A, de acceso abierto** (se bajan desde un navegador, con el permiso de la propietaria archivo a archivo, o
  las baja ella a `Referencias/Bibliografia`): Farouki (1981), Johansen (1977) y Lunardini (1980), de DTIC (033-04,
  033-10, 033-20); Voss y Provost (2002), del USGS (034-03, 029-08); Zarling y Haynes (1985) y Wagner (2014) (035-09);
  FAO-56, Allen et al. (1998) (035-10); IAPWS y Feistel y Wagner (2006) (033-15).
- **Lista B, por la biblioteca de la UPCT** (desbloquean un fallo del motor o un caso): Rosati y Valoroso (2004) y
  Simo, Kennedy y Govindjee (1988) (011-01, 011-02); Leshchinsky y Han (2004) y Borges y Cardoso (2002) (010-01,
  016-03); Giam y Donald (1989) (010-03); Spencer (1969) y Baker (1980) (010-04); Morgenstern (1963) (010-12);
  Chen (1975), Tschuchnigg et al. (2015), Oberhollenzer (2018) y Rafiei Renani y Martin (2020) (009-07, 009-08);
  Duncan y Wright (2005), Baker (2003) y Gibson (1967) (020-09, 020-14); Pockoski y Duncan (2000) (014-03); Harr
  (1990) (017-02, 017-03); Booker (1974) (019-01); Benz, Schwab, Kauther y Vermeer (2008) (009-01); Pietruszczak
  (2010), Schanz y Vermeer (1996) y Schanz, Vermeer y Bonnier (1999) (024-01, 024-08, 026-07, 026-10); Sloan y
  Randolph (1982) (001-04, 002-04); Zingoni (1997) (013-01); Reed (1986) (008-12); Lu et al. (2007) (033-03); Coutts
  y Konrad (1994) (033-12); Brooks y Hughes (1982) (034-07). Si la biblioteca no la consigue, la entrada se cierra.

**Motor** (6)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [001-04](pendientes.md#p-001-04) | El posible bloqueo del T6 con flujo plástico, sin fuente | Conseguir Sloan y Randolph (1982), IJNAMG 6. Si no se consigue, cerrar: la anomalía vigilada no apareció en los casos 008 a 010. |
| [001-06](pendientes.md#p-001-06) | El resultado de Mohr-Coulomb depende del número de escalones | Buscar una fuente con criterio de independencia de escalones (no está en dSN ni Crisfield). Si no aparece, cerrar como limitación: cada caso fija sus escalones. Misma raíz que 007-05. |
| [011-01](pendientes.md#p-011-01) | Retorno al vértice con viscosidad, y retornos con más superficies activas que sin ella | Pedir Rosati y Valoroso (2004) y Simo, Kennedy y Govindjee (1988); luego programar los retornos en mohr_coulomb.rs. Fallo conocido (el camino se para). Misma raíz que 011-02. |
| [011-02](pendientes.md#p-011-02) | El término viscoso de las aristas y de los planos de Rankine, programado sin fuente | Pedir Rosati y Valoroso (2004), Simo et al. (1988), Zienkiewicz y Cormeau (1974); si no llegan, dejarlo como regla propia apoyada en de Souza Neto ecs. 16.91–16.92. Raíz de 011-01/03. |
| [011-06](pendientes.md#p-011-06) | La meseta de colapso con flujo asociado | Buscar fuente posterior a Clausen (2007) sobre la meseta de colapso con flujo asociado; los casos 008, 009, 013 y 014 cumplen con sus mallas actuales. Fallo conocido: no cerrar. |
| [020-13](pendientes.md#p-020-13) | Mohr-Coulomb con c = 0 en una superficie libre | Fallo del motor sin corregir: conseguir Abbo y Sloan (1995, MC hiperbólico) o Clausen et al. (2007, retorno al vértice); mientras, avisar si c=0 en superficie libre. |

**Flujo y agua** (9)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [017-09](pendientes.md#p-017-09) | El modelo k(ψ) *Simple* | Buscar la definición del modelo Simple en la documentación del programa de referencia; si no hay fuente, cerrar: llega como k(ψ) constante y se dice. |
| [017-19](pendientes.md#p-017-19) | Fuentes no conseguidas | Una búsqueda de fuentes del agua (Harr 1990, Davis y DeWiest 1966, Duncan y Wright 2005, Fredlund y Rahardjo 1993…); unir con 018-16; lo que no aparezca, cerrar sus casos. |
| [018-06](pendientes.md#p-018-06) | Los χ de Aitchison y de Kohgo, y las tablas de χ | Conseguir Aitchison 1961 legible y Kohgo et al. 1993; si no, cerrar: CON-09 se cerró con Bishop, Bolzon, Gudehus y Khalili. |
| [018-16](pendientes.md#p-018-16) | Fuentes no conseguidas | Una búsqueda conjunta con 017-19 (van Genuchten 1980, Fredlund y Xing 1994, Brooks y Corey 1964, Lewis y Schrefler…); las deducciones de comprobaciones/ ya bastan para 042–047. |
| [019-02](pendientes.md#p-019-02) | Consolidación no saturada | Conseguir Lewis y Schrefler 1998 (§5.7) y los datos de Liakopoulos para CON-10; si no, cerrar. |
| [019-04](pendientes.md#p-019-04) | α ≠ 1 y Ks (compresibilidad del grano) | Buscar 1/M = (α − n)/Ks + n/Kw (p. ej. Detournay y Cheng 1993, o de Borst 2017 si lo da) y un caso (Mandel con α ≠ 1); si no, cerrar. |
| [019-09](pendientes.md#p-019-09) | Drenes de mecha y fluencia secundaria | Conseguir Hansbo 1981 o Barron 1948 (drenes) y una fuente de fluencia secundaria; unir con 017-10 y 036-02; si no, cerrar con XFM-13 fuera. |
| [019-14](pendientes.md#p-019-14) | Casos y fuentes no conseguidos | Buscar Mandel (1953), Terzaghi (1923) y Lewis y Schrefler (1998) para CON-06 y las erratas de T00 §3.3; si no se consiguen, cerrar: no hacen falta para D1–D20. |
| [036-02](pendientes.md#p-036-02) | Los drenes (duda 2) | Conseguir Barron (1948) y Hansbo (1981); con ellos abrir la spec del agua (D9 ya aprobada) con su petición a OGR-Core para el contorno interior en el flujo. |

**Térmico** (19)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [029-04](pendientes.md#p-029-04) | Convección en un nudo | EJ-THM-01 se apoya en Yan et al. (2019); sin sus datos el ejemplo no se valida. Sin la fuente, cerrar la convección en un nudo. |
| [029-08](pendientes.md#p-029-08) | Dispersividad | Fuente y caso de dispersividad térmica (p. ej. Bear 1972, de Marsily 1986). Misma raíz que 034-03: tratar juntas. |
| [029-10](pendientes.md#p-029-10) | Dominio que cambia en un transitorio | Fuente y caso de un transitorio térmico con dominio que cambia de fase a fase. Sin ellos, cerrar con la negativa que ya dice cuáles. |
| [029-14](pendientes.md#p-029-14) | Fuentes sin leer | Lewis et al. 2004; Nithiarasu y Lewis 2012; Carslaw y Jaeger 1959; Bergheau y Fortunier 2008 (cota del paso). Si no se consiguen, cerrar con las deducciones. |
| [030-03](pendientes.md#p-030-03) | Gradiente de temperatura a través del canto de una viga | Fuente para la temperatura de las caras de una viga en el modelo. Sin ella, cerrar con la dilatación axial uniforme ya dicha. |
| [030-04](pendientes.md#p-030-04) | Lo que no se dilata | Fuente y caso de dilatación de geosintéticos, bulones, juntas, infinitos y enlaces. Solo EJ-THM-08 lo pide y no tiene referencia (030-08). |
| [030-06](pendientes.md#p-030-06) | Deformación térmica en una fase dinámica o acoplada, y presurización térmica del agua | Lewis y Schrefler (1998) o similar para THM y presurización térmica. Sin ella, cerrar con las negativas. |
| [030-07](pendientes.md#p-030-07) | Levantamiento por helada | Fuente y caso del levantamiento por helada; misma raíz que 033-08: tratarlas juntas. |
| [033-03](pendientes.md#p-033-03) | La ley de Lu et al. (2007) | Conseguir Lu, Ren, Gong y Horton (2007) (de pago) para k_dry, α y β; si no se consigue, cerrar la parte de Lu de VER-THM-12 como sin fuente. |
| [033-04](pendientes.md#p-033-04) | de Vries y Johansen para turbas | Bajar Farouki (1981), DTIC ADA111734 (abierto, desde un navegador); con él decidir de Vries y Johansen para turbas. Sin caso; si no aparece, cerrar. |
| [033-10](pendientes.md#p-033-10) | Capacidad constante helada y sin helar con un salto | Buscar la capacidad con salto en Lunardini (1981) o Andersland y Ladanyi (2004); si no se encuentra, cerrar: la capacidad continua por componentes ya cubre el uso. |
| [033-15](pendientes.md#p-033-15) | Constantes del agua y del hielo que no dependen de la temperatura | Tomar las propiedades del agua de IAPWS y las del hielo de Feistel y Wagner (2006), ambas abiertas; sin caso que lo pida, también se puede cerrar. |
| [033-20](pendientes.md#p-033-20) | Fuentes por conseguir | Bajar desde un navegador Johansen (1977), Farouki (1981), Lunardini (1980) (abiertas); pedir las de pago (Lu 2007, Tarnawski 2009, Anderson y Tice 1972, Coutts y Konrad 1994). |
| [034-03](pendientes.md#p-034-03) | Dispersividad térmica (duda 4) | Bajar Voss y Provost (2002), USGS WRI 02-4231 (libre); sin caso que la pida, recomiendo cerrar si no aparece uno. |
| [034-07](pendientes.md#p-034-07) | Sin estabilización de la advección dominante | Conseguir Brooks y Hughes (1982) o Zienkiewicz, Taylor y Nithiarasu (2005) vol. 3 para SUPG; si no, cerrar con el aviso de Péclet como está. |
| [035-08](pendientes.md#p-035-08) | La nieve sobre el balance superficial | Conseguir Koivusalo, Heikinheimo y Karvonen (2001) y Hwang (1976) para la nieve; si no, cerrar y dejar VER-THM-10/14 sin nieve. |
| [035-09](pendientes.md#p-035-09) | El termosifón de Haynes y Zarling | Bajar Zarling y Haynes (1985) y Wagner (2014) desde un navegador (abiertos); Haynes y Zarling (1988) de pago. Con ellos, la conductancia y k_eq del termosifón. |
| [035-10](pendientes.md#p-035-10) | La vegetación por su altura | FAO-56 (Allen et al., 1998, abierto) da d = 2/3 h y z_om = 0.123 h; ojo: allí z_oh = 0.1 z_om, no 0.1 h como T12. Verificar antes de programarlo. |
| [035-12](pendientes.md#p-035-12) | La temperatura de congelación del factor n | Buscar la T_f del factor n en el original de T12; si no aparece, cerrar: TM 5-852-6 fija 0 °C y así está. |

**Juntas, XFEM y sostenimiento** (18)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [010-01](pendientes.md#p-010-01) | Geosintéticos (RF-7) | Pedir Leshchinsky y Han (2004) y Borges y Cardoso (2002) para SLP-24/48; si no llegan, cerrar con el 037 como comparación. Misma raíz que 016-01/016-02. |
| [013-01](pendientes.md#p-013-01) | Vigas en axisimetría | Pedir Zingoni (1997) para la lámina de revolución y construir VER-STR-10; si no llega, cerrar con el rechazo. |
| [013-09](pendientes.md#p-013-09) | Fuentes no conseguidas | Pedir Zingoni (1997) (STR-10); Flügge (1966) solo para 013-04. Owen y Hinton y Zienkiewicz-Taylor vol. 2, cerrar si 013-03 se cierra. Duplica 013-01/03/04. |
| [014-09](pendientes.md#p-014-09) | Fuentes no conseguidas y lo que quedó fuera | Pedir solo Pockoski y Duncan (2000) (SLP-99) y Carranza-Torres si hiciera falta; las demás sin caso, cerrar. Duplica 014-01/03/05/06. |
| [015-01](pendientes.md#p-015-01) | La ley hiperbólica (RF-4) | Pedir Esterhuizen, Filz y Duncan (2001); si no llega, cerrar (JNT-22 es experimental). |
| [015-02](pendientes.md#p-015-02) | La dilatancia con límite o direccional (RF-5) | Buscar fuente de la dilatancia con límite (p. ej. en JCZ o Barton); si no aparece, cerrar con ψ constante (JNT-23 no da los datos). |
| [015-04](pendientes.md#p-015-04) | Las redes estadísticas (RF-9) | Conseguir Baecher, Lanney y Einstein 1978 y Dershowitz 1985 (Veneziano); luego pedir a OGR-Core distribuciones de orientación. Si no se consiguen, cerrar como fuera de alcance. |
| [015-05](pendientes.md#p-015-05) | Bulón-junta (RF-10) | Conseguir Dight 1982 (y Grasselli 2005) y un caso con referencia; si no aparecen, cerrar el bulón-junta como fuera de alcance. |
| [015-08](pendientes.md#p-015-08) | La «deformación inicial» de la junta del programa de referencia | Conseguir Crouch y Starfield 1983 para la «deformación inicial»; si no, cerrar: la junta ya entra en equilibrio con la tensión inicial (D5). |
| [015-12](pendientes.md#p-015-12) | El huelgo (gap) de una junta abierta | Buscar una ley de huelgo publicada (p. ej. Goodman, Taylor y Brekke 1968 o un texto de mecánica de contacto); si no aparece, cerrar como limitación documentada en docs/motor/juntas.md. |
| [015-16](pendientes.md#p-015-16) | Fuentes no conseguidas | Una sola búsqueda de las fuentes de juntas listadas (Goodman 1968, Bandis 1983, Dight, Baecher, Crouch y Starfield…); lo que no aparezca, cerrar sus entradas (015-04/05/08/09/12). |
| [016-08](pendientes.md#p-016-08) | El pilote embebido y la cabeza articulada o semirrígida | Conseguir Cernica 1995 (o otra fuente del pilote embebido); si no, cerrar: STR-31 ya se resuelve como interfaz (D7). |
| [016-09](pendientes.md#p-016-09) | La interfaz hiperbólica del geosintético | Conseguir Esterhuizen, Filz y Duncan 2001; si no aparece, cerrar como fuera de alcance. |
| [016-12](pendientes.md#p-016-12) | Fuentes no conseguidas | Una búsqueda conjunta con 015-16 (Bettess, Zienkiewicz-Emson-Bettess, Cernica, Borges y Cardoso, Leshchinsky y Han, Day y Potts); lo que no aparezca, cerrar sus entradas. |
| [028-15](pendientes.md#p-028-15) | Bulones y juntas sin masa | Fuente o caso que exija masa en bulones y juntas. Ninguno la pide: si no aparece, cerrar como limitación dicha (D6). |
| [031-06](pendientes.md#p-031-06) | Propagación de grietas, punta singular y función de rama | Belytschko y Black (1999); Moës y Belytschko (2002). Sin ellas, cerrar con la discontinuidad hasta el último lado ya dicha. |
| [031-08](pendientes.md#p-031-08) | Revestimiento cortado por una junta XFEM | Fuente y caso de revestimiento cortado por XFEM para VER-XFM-16. Sin ellos, cerrar con la negativa. |
| [031-09](pendientes.md#p-031-09) | Junta XFEM que cruza o toca una conforme, una interfaz o un pilote | Fuente del cruce de una junta XFEM con conforme, interfaz o pilote. Sin ella, cerrar con el error que ya da. |

**Dinámico** (10)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [028-03](pendientes.md#p-028-03) | Amortiguamiento histerético | Fuente del amortiguamiento histerético (ley de Masing o similar) con la solución de VER-DYN-12. Sin ella, cerrar con Rayleigh. |
| [028-04](pendientes.md#p-028-04) | Masa hidrodinámica | Westergaard (1933) o Zienkiewicz y Bettess para la masa añadida. Ningún caso la pide: si no se consigue, cerrar. |
| [028-05](pendientes.md#p-028-05) | Filtro y corrección de línea base del registro | Fuente de filtrado y corrección de línea base (p. ej. Boore y Bommer 2005). Ningún caso lo pide: sin ella, cerrar con los avisos de D17. |
| [028-06](pendientes.md#p-028-06) | Control automático del paso de tiempo | Zienkiewicz y Xie (1991), ya listada en 028-19, para el control del paso con el estimador que ya se calcula. |
| [028-07](pendientes.md#p-028-07) | Método explícito | Fuente y caso para un integrador explícito (diferencias centrales, Bathe 1982). Ningún caso lo pide: si no se consigue, cerrar. |
| [028-14](pendientes.md#p-028-14) | Combinaciones que se niegan | Cada combinación pide su fuente y caso (p. ej. Zienkiewicz, Chan et al. para u-p dinámico). Recomiendo cerrar las negativas salvo el no drenado, ligado a 028-02. |
| [028-16](pendientes.md#p-028-16) | El campo libre es siempre elástico y en un sentido | Fuente de campo libre no lineal y acoplado (p. ej. manual de FLAC, Itasca). Sin ella, cerrar como limitación dicha (D15). |
| [028-17](pendientes.md#p-028-17) | El contorno absorbente solo es exacto con incidencia normal | Lysmer y Kuhlemeyer (1969) para contornos oblicuos. Si no se consigue, cerrar: el error del 3.5 % ya está dicho (D12, caso 074). |
| [028-18](pendientes.md#p-028-18) | Tamaño del elemento: aviso sin umbral | Kuhlemeyer y Lysmer (1973) para el umbral de elementos por onda. Con ella, añadir el umbral al aviso (S); sin ella, cerrar. |
| [028-19](pendientes.md#p-028-19) | Fuentes originales sin leer | Conseguir Newmark 1959, Bathe 1982, Lysmer-Kuhlemeyer 1969, Chopra 1995, etc. y contrastar. Si no, cerrar: lo usado está leído en ZT y JCZ. |

**Leyes y SSR** (20)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [002-04](pendientes.md#p-002-04) | Leyes plásticas con T3, y Drucker-Prager en axisimetría | Conseguir Sloan y Randolph (1982) y diseñar un caso T3 plástico. Si no, mantener el rechazo y cerrar como limitación dicha. Misma fuente que 001-04. |
| [008-03](pendientes.md#p-008-03) | Drucker-Prager con residual o con corte a tracción | Buscar una fuente de Drucker-Prager con corte a tracción y residual. Si no aparece, cerrar como limitación dicha (D7). |
| [008-05](pendientes.md#p-008-05) | E residual, reiniciar la plastificación por fase y «material elástico con criterio» | Buscar fuente para E residual, reinicio de la plastificación por fase y «elástico con criterio». Si no aparece, cerrar como fuera de alcance (D15). |
| [009-01](pendientes.md#p-009-01) | Hoek-Brown en el SSR | Conseguir Benz, Schwab, Kauther y Vermeer (2008), IJRMMS 45(2). Si no se consigue, cerrar con NotReducible como limitación dicha. |
| [009-08](pendientes.md#p-009-08) | Fuentes del SSR por conseguir | Pedir por la biblioteca UPCT, priorizando Chen (1975) y Tschuchnigg et al. (2015); bajar a mano Oberhollenzer (2018) y Rafiei Renani y Martin (2020), de acceso abierto. Raíz común con 009-07. |
| [018-05](pendientes.md#p-018-05) | La resistencia no saturada con φb (Fredlund) y Vanapalli | Conseguir Fredlund, Morgenstern y Widger 1978 y Vanapalli et al. 1996; luego la ley en rust/; si no, cerrar con Bishop-χ. |
| [022-11](pendientes.md#p-022-11) | Fuentes no conseguidas | Buscar Amadei (1983) y Tomlinson (2001); si no se consiguen, cerrar: el 061 está comprobado como identidad. |
| [023-04](pendientes.md#p-023-04) | Regularización del ablandamiento del lado seco | Conseguir una fuente de regularización (Brinkgreve 1994 o Galavi y Schweiger 2010); tratar junto con 024-04; si no, cerrar con el aviso DRY. |
| [024-04](pendientes.md#p-024-04) | Regularización del ablandamiento | Misma raíz que 023-04: fuente de regularización (Brinkgreve 1994 o Galavi y Schweiger 2010); si no, cerrar con el aviso SOFTENING. |
| [024-06](pendientes.md#p-024-06) | Modelos de T07b §2 y §3 | Identificar las publicaciones originales de T07b §2 y §3 y buscarlas; si no se consiguen, cerrar. |
| [024-08](pendientes.md#p-024-08) | Fuentes no conseguidas | Misma raíz que 024-01 (Pietruszczak, Schanz y Vermeer); las demás no son imprescindibles: cerrar si no aparecen. |
| [025-06](pendientes.md#p-025-06) | El algoritmo sin una fuente que lo describa entero | Buscar Zienkiewicz y Pande (1977) y Azami et al. (2012); si no se consiguen, cerrar como hallazgo aceptado (defensas y mínimos cuadrados). |
| [025-10](pendientes.md#p-025-10) | Fuentes no conseguidas | Zienkiewicz y Pande 1977; Azami et al. 2012; Bandis et al. 1983; Hoek 1983; Pande et al. 1990. Nada lo pide: si no se consiguen, cerrar (JCZ y de Souza Neto bastan). |
| [026-02](pendientes.md#p-026-02) | Los otros modelos del catálogo | Publicaciones originales de rozamiento movilizado, suelo blando, fluencia y roca expansiva (T07b §2-8). Sin ellas y sin caso, cerrar como fuera de alcance. |
| [026-04](pendientes.md#p-026-04) | Hardening Soil con otras funciones | Fuente que diga qué se reduce en el SSR de Hardening Soil (p. ej. Brinkgreve/Benz). El probabilístico con recalibración, decidir aparte por coste. |
| [026-08](pendientes.md#p-026-08) | Definiciones propias sin fuente | Fuente del estado inicial de HS, s_min y la dilatancia simplificada (Schanz et al. 1999; manuales). Si no aparece, cerrar como definición propia ya dicha con el resultado. |
| [026-10](pendientes.md#p-026-10) | Fuentes no conseguidas | Schanz, Vermeer y Bonnier 1999; Vermeer 1978; Schanz y Vermeer 1996 y 1998; Bonnier 2000. Duplica la raíz de 026-07; si no se consiguen, cerrar. |
| [027-01](pendientes.md#p-027-01) | VER-SLP-91 y EJ-SEE-03 | Perry (1993) para VER-SLP-91. EJ-SEE-03 pide campos aleatorios y permeabilidad variable (027-02, 017 duda 12); si no hay fuente, cerrar ambas como comparación. |
| [027-03](pendientes.md#p-027-03) | Variantes de las estimas puntuales | Rosenblueth (1974) para más variables correlacionadas y estimas con asimetría. Sin ella, cerrar manteniendo las negativas actuales. |
| [030-05](pendientes.md#p-030-05) | Leyes de rigidez dependiente de la tensión con deformación térmica | Fuente de deformación térmica con leyes de rigidez dependiente de la tensión (p. ej. Hueckel y Borsetto 1990 para Cam-Clay). Sin ella, cerrar con las negativas. |

**Malla, modelo e intercambio** (4)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [004-07](pendientes.md#p-004-07) | Fuente de las caras de un grafo plano | Conseguir de Berg et al. (2008), cap. 2. Si no se consigue, cerrar: las identidades de área y de Euler validan las caras. |
| [012-05](pendientes.md#p-012-05) | Fuentes de las fases | Pedir Potts y Zdravković (1999) y Panet (1995); si no llegan, cerrar con D2 (el equilibrio) dicho con el resultado; el caso 024 ya cumple. |
| [016-07](pendientes.md#p-016-07) | El elemento infinito de orden superior y en axisimetría | Conseguir Zienkiewicz, Emson y Bettess 1983 o Marques y Owen 1984; si no, cerrar: el contorno lejano cubre el caso 034 con K = 0.5. |
| [021-03](pendientes.md#p-021-03) | Mallado no estructurado de cuadriláteros | Conseguir Owen et al. (1999, Q-Morph) o Remacle et al. (2012, Blossom-Quad); si no, cerrar: la mapeada cubre los cuadriláteros. |

**Validación** (26)

| Id | Qué | Qué fuente y qué hacer sin ella |
|---|---|---|
| [001-07](pendientes.md#p-001-07) | Desplazamiento del hueco de Salençon con dilatancia no nula | Conseguir Salençon (1966). Si no se consigue, cerrar: la integración propia coincide con la ficha a 1e-12. |
| [007-06](pendientes.md#p-007-06) | Fuentes pendientes de la 007 | Priorizar Hill (1950) o Prandtl (1921) para D6 (zapata flexible frente a rígida) y Sloan y Randolph (1982); el resto no bloquea y puede cerrarse. |
| [008-12](pendientes.md#p-008-12) | Fuentes de la 008 sin conseguir | Conseguir solo Reed (1986), fuente de la ficha STR-30; el resto ya no bloquea (citado vía Park y Kim y dSN) y puede cerrarse. |
| [009-07](pendientes.md#p-009-07) | Las fichas de SSR que no se convirtieron en casos | Pedir Chen (1975) o Chen y Shao (1988) para SLP-20/86. Cerrar SLP-56–59, 61, 62, 65 y 74 como no validables; la anomalía de SLP-47, anotada en su ficha. |
| [010-03](pendientes.md#p-010-03) | VER-SLP-07 (ACADS 5, rejilla de alturas totales) | Pedir Giam y Donald (1989) para los valores de la rejilla; si no se consigue, cerrar SLP-07 como no construible. |
| [010-04](pendientes.md#p-010-04) | VER-SLP-14 (Ru = 0.5), medido sin criterio | Pedir Spencer (1969) y Baker (1980); si no llegan, dejar SLP-14 como comparación con Slip2D (Spencer 1.0170) y cerrar. |
| [010-12](pendientes.md#p-010-12) | La curva F–L/H del ej. 5 de Griffiths y Lane (1999), sin referencia | Pedir Morgenstern (1963) para ver qué γ/γw usa su 1.85; si no se consigue o no casa, cerrar como curva medida sin referencia. |
| [010-13](pendientes.md#p-010-13) | Fuentes no conseguidas | Pedir a la UPCT solo las que desbloquean casos: Giam y Donald, Spencer, Baker, Morgenstern, Leshchinsky y Han, Borges y Cardoso. Las de interpoladores, cerrar. Duplica 010-01/03/04/12. |
| [014-03](pendientes.md#p-014-03) | Clavos en el SSR | Pedir Pockoski y Duncan (2000) para VER-SLP-99; si no llega, cerrar (es una comparación y el clavo ya entra sin reducir). |
| [015-09](pendientes.md#p-015-09) | Los casos de juntas que no se cierran | Conseguir Chen 2007/2008 y Goodman y Bray 1976; JNT-01 a -21 dependen de las redes de 015-04. VER-CON-02 ya está hecho (caso 049, spec 019): quitarlo de la lista. |
| [016-03](pendientes.md#p-016-03) | Los demás casos GEOSINT | Conseguir Leshchinsky y Han 2004 (y Borges y Cardoso 2002, con la rigidez J); si no, cerrar SLP-48 a -55 y SLP-88 como fuera. |
| [017-02](pendientes.md#p-017-02) | VER-GW-04 (presa con dren de pie) deja de ser caso de cierre | Conseguir Harr 1990 y Raudkivi y Callander 1976; si no, cerrar GW-04 como comparación aproximada (la superficie libre ya se valida con el 040). |
| [017-03](pendientes.md#p-017-03) | VER-GW-12, -13 y -16, sin hacer | Conseguir Harr 1990 (Vedernikov) y Davis y DeWiest 1966; la parte de Dupuit de GW-13/-16 podría deducirse como Thiem si la fuente no llega. |
| [017-04](pendientes.md#p-017-04) | Otros casos de agua de la tabla, sin tratar | Conseguir Harr 1990, Streeter 1948 y Duncan y Wright 2005; cerrar GW-05, -09 y -11 (solo comparación con otro programa). |
| [018-14](pendientes.md#p-018-14) | Casos no saturados y transitorios que no se tomaron | Conseguir Clement et al. 1996, Lam y Fredlund 1984, Fredlund y Rahardjo 1993 y Gureghian 1981; cerrar GW-05/-09/-11/-19 (comparaciones). |
| [019-01](pendientes.md#p-019-01) | CON-03 (Booker), por deducir | Conseguir Booker 1974 (la doble transformada); si no, cerrar CON-03 como fuera (la propietaria ya lo dejó fuera del cierre). |
| [020-09](pendientes.md#p-020-09) | Fichas de la familia no cerradas | Conseguir Duncan y Wright (2005) para SLP-45/119 y Baker (2003) para SLP-32/95; las de datos incompletos, otro programa o sin documentar (Perry), cerrar. |
| [020-14](pendientes.md#p-020-14) | Fuentes no conseguidas | Buscar Duncan y Wright (2005), Gibson (1967) y Baker (2003) primero; las demás, si no se consiguen, cerrar con lo deducido en comprobaciones/. |
| [024-01](pendientes.md#p-024-01) | El modelo de Pietruszczak y VER-CNS-01 | Conseguir Pietruszczak (2010) y Schanz y Vermeer (1996); si no, cerrar VER-CNS-01 como no validable (queda la comparación 068 G). |
| [026-03](pendientes.md#p-026-03) | EJ-EXC-01 | Faltan exponente, p_ref, R_f y K0 de EJ-EXC-01 (publicación de campo original). Si no se consiguen, cerrar la ficha como no reproducible. |
| [026-07](pendientes.md#p-026-07) | Hostun (068 G, VER-CNS-01 D4 y D5) | Internos de Schanz para Hostun (Schanz, Vermeer y Bonnier 1999; Schanz y Vermeer 1996). Sin ella, cerrar VER-CNS-01 como comparación (ya lo es). |
| [028-10](pendientes.md#p-028-10) | Fichas sin la solución de su fuente: DYN-11 y DYN-15 | Soluciones de las fuentes de DYN-11 (Lamb) y DYN-15 (cimentación de máquina). Sin ellas, cerrar las fichas como no reproducibles. |
| [028-11](pendientes.md#p-028-11) | DYN-13 | Miller (1978) para DYN-13. Sin ella, cerrar la ficha. |
| [030-08](pendientes.md#p-030-08) | Ejemplos EJ-THM-06 y EJ-THM-08 | EJ-THM-06: Carvalho y Zivković (2018, ARMA 18-1373). EJ-THM-08 no tiene referencia: cerrarlo como ejemplo no validable. |
| [031-12](pendientes.md#p-031-12) | VER-XFM-01 a -10 no se pueden reproducir | Geometría completa de VER-XFM-01 a -10 (manual o artículos). Si no aparece, cerrar como fichas de comportamiento ya dichas. |
| [033-12](pendientes.md#p-033-12) | VER-THM-06 | Conseguir Coutts y Konrad (1994) (de pago); si no, cerrar VER-THM-06 como no validable (comparación con numérica leída en figuras y curva normalizada). |

## 5. Lo que se cierra sin acción (49)

Hallazgos aceptados, limitaciones ya dichas, lo que otra spec ya resolvió y los duplicados. Con el OK de la
propietaria se marcan «cerrado sin hacer» (o «resuelto en spec NNN») en `pendientes.md`.

| Id | Qué | Por qué basta cerrarla |
|---|---|---|
| [002-08](pendientes.md#p-002-08) | La fuente de la ficha STR-04 | Michell (Timoshenko y Goodier) da la misma solución y está comprobada contra Flamant; Poulos y Davis no bloquea. Basta citar Michell en la ficha. |
| [003-04](pendientes.md#p-003-04) | Mallado en Rust | La condición fijada («solo si se mide que hace falta») no se cumple: la T16 midió 16 s para 108 403 elementos. Además el mallador es del núcleo. |
| [003-05](pendientes.md#p-003-05) | Garantías con B = √2 | Decisión ya tomada (D15, RF-5 enmendado): se dice en la malla y corta el tope de elementos. No hay prueba que buscar para B = √2. |
| [003-06](pendientes.md#p-003-06) | Fuentes de mallado sin conseguir o sin leer entera | Lo necesario se tomó de Shewchuk (2002a, 2002b) y Pav y Walkington; las pruebas sin leer son de la sesión del núcleo. Nada bloquea. |
| [005-05](pendientes.md#p-005-05) | Definiciones propias sin fuente en los resultados | Son reglas propias dichas como tales (Z&T no trata el caso) y fijadas por tests de identidad; no hay fuente que buscar. |
| [007-09](pendientes.md#p-007-09) | El `stash@{0}` sin borrar | git stash list está vacío en esta máquina: el stash@{0} ya no existe (PC nuevo) y su trabajo está en la T11. |
| [008-08](pendientes.md#p-008-08) | El factor de resistencia no tiene fuente | Es una definición del programa dicha como tal (D10, 005 D4) y validada con identidades; no hace falta fuente. |
| [008-10](pendientes.md#p-008-10) | En el caso 011, u(a) solo es informativa | u(a) es informativa como preveía el caso; hay integración propia con los dos mecanismos de la arista. Hallazgo aceptado. |
| [008-11](pendientes.md#p-008-11) | Caso 012: el error no baja de 32 a 64 elementos | Hallazgo con causa (frente en borde de celda); la propietaria fijó la malla de 128 elementos. Nada que hacer. |
| [009-03](pendientes.md#p-009-03) | Reducir juntas, interfaces y soporte, y las presiones del flujo en el SSR | Resuelto: juntas e interfaces se reducen (015 D11, 016 D10), soportes sin reducir por decisión (013/014 D10) y presiones del flujo fijas en el SSR (017 D7, RF-12). |
| [009-04](pendientes.md#p-009-04) | Grieta de tracción, sismo, curva potencial y propiedades variables | Hecho en la 020 (grieta D2, sismo D6, curva potencial, propiedades variables D14); sus [NECESITA ACLARACIÓN] los resolvieron D1–D22. Lo que la 020 dejó fuera (D21) va en sus entradas. |
| [009-05](pendientes.md#p-009-05) | SSR probabilístico | Resuelto por la 027: SSR probabilístico con el factor de cada muestra (D12, RF-10). |
| [TRA-02](pendientes.md#p-tra-02) | Un `.ogr` común con Slip2D | Ya descartado en el ADR-0004; la apertura del .ogr de Slip2D cubre el uso actual. Se reabre solo si los dos programas editan el mismo modelo. |
| [TRA-03](pendientes.md#p-tra-03) | Que Slip2D y OGR Data adopten las piezas comunes | Lo deciden las sesiones de Slip2D y OGR Data, no este repositorio (Slip2D intocable desde FEM2D); no es trabajo de FEM2D. |
| [011-04](pendientes.md#p-011-04) | El desvío de la relajación (hallazgo de la E4) | Limitación aceptada por la propietaria al corregir D18–D20; κ = 1.25 ya es el de menos desvío. |
| [011-16](pendientes.md#p-011-16) | Una variante del caso 002 con 16 × 64 por el camino regularizado | La alternativa de D20 no se eligió; RF-10 ya está en la suite (test_nonassociated_v0016). |
| [012-01](pendientes.md#p-012-01) | Propiedades de un material por fase (RF-4) | Decidido fuera en D4: lo cubre D3 (un material tratado por fase) y ningún caso lo pide. |
| [012-09](pendientes.md#p-012-09) | Lo que la 012 dejó fuera y otras specs hicieron | Registro histórico: lo hicieron 009, 010/017, 013–016, 019 y 028 (fases dinámicas, D4). |
| [013-06](pendientes.md#p-013-06) | El suelo de redondeo con vigas | Limitación dicha en docs/motor/vigas.md; los casos 025 y 026 ya van a 1e-8. |
| [013-08](pendientes.md#p-013-08) | Casos que piden vigas y son de otras specs | Cada caso está en su spec: STR-11 fuera (016), DYN-03 en la 028, THM-16 caso 079 (030), XFM-16 (031), EXC-01 (026 D24), CON-02 (019). Comprobar que DYN-04/15 tienen entrada de la 028. |
| [014-02](pendientes.md#p-014-02) | Bulones en axisimetría | Rechazo decidido en D12 (sería otro elemento, un anillo) y ningún caso lo pide. |
| [014-04](pendientes.md#p-014-04) | Puntales y forjados de EJ-EXC-01 | EJ-EXC-01 fuera en la 026 D24 (referencia de campo incompleta); el puntal ya es el anclado. Duplica 012-06 y 013-08. |
| [014-06](pendientes.md#p-014-06) | VER-STR-21, solo comparación | Aceptado por la propietaria como comparación; aun con Carranza-Torres el motivo sigue (carga puntual en 2D no converge a la repartida). |
| [016-05](pendientes.md#p-016-05) | Los contornos absorbentes y de campo libre (la spec 028, D1, dice que entran el absorbente y el campo libre) | Resuelto por la spec 028 (D1): los contornos absorbente y de campo libre entraron allí. |
| [016-10](pendientes.md#p-016-10) | Limitaciones dichas de la interfaz | Limitaciones dichas: el cruce de interfaces da un error explícito, el anillo con ks = 0 es un mecanismo físico y _lined.py es un auxiliar de test; reabrir si un caso lo pide. |
| [016-11](pendientes.md#p-016-11) | Casos con contornos infinitos que se dejaron fuera | STR-03/-30 ya validadas; CON-02 hecho (caso 049, spec 019); XFM-16 queda fuera por la 031 (D1) y se sigue allí; STR-11 y THM-08 sin referencia. |
| [017-17](pendientes.md#p-017-17) | La fila de FEM2D en `docs/consumidores.md` de OGR-Core | La fila de FEM2D en docs/consumidores.md de OGR-Core ya dice v0.2.26 (su v0.0.73), la etiqueta vigente; nada que corregir hoy. |
| [018-01](pendientes.md#p-018-01) | La gráfica de k(ψ) y θ(ψ) (RF-1) | La propietaria ya decidió dejarlo como está (sin la gráfica de k(ψ) y θ(ψ)). |
| [018-02](pendientes.md#p-018-02) | El balance de masa integrado en el tiempo (RF-5) | La propietaria ya decidió dejarlo como está; el núcleo da solo el último paso y la identidad de un paso está en los tests. |
| [019-16](pendientes.md#p-019-16) | Hallazgos aceptados (sin acción) | Hallazgos aceptados y anotados en los changelogs v0.0.74 y v0.0.77; nada que programar. |
| [021-07](pendientes.md#p-021-07) | Calidad del Q8 y variante de NumPy | Son decisiones ya tomadas y dichas (D7 y corrección de RF-1); nada que hacer. |
| [021-08](pendientes.md#p-021-08) | Hallazgos aceptados | Hallazgos aceptados por la propietaria el 2026-12-12; nada que programar. |
| [021-09](pendientes.md#p-021-09) | Fuentes que completarían D6 y D8 | La spec dice «ninguna imprescindible»; reabrir con Hughes (1980) solo si se aborda B-bar (021-05). |
| [022-10](pendientes.md#p-022-10) | Esquemas descartados | Esquemas medidos y rechazados (D25, D33); reabrir la sustepping solo si 022-01 lo pide. |
| [022-12](pendientes.md#p-022-12) | Hallazgos aceptados | Hallazgos aceptados el 2026-12-13; Duncan-Chang ya resuelto en la parte F. |
| [023-08](pendientes.md#p-023-08) | Fuentes no conseguidas | La spec dice que no hacen falta; las de pago quedan anotadas en «Las fuentes». |
| [023-09](pendientes.md#p-023-09) | Hallazgos aceptados | Hallazgos aceptados el 2026-12-13; nada que programar. |
| [024-09](pendientes.md#p-024-09) | Hallazgos aceptados | Hallazgos aceptados el 2026-12-14; nada que programar. |
| [025-11](pendientes.md#p-025-11) | Hallazgos aceptados | Hallazgos aceptados el 2026-12-14 y anotados en los changelogs; nada que programar. |
| [026-11](pendientes.md#p-026-11) | Hallazgos aceptados | Hallazgos aprobados el 2026-12-14 y anotados en CHANGELOG_v0.0.110; nada que programar. |
| [027-06](pendientes.md#p-027-06) | CI en macOS sin máquina | La propietaria dio por bueno macOS sin máquina; no hay acción en este repositorio. |
| [027-10](pendientes.md#p-027-10) | Hallazgos aceptados | Hallazgos aceptados el 2026-12-14, anotados en los changelogs y en la spec; nada que programar. |
| [031-15](pendientes.md#p-031-15) | Fuentes no conseguidas | La spec dice que ninguna bloquea; Belytschko-Black y Moës-Belytschko ya están en 031-06. Cerrar esta entrada. |
| [033-02](pendientes.md#p-033-02) | El banco sin correr | Duplicado de 032-07: se resuelve al correr el banco allí. |
| [033-07](pendientes.md#p-033-07) | La curva desde la retención y la saturación desde el flujo | Duplicado: la curva desde la retención es 034-04 y la saturación desde el flujo es 034-05; se siguen allí. |
| [033-17](pendientes.md#p-033-17) | Límites del NCZ y de Picard | Límites teóricos ya dichos con aviso (no convergencia se notifica); ningún caso falla. Basta dejarlos en la documentación. |
| [034-10](pendientes.md#p-034-10) | Axisimetría con advección, sin caso | D21 aprobada lo acepta: sin caso, la identidad de q = 0 y el balance cubren la axisimetría con advección. |
| [034-11](pendientes.md#p-034-11) | NCZ con una matriz no simétrica | Limitación teórica dicha (D8): converge en 4–6 pasadas y la fase se para y avisa si no; el caso 089 cumple. |
| [034-12](pendientes.md#p-034-12) | Originales sin conseguir | No bloquea: Kurylyk et al. (2014) deducen las dos soluciones y los casos 088 y 089 cumplen; dejar los originales como referencia opcional. |

## Lo que el triaje encontró

- **Los fallos conocidos del motor tienen una raíz común**: [016-01](pendientes.md#p-016-01) (c′ = 0 en una
  superficie libre), [012-08](pendientes.md#p-012-08) (σ = 0 y c = 0 sin rigidez a cortante) y
  [015-13](pendientes.md#p-015-13) (STR-06 con desplazamiento impuesto) son la vuelta al vértice de
  Mohr-Coulomb en `rust/`, y las fuentes para corregirla (de Souza Neto, Perić y Owen 2008; Clausen 2007) ya
  están en la bibliografía: no son «fuente que falta», como decía el índice. Al corregirla se puede medir el SSR
  del caso 037 ([016-02](pendientes.md#p-016-02)) y quitar el rodeo c = 0.1 kPa del 054. Va primero (spec 038).
- **Cinco entradas son la misma tarea**: llevar a `rust/` las leyes que solo existen en Python (020-01, 022-07,
  023-05, 024-05 y 025-05), con la tabla de 16 columnas ensanchada una sola vez. Una rama `dev/…`, porque la suite
  de Windows no predice Linux ni macOS.
- **La consolidación desacoplada** (018-04, 019-03 y parte de 019-11) **tiene referencia**: en una dimensión
  coincide con Terzaghi, ya deducido en `spec/completed/019-…/comprobaciones/terzaghi.py`; también el exceso
  inicial impuesto (019-07). La 019, D18, decía que no la tenía.
- **Ya resueltos o desfasados**: 009-03, 009-04 y 009-05 (los resolvieron la 015, la 016, la 017, la 020 y la
  027); 016-05 (la 028, D1); el `stash@{0}` de 007-09 ya no existe (`git stash list` vacío); la fila de FEM2D en
  `docs/consumidores.md` de OGR-Core (017-17) ya dice `v0.2.26`; la parte «la junta no aísla» de 033-16 la
  resolvió la 035; 036-10 ya no depende de 036-12 (corregida en la v0.0.173); 024-07 quizá la resolvió la
  v0.0.138 (se comprueba con un test antes de cerrarla); 008-04 pide Hoek y Martin (2014), que ya está.
- **Duplicados**: 033-02 repite 032-07; 033-07 es 034-04 más 034-05; 031-15 está dentro de 031-06; 029-08
  repite 034-03 y 030-07 repite 033-08; las listas de fuentes de 009-08, 010-13, 013-09, 014-09, 015-16/016-12 y
  017-19/018-16 repiten las de sus entradas; los drenes están en 017-10, 019-09 y 036-02. Al aplicar el triaje se
  cierran remitiendo a la entrada que queda.
- **Los tests que comparan con el reloj** (033-01, 037-09 y 017-18) tienen la misma causa, el equipo cargado:
  los dos primeros pasarían a `SERIAL_LANE` y el umbral del tercero, a 1.5 s.
- **Dos pedidos a OGR-Core ya están anotados allí** sin decidir: el hijo de un trabajo en un programa congelado
  (006-08, 032-12) y el lector DXF que cuenta lo saltado por capa (006-11), en `docs/consumidores.md` de
  OGR-Core. El pedido nuevo los recordaría.
- **No son trabajo de este repositorio**: 004-02 y 006-12 (propuestas para la sesión de Slip2D), TRA-03 (lo
  deciden Slip2D y OGR Data) y 027-05 (preguntar a Slip2D si quiere las estimas puntuales). Se entregan a su
  sesión y se cierran aquí.
- **Una posible errata para comprobar antes de programar**: en 035-10, FAO-56 (Allen et al. 1998) da
  z_oh = 0.1 z_om, no 0.1 h como atribuye la entrada a T12.
- **El índice de `pendientes.md` exagera lo que bloquea una fuente**: 185 entradas lo decían y el triaje deja
  112, porque en muchas la fuente ya está o lo primero es decidir si merece la pena.
