# OGR FEM2D v0.0.126

**Spec 028, parte C (T9 a T12): el dinámico en el modelo, el archivo, los resultados y las
operaciones.**

## Lo nuevo

- **El modelo** (D8–D18, D22): `Model.dynamics` (`Dynamics`: el paso de tiempo, sin valor por
  defecto; γ y β; Rayleigh por coeficientes o por dos frecuencias y una razón; la masa; la gravedad;
  la velocidad inicial) con sus **funciones del tiempo**, sus **cargas dinámicas** (fuerza en un
  vértice, tracción en un tramo, desplazamiento, velocidad o aceleración impuestos y la onda que entra,
  por su velocidad o su aceleración, de afloramiento o incidente), sus **contornos dinámicos**
  (absorbente, con su medio o el de al lado; campo libre; atado; muelles, amortiguadores y masas en un
  vértice) y sus **puntos de control**; `Stage.dynamic` con el tiempo de su final. Las cargas y los
  contornos van por fases, como las condiciones. `model/dynamic.py`: las reglas (`dynamic`), la
  traducción a la fase del motor, la lectura de registros y los elementos por longitud de onda.
- **La traducción**: los contornos dinámicos ocupan el sitio de las restricciones de su tramo en las
  fases dinámicas, y un movimiento impuesto el de su componente; los pasos son los menos que caben sin
  pasar del paso de los ajustes; el terreno tiene la masa de su peso, actúe o no; los laterales atados
  se emparejan por su cota y, si la malla no los empareja, se dice cuáles.
- **El archivo 25** (D25): `dynamic` en cada fase y `dynamics`; lee la 24. **La huella**: todo entra
  solo si hay una fase dinámica (un modelo sin ella conserva la suya), las funciones por su lugar,
  sin nombres.
- **Los resultados** (D20, D21): `/stages/NNNN/dynamic` (la velocidad, la aceleración y los máximos de
  cada nudo, los tiempos y las historias, con el paso y el error); las magnitudes `v_x`, `v_y`, `v`,
  `a_x`, `a_y`, `a` y los máximos, en los nudos como el desplazamiento, solo en una fase dinámica;
  `results/dynamic.py`: las historias de varias fases seguidas en el convenio del usuario, su CSV y
  **el espectro de respuesta**, exacto entre muestras.
- **Las operaciones** (16, el grupo `dynamic`): `dynamic_settings`, `stage_dynamic`,
  `time_function_set`, `time_function_import` (un registro de un archivo, con lo que tiene de
  irregular), `time_function_delete`, `dynamic_load_set` y `_delete`, `dynamic_boundary_set` y
  `_delete`, `history_point_add` y `_delete`, `dynamic_get`, `natural_frequencies`, `history_get`,
  `response_spectrum` y `history_table`. El catálogo, regenerado.
- **El informe** (regla 12): los pasos de cada fase, el esquema, Rayleigh, la masa, la gravedad, la
  velocidad inicial, qué hace una tabla después de su final, cómo entra cada onda, la columna elástica
  del campo libre y los elementos en la onda más corta; todo con su traducción.

## Lo encontrado

- **Sin condición, un lateral toma la restricción por defecto**: un modelo que suelta los laterales
  en las fases dinámicas tiene que decirlo con una condición libre, o un contorno dinámico; desactivar
  la condición no basta. Es la regla de siempre (spec 004), y lo dice el test que lo usa.
- **El espectro de un registro con el escalón de una aceleración constante** da el doble de la
  estática, como debe, y un oscilador muy rígido sigue a su base (la mayor aceleración del registro).

## Comprobado

- `tests/test_dynamic_model_v0126.py` (30): la columna que cae, dibujada, mallada y calculada; los
  pasos; el reloj de varias fases; la masa sin el peso; los contornos en lugar de las restricciones; un
  lateral en dos tramos; los movimientos, las tracciones (la presión hacia dentro) y las fuerzas; las
  ondas y su medio; los laterales atados y lo que se niega; Rayleigh de dos frecuencias; las frecuencias
  naturales; cada regla; las ediciones (vértices que se mueven, lo que depende de un contorno, una fase
  más y una menos); el archivo de ida y vuelta, la 24 y los tipos; la huella; los registros; los
  elementos en la onda.
- `tests/test_dynamic_results_v0126.py` (12): el archivo de resultados como lo dio el motor; las
  magnitudes de los nudos; las historias con sus signos; la tabla; **el espectro contra una integración
  de orden 8 (10⁻⁹)** y sus límites; **todo el trabajo por las operaciones**, de los ajustes al
  espectro, con el informe.
- Los censos: el catálogo de operaciones, cada edición con su operación, cada texto del informe con su
  español, la versión 25 del archivo en los tests que la miran.
- Mutaciones, 11 de 11: las restricciones del tramo que quedan bajo un contorno absorbente; la masa de
  un terreno sin peso, nula; los pasos redondeados hacia abajo; cm/s² como m/s²; el dinámico siempre en
  la huella; el segundo lateral emparejado al revés; el instante común de dos fases dos veces; el signo
  de las tensiones de una historia; el término 2ζs/ω³ del espectro; los máximos del último paso; las
  historias del primer punto para todos.
