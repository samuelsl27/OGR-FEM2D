# La lista de la guía, componente a componente (D40, 037-01)

Pasada el 2027-01-01 sobre la v0.0.208, con la «Lista por componente» de `spec/constitution/guia-de-interfaz.md`.

**Cómo**: un guion abrió, en español, cada diálogo de la ventana del modelo (53, con dos modelos) y los de Interpretar,
midió lo que se puede medir y guardó una captura de cada uno; las capturas se miraron una a una. Se abrieron en Windows
con la pantalla virtual de Qt, no en una sesión de uso: el tacto del programa en la mano lo cubre la revisión de la
reproducción (D40).

## Lo que salió, corregido en la v0.0.208

| Componente | Qué pasaba | Ahora |
|---|---|---|
| Todos los diálogos con botones en el formulario | Intro pulsaba el primer botón: borraba la sección elegida, añadía un material o cerraba la ventana | Intro aplica. En un diálogo que solo se cierra, no hace nada, salvo Calcular donde lo hay |
| Definir materiales | La mitad del alto quedaba vacía y el formulario, en una franja de 240 px | El formulario ocupa todo el alto |
| Ajustes del flujo, condición térmica | Una casilla deshabilitada y vacía salía en rojo | Solo se marca lo que se pide |
| Climas | «Measured», sin traducir | «Medida» |
| Cargas y contornos dinámicos, puntos de control, ajustes de la malla y del cálculo, ensayo de laboratorio, variables aleatorias | Casillas sin nombre para quien oye el diálogo en vez de verlo, y en los mensajes | Cada una lleva el de su fila |
| Lo seleccionado en el lienzo | En el tema claro, 2.4 a 1 de contraste | 3.3 a 1 |
| Bulones y revestimientos, sin ninguno | No decían con qué orden se añaden | Lo dicen |
| Opciones de los contornos de Interpretar | F1 abría la primera página | Abre la de Interpretar |

## Por tipo de componente

| Lista | Componentes | Resultado |
|---|---|---|
| **Acción** | Las 22 de la 037 y las de esta spec | Todas en un menú, con texto traducido y una razón cuando están deshabilitadas: lo comprueban los censos de `test_gui_window_v0014` y `test_help_v0145` |
| **Diálogo** | Los 53 de la ventana y los de Interpretar | Título, bloques, unidad, convenio y validación, vistos en la captura. Que quepa en 640 px, el botón que aplica, los nombres de las casillas y el rojo, con test (`test_gui_dialogs_v0204`, `test_gui_minor_v0208`) |
| **Lienzo** | Regla, filtro, transformar con clics, resaltado, anotaciones, contorno infinito | El cursor responde en 5 ms como mucho con la malla del caso 005 (56 367 nudos); la guía pide 400. Los colores son los de la suite. El contraste de la selección es de 3.3 a 1 en el tema claro y de 6.6 a 1 en el oscuro |
| **Proceso largo** | Preparar el cálculo, la cola, cancelar | Con test (`test_gui_compute_v0205`) |
| **Resultado** | Leyenda, deformada, fase de referencia, gráficas, tablas, pérdida de volumen, estadística de los soportes | La leyenda dice magnitud, unidad, convenio, fase y procedencia. Las tablas y las gráficas llevan la unidad en la cabecera y se exportan |
| **Mensaje** | La ventana de problemas, los avisos, los estados vacíos | Cada problema dice dónde se arregla (`test_gui_problems_v0203`). Las tablas vacías dicen con qué orden se llenan |

## Lo que no aplica

- «El mismo nombre e icono que en Slip2D»: las acciones propias de FEM2D (pérdida de volumen, tensiones en una línea,
  juntas XFEM) no están en Slip2D.
- «Toda opción mueve el número»: las de dibujo y de exportar no tocan el cálculo.
