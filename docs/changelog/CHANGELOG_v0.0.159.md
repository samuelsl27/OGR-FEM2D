# OGR FEM2D v0.0.159

**Spec 033, parte D (T1b, T13 y T14): los casos 084 a 086 y el cierre.** Sin tocar `rust/` ni el
núcleo.

## Lo nuevo

- **084 (VER-THM-05)**, el deshielo de una columna de agua contra Neumann: 400 Q4, tres fases de 10, 50 y
  100 días con 10 pasos cada una.
- **085**, la congelación en tres zonas de Lunardini (Tubini et al. 2021, ap. F; McKenzie et al. 2007):
  la barra de su tabla F1, las sólidus −0.1, −1 y −4 °C, pasos de una hora.
- **086 (VER-THM-11)**, la conductividad de Côté y Konrad de la arena de Fairbanks y la arcilla de Healy
  frente a S_r, helada y sin helar, en columnas de once capas.
- **Ayuda > Cálculos**: la página «Calor: el agua que se hiela», con sus fuentes, sus valores por
  defecto y los tres casos (el censo de la ayuda pide que cada caso esté en un cálculo).
- Los tres, escritos antes de medir (T1b), con sus tolerancias del prototipo de una dimensión
  (`comprobaciones/cambio_de_fase.txt`) y de la forma escrita aparte (`conductividad_thm11.txt`); sus
  modelos en sus carpetas; las fichas de trabajo VER-THM-05 y -11 con su «Seguimiento».

## Lo encontrado

- **El programa es el prototipo**: el mayor error de 084 en los 3 m de arriba, 0.0699 °C, y los de 085,
  0.0214, 0.0833 y 0.0501 °C, son los del prototipo a sus cifras. El error lo pone la malla, no el paso.
- **084, el frente**: a 0.125, 0.274 y 0.375 m; Neumann, 0.118, 0.265 y 0.374 m. La ficha lee en la
  figura de la referencia 0.15, 0.30 y 0.45 m: es la lectura de la figura (a 3 m de profundidad, la ficha
  y Neumann coinciden: −1.5 y −1.1 °C).
- **Los números 081 a 083 ya eran de los casos de XFEM** (spec 031): los de esta spec, que el plan
  llamaba 082–084, pasaron a 084–086.
- **Dos tests de tiempos fallaron en la suite de la parte A** (`test_the_default_grace_stops_between_stages`
  y `test_during_the_ssr`) porque corrí a la vez la medida de los casos: repetidos solos en el mismo árbol,
  11 de 11 en verde. No es el código. Las cuatro partes van en un solo commit, con la suite entera sobre
  todas ellas.

## Comprobado

- `tests/test_cases_084_086_v0159.py` (4): los tres casos dentro de tolerancia y los modelos de las
  carpetas, los construidos.
- **La suite entera** sobre las cuatro partes (con el registro, `--jobs 6`: con 8 murieron dos tandas
  por falta de memoria, con 86 de 121.6 GB comprometidos en reposo por procesos de otras sesiones):
  **2838 de 2842**. Dos fallos de los tests que releen archivos de versiones antiguas, corregidos después
  y en verde solos; y los dos de tiempos de siempre, en verde solos (66 de 66 con los cuatro archivos).
  Las páginas de los casos: 084 a 086 «cumple».
- **El banco no se ha corrido**: sus casos son mecánicos (SSR y plasticidad, de minutos a una hora cada
  uno) y ninguno usa el análisis térmico, lo único que cambia esta versión; sin agua, el código del calor
  es el de antes.

## Anomalía de antes, sin corregir (regla 6)

- **`test_api_analysis_v0013::test_the_default_grace_stops_between_stages` falla en la suite en paralelo
  en las tres corridas de hoy** (el trabajo se mata en vez de pararse entre fases: la fase tarda más que
  la gracia con el equipo cargado) y **pasa solo**. Compara con el reloj y no está en el tramo en serie
  (`SERIAL_LANE`). Queda para que la propietaria decida si pasa al tramo en serie.
