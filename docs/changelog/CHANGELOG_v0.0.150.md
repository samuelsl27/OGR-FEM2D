# OGR FEM2D v0.0.150

**Spec 037, T0 y parte A (T1 a T6): el fallo de los interruptores del enganche y lo que la 006 aprobó
y no se hizo.** Sin cambios en el cálculo.

## La spec (T0)

La 037, «La interfaz al nivel de OGR Slip2D», abierta por la propietaria antes de los borradores 033
a 036, a partir de la auditoría de la interfaz del mismo día
(`../Promts_desarrollo/2026_12_15_auditoria_interfaz.md`). D1–D20 para su OK; D6 (los atajos) la
decide ella. Seis partes, v0.0.150 a v0.0.155.

## Lo encontrado

- **Los interruptores SNAP, GRID, ORTHO y OSNAP de la barra de estado no hacían nada** desde la 006:
  `OgrStatusBar` emite sus señales y nadie las conectaba; el motor de enganche quedaba fijo en
  `SnapSettings(snap=True, ortho=False, osnap=False)` (`canvas/controller.py`). Además GRID y Ver >
  Rejilla (F7) eran dos estados. Un control que no hace nada es lo que prohíbe la regla 7, y ningún
  test lo veía porque ninguno pulsaba los interruptores.
- **Cuatro decisiones aprobadas en la 006 sin cumplir** (D6, D7 y su plan): exportar la vista a
  imagen, los contextuales de segmento, vértice y consulta, la barra de herramientas y la regla. Esta
  parte hace las cuatro primeras y la regla; varias ventanas (D6) es la parte B.
- **El botón derecho, al dibujar, terminaba el contorno a ciegas**; ahora abre sus pasos (Terminar,
  Deshacer el último vértice, Arco, Cancelar). El test de las herramientas de la 006 que terminaba
  con el botón derecho usa ahora la primera entrada del menú.

## Lo hecho

- **El enganche (D1)**: SNAP, ORTHO y OSNAP gobiernan el motor; GRID y F7 son un solo estado; F8
  (ortogonal) y F3 (enganche a objetos) pulsan los interruptores, como Slip2D.
- **La figura (D2)** (`gui/figures.py`): Archivo > Exportar imagen… (la escena entera, en PNG, del
  ancho pedido, sobre blanco) y Edición > Copiar imagen; en la interpretación, Resultados > Exportar
  imagen… (con la leyenda a la derecha) y Copiar imagen. Una vista vacía se dice y no se escribe nada.
- **Los contextuales (D3)**: el objeto más cercano, un vértice antes que un segmento antes que una
  región: en el vértice, mover, borrar, carga puntual, restricciones, desplazamiento impuesto y borrar
  condición o carga; en el segmento, restricciones, desplazamiento impuesto, carga repartida, borrar
  condición o carga, insertar un vértice donde se pulsó y borrar el contorno; en la región, el de
  antes; sin objeto, encajar, rejilla y malla. Cada entrada es la acción del menú hecha sobre el
  objeto elegido; las que piden valores abren su diálogo y se aplican al objeto, sin otro clic.
- **Una consulta sola (D4)**: el botón derecho sobre una consulta dibujada la muestra, copia sus
  valores (texto con tabuladores) o la borra sola; Consulta > Borrar una consulta hace lo mismo con
  un clic (regla 3).
- **La barra de herramientas (D5)**: diez grupos, como los de Slip2D, con las acciones que tienen
  icono; cinco acciones reciben el icono que ya tienen en Slip2D (informe, nivel freático, línea
  piezométrica, sísmico, grieta de tracción). Ver > Barra de herramientas la oculta.
- **La regla (D7)**: Ver > Regla, en los bordes superior e izquierdo, al paso de la rejilla y en las
  unidades mostradas.
- La ayuda describe cada entrada nueva (el censo de la 032 lo exige) y todo texto tiene su español.

## Los tests

`tests/test_interface_v0150.py` (15): cada interruptor mueve el punto enganchado (SNAP lleva al
vértice y apagado lo deja; ORTHO escuadra con el último vértice) o su ajuste (OSNAP, F8, F3); GRID y
F7, un estado; la imagen del ancho pedido sobre blanco, la leyenda a la derecha, la vista vacía; el
portapapeles; los contextuales (vértice antes que segmento, una restricción en el segmento elegido,
un vértice insertado donde se pulsó, un contorno borrado, una acción con diálogo hecha sobre el
objeto, el menú del dibujo y el del lienzo vacío); una consulta hallada, borrada sola y por el menú;
la barra (cada acción con icono y en un menú; se oculta) y la regla (marcas al paso de la rejilla).

La lista de la guía de interfaz: las acciones nuevas están en su menú, con `tr()` y su español, y con
el mismo nombre e icono que en Slip2D cuando hacen lo mismo; las de la figura se deshabilitan sin
modelo, diciendo por qué; ningún test abre un diálogo modal.
