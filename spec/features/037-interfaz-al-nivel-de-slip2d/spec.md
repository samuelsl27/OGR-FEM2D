# Spec 037 — La interfaz al nivel de OGR Slip2D

> **Cerrada el 2026-12-16 por la propietaria («Sí, ciérrala»)**, con D1–D20 aprobadas (D6 y D12,
> decididas por ella al hacerlas), v0.0.150 a v0.0.155. Al cerrarla quedan dichos: el repaso de la
> guía de interfaz componente a componente, sin hacer; la propuesta a OGR-GUI
> (`propuesta-ogr-gui.md`), por llevar a su sesión; y el hallazgo de la deformada, que no abre las
> juntas XFEM.
>
> **Abierta el 2026-12-15 por la propietaria**, antes de los borradores 033 a 036 («Sí, la 037
> primero»), a partir de la auditoría de la interfaz del mismo día
> (`../Promts_desarrollo/2026_12_15_auditoria_interfaz.md`): «veo que el programa a nivel de interfaz
> está muy por detrás de Slip2D». **Las decisiones (D1–D20) van con este documento para su OK**; la
> parte A son fallos y decisiones **ya aprobadas en la 006** que no se cumplieron, y se empieza por
> ella. Nada de esta spec cambia un número del cálculo, salvo donde se dice (D12, la malla deformada,
> que solo dibuja). El cómo, en `plan.md`; las tareas, en `tasks.md`. Versiones (D20): **v0.0.150**
> (A) a **v0.0.155** (F).

## Por qué

La auditoría comparó el análisis de interfaz inicial (carpetas A, B y D, con los pendientes de S06),
el código de esta interfaz y el de OGR Slip2D. FEM2D cubre más física (unos 67 diálogos frente a 53)
pero tiene la mitad de interfaz (unas 25 000 líneas frente a 50 000) y se queda atrás justo en lo que
se usa a cada minuto: enganchar, seleccionar, mover, mirar, sacar una figura. Además encontró:

- **un fallo**: los interruptores SNAP, GRID, ORTHO y OSNAP de la barra de estado no hacen nada
  (nadie conecta sus señales; `gui/canvas/controller.py:80` fija el enganche). Rompe la regla 7;
- **cuatro decisiones aprobadas en la 006 sin cumplir**: exportar la vista a imagen y los
  contextuales de segmento, vértice y consulta (D7), varias ventanas a la vez (D6), y la barra de
  herramientas y la regla que prometía su plan;
- **los atajos**, que divergen de los de Slip2D aunque la 006 y la guía de interfaz (§1) los pedían;
- **ninguna spec** había recogido los pendientes de interfaz de S06 (contextuales, *Page Setup*, DXF
  real, animación) ni la malla deformada, las anotaciones, la medida, las opciones de visualización o
  una ventana de gráficos completa.

## Depende de

- `006-interfaz-y-calculo` (la ventana, el lienzo, la interpretación, sus decisiones D6, D7, D10).
- `ogr_ui` (OGR-GUI, fijado a `v0.2.0`) y `ogr_core` (`v0.2.26`): lo genérico **se pide a sus
  repositorios y no se copia** (AGENTS.md, ADR-0005). Lo que sea genérico y se escriba aquí por no
  esperar (D18) se propone después a OGR-GUI.
- La guía de interfaz (`spec/constitution/guia-de-interfaz.md`): cada componente pasa su lista.

## Historias de usuario

- H1: Como ingeniero quiero que el enganche, el ortogonal y la rejilla hagan lo que dicen, y
  cambiarlos con el teclado, para dibujar rápido y preciso.
- H2: Como ingeniero quiero las acciones frecuentes a un clic (barra de herramientas) y en el objeto
  (botón derecho sobre un segmento, un vértice, una consulta).
- H3: Como ingeniero quiero seleccionar, mover, copiar, girar y escalar contornos, y editar sus
  coordenadas, sin redibujarlos.
- H4: Como ingeniero quiero sacar una figura de cualquier vista para un informe, y medir distancias y
  ángulos.
- H5: Como ingeniero quiero ver la malla deformada, comparar una fase con otra y leer los gráficos con
  zoom y exportarlos.
- H6: Como usuario de Slip2D quiero los mismos atajos y la misma manera de trabajar.

## Decisiones

