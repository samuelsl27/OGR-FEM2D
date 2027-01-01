# v0.0.207 — Los resultados

Fecha: 2027-01-01. Spec 040, parte F (T38–T48). No cambia ningún resultado del cálculo: solo se guarda y se enseña más.

## Qué se encontró

- **La leyenda de un desplazamiento de milímetros decía 0.00 en todas sus marcas** (I-07): dos decimales fijos.
- **La vista de Interpretar se abría pequeña** y no se encuadraba al maximizar (I-08), y los puntos de una consulta solo
  se podían pinchar (I-09).
- **El plan de la pérdida de volumen tenía un signo cambiado**, y proponía integrar por trapecios, que con seis nudos no
  es exacto. Corregido antes de programarlo.
- **La ayuda y la operación decían que la deformada abría las juntas XFEM**, y no lo hacía. La leyenda sí decía la verdad.
- La línea sin rótulo de I-39 no se reproduce: Interpretar no dibuja las marcas del campo.

## Qué cambia

- **La leyenda lleva los decimales que pide su rango**: los justos para que ninguna marca se mueva más de la centésima
  del paso. Desde 1e5 y por debajo de 1e-3, notación científica.
- **La vista se encuadra con la ventana** hasta que se mueve. **Los puntos de una consulta se escriben** en la barra,
  también con `@dx, dy` y `@d<a`.
- **Las magnitudes van en grupos con título y en orden fijo**, la fase elegida se conserva, y la leyenda dice qué más está
  dibujado. Las gráficas de los soportes llevan unidad en los ejes (I-38, I-53).
- **Consulta > Tensión normal a una línea y Tensión tangencial a lo largo de una línea** (005-03): `line_sigma_n` y
  `line_tau` en `results_query`. En el vértice de una polilínea hay un valor por tramo.
- **Consulta > Pérdida de volumen** (006-02), y la operación `volume_loss`: el volumen de asiento, el área que pierde la
  excavación y su cociente. No se da ningún valor típico: las fuentes no se han conseguido.
- **La historia de un punto admite el flujo y el calor** (018-12). Si todas las fases tienen tiempo, el eje es el tiempo.
- **Estadística > Estadística de las juntas** (027-04), y las tablas de revestimientos, bulones y juntas, en CSV.
- **La presión del agua dentro de cada junta** se guarda y se enseña en Valores de las juntas, en su tabla y en su
  gráfica (036-11). Un archivo anterior no la tiene.
- **La deformada abre las juntas XFEM** (037-03): cada parte de un elemento cortado se dibuja con sus nudos.
- **Las repeticiones de la caída frágil** (008-07) se guardan por fase y salen en el informe.
- **El informe se guarda en PDF**, en A4 (005-02). Sin dependencias nuevas.

## Tests

- `test_results_v0207.py` (13). Las tensiones en una línea se comparan con JCZ (2.26) y (2.27) y, en tres radios de un
  hueco con 30 y 15 MPa, con Kirsch al 1 % de p0. La pérdida de volumen, con campos de área conocida y con el teorema de
  la divergencia al redondeo; con ν = 0.495, V_s y el área perdida difieren un 1.6 % (tolerancia escrita antes: 3 %). La
  historia, con el caso 045 al 1 %. La presión de las juntas, con γw (h − y). La separación de las caras XFEM, con d_n.
- `test_gui_results_v0207.py` (13).

## Suite

La suite entera, con las partes E, F y G juntas (v0.0.206 a v0.0.208, que van en un solo commit), en una copia del árbol,
`ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 8`: **3270 tests, 3269 en la primera pasada**. Lo que faltó era de los
tests, no del programa, y los dos archivos corregidos pasan enteros (no se ha repetido la suite por ellos):

- `test_interpret_v0154.py` buscaba la escala escrita en la última línea de la leyenda, que ahora dice qué más se dibuja;
- `test_gui_minor_v0208.py` no devolvía a Qt su función de preguntar por un archivo tal como era.
