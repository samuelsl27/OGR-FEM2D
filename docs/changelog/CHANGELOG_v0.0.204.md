# v0.0.204 — Los diálogos: caben, no esconden nada y no aplican en silencio

Fecha: 2027-01-01. Spec 040, parte C (T19–T24). No cambia ningún resultado del cálculo.

## Qué se encontró

- **Varios diálogos no cabían en la pantalla** y dejaban los botones fuera (REP-17, I-05, I-34).
- **Define Materials aplicaba en silencio** al cambiar de material, y si la operación lo rechazaba pasaba igual al
  siguiente. Los de propiedades (revestimiento, juntas, bulones, térmica, flujo, hidráulica) hacían lo contrario:
  perdían lo escrito sin decirlo (I-52, I-88).
- **Mesh Setup borraba los valores de la malla graduada** al pasar a Mapped (I-16).
- **Nueve mensajes decían «A box does not hold a number»** sin decir cuál (I-84).
- **En las funciones de tiempo «0,5, 1» se leía como tres números** y se guardaba el punto (0, 5).

## Qué cambia

- **Un formulario que no cabe se desplaza**, con los botones y el mensaje fijos debajo. El mensaje tiene un alto fijo:
  ya no agranda el diálogo.
- **Lo que no aplica se deshabilita**, con un texto que dice qué elegir para usarlo. Antes se escondía y el formulario
  cambiaba de forma. Los cuadriláteros solo se eligen con la malla mapeada.
- **Con cambios sin aplicar se pregunta una vez**: Aplicar, Descartar los cambios o Cancelar, al cambiar de material o
  de propiedad, al cerrar y con Esc. El botón Cancelar no pregunta: ya lo dice. Un rechazo se queda donde está.
- **Los números se comprueban al escribirlos**: la casilla o la celda se marca y el mensaje dice su nombre, o su fila y
  su columna.
- **Las tablas de puntos** aceptan coma, punto y coma, tabulador o espacios. El separador decimal es el punto: «0,5, 1»
  se rechaza diciendo la línea.
- **Mesh Setup recuerda** lo de los otros tipos de malla mientras el modelo está abierto. El botón Mesh se enciende
  cuando están los números que hacen falta; si no, dice cuál falta.
- **«No thermal property»** está arriba y deshabilita el formulario (I-74). La tabla de componentes se ve desde su
  primera columna al cambiar de propiedad (I-80).
- **Un geosintético no guarda un coeficiente de dilatación** escrito antes de cambiar la formulación: no lo usa.

## Tests

- `test_gui_dialogs_v0204.py` (18). Mide todos los diálogos de la ventana, en inglés y en español.
- Siete tests miraban que una fila estuviera escondida; miran ahora que esté deshabilitada.
- `test_gui_materials_v0014.py`: cambiar de material ya no aplica solo.
- `test_gui_quadrilaterals_v0086.py`: el diálogo ya no deja elegir un cuadrilátero con la malla graduada; el rechazo de
  la operación se prueba llamándola.
- `test_gui_units_v0202.py`: la J se escribe con el geosintético elegido, que es quien la usa.
- Tres tests leían «10.0» en una casilla que ahora escribe «10», como las demás.

## Suite

La suite entera, con las partes C y D juntas (v0.0.204 y v0.0.205, que van en un solo commit), en una copia del árbol,
`ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`: **3208 tests, todos en verde, en dos pasadas**. En la primera
el equipo se quedó sin memoria (había otros cálculos en marcha): un test falló con `MemoryError` y el trozo 6 de 8 murió
antes de acabar. Los 40 archivos que faltaban se repitieron aparte, con `--jobs 4`: 441 tests de 441.