| # | Qué | Decisión | Por qué |
|---|---|---|---|
| D1 | El enganche (fallo) | **Los cuatro interruptores de la barra de estado gobiernan el lienzo**: SNAP, ORTHO y OSNAP, los ajustes del motor de enganche (`ogr_ui.canvas.snap_engine`); GRID, la rejilla dibujada, **sincronizada** con Ver > Rejilla (F7). Teclas: **F8 ortogonal y F3 enganche a objetos**, como Slip2D; el enganche general (F9 en Slip2D), según D6. **Un test por interruptor** demuestra que mueve el punto enganchado (regla 7) | Un control que no hace nada es lo que la regla 7 prohíbe |
| D2 | Exportar y copiar la vista | **Archivo > Exportar imagen…** (PNG del lienzo entero, con el ancho en píxeles pedido, fondo blanco) y **Edición > Copiar imagen** (al portapapeles), en la ventana del modelo **y** en la de interpretación (con su leyenda). Como Slip2D (`_export_image`, `act_copy_image`), escrito aquí sobre la escena de este programa. Imprimir y *Page Setup*, **fuera** (006, D7) | 006 D7, aprobada; una figura es la salida principal de una ventana de resultados |
| D3 | Contextuales del lienzo | **Botón derecho sobre un objeto**, por orden de cercanía (vértice, segmento, región): **vértice** (mover, borrar el vértice, carga puntual, restringir X/Y/XY/libre); **segmento** (restringir X/Y/XY/libre, desplazamiento impuesto, carga repartida, insertar vértice aquí, borrar la condición o la carga, borrar el contorno); **región** (el de hoy); **sin objeto**, el del lienzo (encajar todo, rejilla, malla). **Mientras se dibuja**, un menú con Terminar, Deshacer el último vértice, Arco y Cancelar (el botón derecho ya no termina a ciegas). Cada entrada es una acción del registro (regla 3: también está en su menú) | 006 D7, aprobada; acerca la acción al objeto (Fitts; P03) |
| D4 | Contextual de la consulta | En la interpretación, **botón derecho sobre una consulta dibujada**: ver su tabla y gráfico, **borrarla sola**, copiar sus datos. Las consultas también se listan en Consulta > Consultas… para borrarlas una a una | 006 D7; hoy solo se pueden borrar todas |
| D5 | Barra de herramientas | **Una barra en la ventana del modelo**, fija, con los grupos de Slip2D adaptados: archivo; deshacer; ajustes, calcular, interpretar; vista; contornos; vértices; cargas y condiciones; sostenimiento; materiales y asignar; herramientas (medir). Los iconos de `ogr_ui` (los que ya usa el menú); una acción sin icono no entra. Ver > Barra de herramientas la oculta | 006, plan §86; guía §3 (Fitts) |
| D6 | Atajos | **Decidida por la propietaria el 2026-12-15 («Sí, así»)**: la propuesta de abajo, en `menus.SHORTCUTS`; las acciones propias, en teclas que Slip2D no usa (excavación Ctrl+E, fase Ctrl+Mayús+E, junta Ctrl+Mayús+J, asignar Ctrl+Mayús+A); Calcular e Informe llevan además Ctrl+T y Ctrl+I de Slip2D. **Los de Slip2D donde la acción es la misma** (006 y guía §1), con **una excepción que pido decidir**: Slip2D usa F9 para el enganche y F10 para pan; aquí F9 es Calcular y F10 Interpretar, como en la referencia y como lo dicen la ayuda y los tutoriales. **Propuesta**: Ctrl+A deja Asignar (lo que la 006 quería evitar; Asignar pasa a Ctrl+Shift+A) y se alinean Ctrl+1…4 y Ctrl+J con Slip2D; **F9 y F10 se quedan** como están, y el enganche general va en la barra de estado y en Ctrl+F9. Un test compara los atajos con una tabla escrita | La coherencia con Slip2D sin romper lo que la ayuda enseña; la propietaria decide |
| D7 | La regla | **Ver > Regla**: reglas horizontal y vertical en los bordes del lienzo, con las unidades mostradas, como Slip2D | 006, plan §90 y T21 |
| D8 | Varias ventanas | **Archivo > Nueva ventana** abre otra ventana principal con su modelo (006, D6); Nuevo y Abrir siguen actuando sobre la ventana actual; **Ventana** lista las ventanas abiertas. Cada ventana, su sesión | 006 D6, aprobada |
| D9 | Selección | **Un modo Seleccionar** (por defecto cuando no hay otra herramienta): clic sobre un contorno, Mayús+clic para añadir, arrastrar una ventana para seleccionar lo que queda dentro; **Edición > Filtro de selección** (contornos de cada clase, cargas, condiciones, sostenimiento). Lo seleccionado se resalta y es el objeto de D10 y de Suprimir | Lo pide H3; Slip2D lo tiene |
| D10 | Editar contornos | Sobre lo seleccionado: **mover, copiar, girar y escalar** (por clics o por valores), **convertir** a otra clase y **editar sus coordenadas** en una tabla (con importar, pegar y exportar). Todo por operaciones (`boundary_edit` ya traslada y cambia la clase; las demás, operaciones nuevas, con las transformaciones de `ogr_core.geometry` si están), un paso de deshacer cada una | H3; la API ya tiene parte |
| D11 | Arrastrar | **Arrastrar un vértice** en el modo Seleccionar, con el enganche y una vista previa; un paso de deshacer | Como Slip2D |
| D12 | Malla deformada | En la interpretación, **Ver > Malla deformada** y **contornos sobre la deformada**, con **factor de escala** (automático: el mayor desplazamiento dibujado como el 5 % del modelo, como los vectores; o el que se escriba) y el factor dicho en la leyenda. **Identidad**: cada nudo dibujado es x + f·u **La propietaria (2026-12-16): «Sí, por elemento»**: cada elemento con sus propios nudos desplazados, así que las copias de un nudo en una junta conforme se separan. En XFEM la malla guardada no usa las copias del enriquecimiento: la deformada no abre esas juntas, y la leyenda lo dice (hallazgo) | Lo primero que mira un geotécnico; ninguna spec lo tenía |
| D13 | Gráficos | **Una ventana de gráficos común** a consultas, curva del SSR, sostenimiento e historias: zoom y desplazamiento, límites de ejes, rejilla, **guardar imagen** (PNG, SVG) y **copiar o exportar los datos** (CSV). Con la barra de navegación de matplotlib (ya es dependencia). Una consulta se puede dibujar **en varias fases a la vez** | Todos los gráficos pasan por `ogr_ui.xy_chart`, que no tiene nada de esto |
| D14 | Fase de referencia | En la interpretación, **Datos > Fase de referencia**: los contornos y las consultas dan la diferencia con la fase elegida (el asiento de una sola fase); la leyenda lo dice **Al hacerla (2026-12-16)**: la diferencia se toma en los desplazamientos nodales y en las tensiones y deformaciones recuperadas, **antes** de calcular la magnitud (|Δu|, el principal de Δσ), en los elementos activos en las dos fases; un factor de seguridad no tiene diferencia y se rechaza; el rango de todas las fases no vale con ella | Lo aplazó la 005; es el modo normal de leer una excavación |
| D15 | Opciones de visualización | **Ver > Opciones de visualización…** en las dos ventanas: mostrar u ocultar cargas, condiciones, sostenimiento, juntas, agua, bloque de tensiones; números de nudo y de elemento; escala de flechas; decimales; escala de grises. Se guardan en las preferencias, no en el modelo | M03 §8, D09; Slip2D lo tiene |
| D16 | Navegación y medida | **Zoom ventana, Pan como modo, Límites** (encajar unos límites escritos) y **Re Pág/Av Pág** entre fases; **Herramientas > Medir** (distancia y ángulo entre dos clics, en la barra de estado) | M03 §2; S06 |
| D17 | Anotaciones | **Herramientas**: texto, flecha, línea, cota y tabla de propiedades de los materiales, guardadas con el modelo (versión del archivo) y dibujadas también en la interpretación, con las de `ogr_core` (S02) si sirven | M08; la entrada «en una spec posterior» deja de estar deshabilitada |
| D18 | Lo genérico y lo de Slip2D | **La propietaria (2026-12-15): «lo que puedas reaprovechar de Slip2D, genial»**: las piezas de OGR Slip2D (selección, arrastre, contextuales, opciones de visualización, regla, medida, anotaciones, diálogos de DXF, barra de herramientas) se adaptan a este programa, leyéndolas y sin tocar Slip2D. Lo que sirva igual a Slip2D (exportar imagen, ventana de gráficos, regla, filtro de selección) se escribe **aquí, para esta ventana**, y se **propone a OGR-GUI** con su evidencia para que Slip2D y FEM2D lo compartan; aquí no se toca `ogr_ui` | AGENTS.md, «Un núcleo y varios programas»; no esperar a otro repositorio |
| D19 | Ajustes del proyecto y diálogos | **Una tabla de fases** (nombre, tiempo, dinámica, consolidación, insertar antes o después) en Análisis > Fases…; **unidades** de tiempo (s, min, h, días) y de permeabilidad mostradas; **Duplicar material**. Lo físico que falta (muelles estáticos, tipos de carga y de restricción nuevos, juntas con agua) **no es de esta spec**: va a las de cálculo **Al hacerla (2026-12-16)**: el tiempo y la permeabilidad mostrados van en el modelo junto a `units` (archivo 30, fuera de la huella) y se cambian en Ajustes del proyecto; el tiempo vale para el reloj del flujo transitorio y de la consolidación (Tiempos de las fases y la tabla de fases), y lo dinámico sigue en segundos; la permeabilidad, para Ks, la tabla k(ψ) y los contornos de permeabilidad (no la descarga, que es una velocidad); Duplicar, en Definir materiales | El mismo convenio: las unidades no cambian lo guardado (004 D5) |
| D20 | Partes y versiones | **A, v0.0.150**: D1 a D5 y D7 (el fallo y lo aprobado). **B, v0.0.151**: D6 y D8 (atajos, tras su decisión, y varias ventanas). **C, v0.0.152**: D9 a D11 (selección y edición). **D, v0.0.153**: D15 a D17 (vista, medida, anotaciones). **E, v0.0.154**: D12 a D14 (interpretación). **F, v0.0.155**: D19 y el cierre. Cada parte, su suite entera y su commit | Lo más usado y lo ya aprobado, primero |

