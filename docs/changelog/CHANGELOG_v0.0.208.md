# v0.0.208 — Lo menor de la interfaz, y la lista de la guía

Fecha: 2027-01-01. Spec 040, parte G (T49–T53), la última. No cambia ningún resultado del cálculo.

## Qué se encontró

- **Exportar, en el ensayo de laboratorio y en las tablas de los soportes, no hacía nada** (I-29): el botón manda un
  «False» que se tomaba por la ruta del archivo. Un test recorre la ventana buscando la misma clase de fallo.
- **Intro pulsaba el primer botón de un diálogo**: borraba la sección elegida o cerraba la ventana. Salió al pasar la
  lista de la guía, con una captura de cada diálogo.
- **Definir materiales dejaba vacía la mitad de su alto**, y una casilla deshabilitada podía salir en rojo.
- **`solved: false` en la historia de un punto no es un fallo** (I-47): esa fase no cambia nada. Ahora lo dice.
- Cambiar una condición térmica en su tabla no perdía lo que la tabla no enseña (h, factores n, clima). Queda con test.

## Qué cambia

- **Las ventanas de archivo abren en la carpeta del modelo**, o en la última usada con él (I-10).
- **Intro aplica** en todos los diálogos. En el que solo se cierra no hace nada, salvo que tenga Calcular.
- **Se borran varias condiciones térmicas o del flujo a la vez**, sin cerrar el diálogo; al aceptar (I-86).
- **Cada material nuevo nace con un color distinto** (I-33). **El contorno infinito tiene su símbolo** (I-21), y lo
  seleccionado se ve mejor en el tema claro.
- **Añadir pilote pide las propiedades que le faltan**, como Añadir junta (I-46).
- **Una función de tiempo nueva está vacía** y entra en el modelo al aplicar (I-87). **El último ensayo de laboratorio
  vuelve** mientras la ventana está abierta (I-30); no se guarda en el modelo.
- **El informe da la adherencia de un bulón y la punta de un pilote en las unidades del modelo.**
- Las casillas que comparten fila tienen nombre para un lector de pantalla, y las listas vacías de bulones y
  revestimientos dicen cómo se añaden.

## Documentos

- La lista de la guía, componente a componente: `spec/completed/040-interfaz-y-resultados/lista-de-la-guia.md` (037-01).
- `spec/pendientes.md`: 33 entradas resueltas y cuatro nuevas (040-01 a 040-04).
- Tres puntos más en el pedido a OGR-GUI, **sin enviar**.

## Tests

- `test_gui_minor_v0208.py` (20). Las unidades del informe, con las definiciones de la libra y del pie.

## Suite

La suite entera, con las partes E, F y G juntas (v0.0.206 a v0.0.208, que van en un solo commit), en una copia del árbol,
`ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`: **3270 tests, 3269 en la primera pasada**. Lo que faltó era de los
tests, no del programa, y los dos archivos corregidos pasan enteros (no se ha repetido la suite por ellos):

- `test_interpret_v0154.py` buscaba la escala escrita en la última línea de la leyenda, que ahora dice qué más se dibuja;
- `test_gui_minor_v0208.py` no devolvía a Qt su función de preguntar por un archivo tal como era.
