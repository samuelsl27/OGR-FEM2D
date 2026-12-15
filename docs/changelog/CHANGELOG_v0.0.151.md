# OGR FEM2D v0.0.151

**Spec 037, parte B (T7 y T8): los atajos de Slip2D y varias ventanas.** Sin cambios en el cálculo.

## Lo hecho

- **Los atajos (D6), decididos por la propietaria** («Sí, así»): una tabla, `menus.SHORTCUTS`, que
  la ventana aplica y la ayuda lee. Los de OGR Slip2D donde la acción es la misma: Ajustes del
  proyecto Ctrl+J; contorno exterior Ctrl+1, de material Ctrl+2, nivel freático Ctrl+3, línea
  piezométrica Ctrl+5, grieta de tracción Ctrl+6. **F9 (Calcular) y F10 (Interpretar) se quedan**,
  como los enseñan la ayuda y los tutoriales; Calcular lleva además Ctrl+T e Informe Ctrl+I, los de
  Slip2D. Lo propio de este programa va a teclas que Slip2D no usa: excavación Ctrl+E, contorno de fase
  Ctrl+Mayús+E, junta Ctrl+Mayús+J, **asignar Ctrl+Mayús+A** (Ctrl+A ya no asigna, lo que la 006
  quería evitar). El enganche general, en el interruptor SNAP y en Ctrl+F9 (el F9 de Slip2D es aquí
  Calcular).
- **Varias ventanas (D8; 006 D6)**: Archivo > Nueva ventana (Ctrl+Mayús+N) abre otra ventana del
  programa con su propio modelo; Ventana > Ventanas abiertas las lista y trae al frente la elegida.
  Independientes, como en Slip2D: dos ventanas sobre un mismo modelo dejarían que una cambiara los
  resultados de la otra sin aviso.

## Lo encontrado

- **Un test con una carrera de tiempos** (regla 6, informado sin corregir): en la suite de la parte A,
  `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr` falló una vez con `KeyError` del
  trabajo seguido, con la máquina cargada por los ocho tramos: el cálculo termina antes de que llegue
  ningún aviso de progreso y el test lee una clave que no existe. Solo pasó dos veces seguidas. No
  tiene que ver con la interfaz (la 037 no toca el cálculo); para la propietaria: blindarlo (leer con
  `.get`) o moverlo a la vía en serie.
- La tabla de atajos vivía repartida en 30 llamadas; ahora un test compara la ventana con la tabla,
  la tabla con los de Slip2D y comprueba que ninguna tecla está dos veces.

## Los tests

En `tests/test_interface_v0150.py`: la ventana es la tabla; los de Slip2D donde la acción es la misma,
F9 y F10 se quedan, ningún Ctrl+A; ninguna tecla dos veces (con F8, F3 y Ctrl+F9); Ctrl+F9 cambia el
enganche general; dos ventanas, dos modelos, la lista con la actual marcada y la ventana cerrada
fuera de la lista.