## Requisitos funcionales (EARS)

- RF-1: CUANDO se pulsa SNAP, ORTHO, OSNAP o GRID (o F8, F3, F7), EL SISTEMA cambia el enganche o la
  rejilla del lienzo y la barra de estado lo muestra (D1).
- RF-2: EL SISTEMA exporta la vista de cada ventana a PNG y la copia al portapapeles (D2).
- RF-3: CUANDO se pulsa el botón derecho sobre un vértice, un segmento, una región, el lienzo vacío,
  una consulta o durante el dibujo, EL SISTEMA ofrece las acciones de ese objeto (D3, D4).
- RF-4: EL SISTEMA tiene una barra de herramientas en la ventana del modelo (D5) y una regla (D7).
- RF-5: EL SISTEMA usa los atajos de la tabla de D6, y un test la compara con las acciones.
- RF-6: EL SISTEMA abre varias ventanas principales a la vez (D8).
- RF-7: EL SISTEMA selecciona, mueve, copia, gira, escala y convierte contornos y edita sus
  coordenadas, cada cosa un paso de deshacer (D9–D11).
- RF-8: EL SISTEMA dibuja la malla y los contornos deformados con su factor (D12), la diferencia con
  una fase de referencia (D14), y gráficos con zoom, exportación y varias fases (D13).
- RF-9: EL SISTEMA tiene opciones de visualización, navegación, medida y anotaciones (D15–D17).
- RF-10: EL SISTEMA tiene la tabla de fases, las unidades de tiempo y permeabilidad y duplicar
  material (D19).
- RF-11: Todo texto nuevo pasa por `tr()` con su español; toda acción, por un menú; cada opción tiene
  el test que demuestra que mueve lo que dice (reglas 2, 3 y 7).

## Validación numérica

**No aplica**, salvo identidades: la malla deformada es x + f·u en cada nudo (D12); la diferencia con
la fase de referencia es la resta de los dos campos (D14); mover, girar y escalar un contorno es la
transformación exacta de sus vértices (D10); medir da la distancia euclídea (D16). Un modelo editado
por D10 y redibujado a mano da el mismo archivo.

## Requisitos no funcionales

- Ninguna dependencia nueva (la barra de navegación de los gráficos es de matplotlib).
- Tests sin pantalla y sin estado filtrado (regla 5); ningún diálogo modal en un test.
- La guía de interfaz en cada componente; el lienzo fluido con la malla del caso 005 (006, D15).

## Casos límite

| Caso | Qué hace |
|---|---|
| Botón derecho donde hay un vértice y un segmento | Gana el vértice (D3) |
| Exportar una vista vacía | Lo dice y no escribe nada (D2) |
| ORTHO y OSNAP a la vez | Los dos, como el motor de `ogr_ui` (D1) |
| Mover un contorno que corta a otro | Se recortan como al dibujarlo; la malla queda obsoleta (D10) |
| Fase de referencia posterior a la mostrada | Se permite; la leyenda dice «fase − referencia» (D14) |
| Factor de deformación enorme | Se dibuja; el factor sale en la leyenda (D12) |

## Fuera de alcance

- Imprimir y *Page Setup* (006 D7); animación y vídeo (otra spec si se pide); perfil de suelo y
  sondeos; árbol del proyecto; los modelos y condiciones físicas nuevos (a sus specs).
- Los instaladores (en pausa, 032).

## Criterios de finalización

- [x] Decisiones aprobadas por la propietaria: D1–D20 al cerrarla, el 2026-12-16 (D6, la de los
      atajos, y D12, «por elemento», las decidió ella al hacerlas)
- [x] Todos los RF con su test en verde, y la regla 7 en cada opción nueva (RF-1 a RF-11:
      `test_interface_v0150`, `test_view_options_v0153`, `test_interpret_v0154`,
      `test_settings_v0155`; la regla 7 encontró la rejilla de los gráficos que no se apagaba)
- [x] Todo texto nuevo con su español; toda acción en un menú; la ayuda (032) describe cada entrada
      nueva (sus censos, en verde)
- [ ] La lista de la guía de interfaz, en cada componente: sin repasar componente a componente
      (queda dicho al cerrarla)
- [x] Changelog por parte con lo encontrado (v0.0.150 a v0.0.155); la propuesta a OGR-GUI de lo
      genérico (D18), en `propuesta-ogr-gui.md`, por llevar a su sesión
