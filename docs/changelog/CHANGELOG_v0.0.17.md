# OGR FEM2D v0.0.17

**Fase 2, segunda parte: los ajustes del cálculo en el modelo, en las operaciones y en la interfaz**
(spec 007, parte B). Lo que la parte A fijó en el motor (la tolerancia, los escalones, las
particiones, la búsqueda lineal) llega aquí al archivo del modelo, a su operación, al `.h5`, al
informe y a la ventana de cálculo. Este archivo cuenta lo que fue entrando, tarea a tarea.

## T11 y T12 — Los ajustes del cálculo en el modelo y su operación (2026-11-29)

Van en un mismo commit: el censo de las operaciones (`test_api_model_v0013`) exige que cada edición
pública del modelo tenga la suya, así que la edición de la T11 no queda en verde sin la operación de
la T12.

**El modelo** (D9). `model.SolverSettings`, un bloque por modelo y el mismo para todas sus fases:
`tolerance`, `max_iterations`, `max_cuts`, `steps`, `factors`, `automatic` y `line_search`. Sus
valores por defecto se leen del `Stage` del motor, los del estudio de la T7: un modelo que no dice
nada se resuelve como antes. D9 nombraba cuatro ajustes; entran además el tamaño automático (D3,
modificada el 2026-11-28) y la búsqueda lineal (T9), que el motor ya tenía y que cambian el número.

**El archivo, versión 2.** La sección `solver` se escribe siempre, con sus valores (regla 12). Un
archivo de la versión 1 no la tiene: se lee con los valores por defecto del programa que lo lee y se
guarda como 2. Los `modelo.ogrfem2d` de los casos 005 a 007 son archivos de la v0.0.15 y no se han
tocado: el test los lee así.

**La huella del modelo incluye los ajustes**, porque mueven el número. Consecuencia: **los
resultados calculados con una versión anterior quedan obsoletos** con esta, aunque el modelo no
haya cambiado. Hay que volver a calcular.

**La traducción.** Cada fase del motor recibe los ajustes del modelo (`translate.stage_settings`).

**Decisión tomada al programar, por confirmar con la propietaria: en un modelo con todos los
materiales elásticos, cada fase se resuelve con un escalón diga lo que diga el modelo.** Es la
decisión del 2026-11-29 (T7: «un modelo elástico se traduce con un escalón») llevada a los ajustes
nuevos. Lo que implica:

- `steps`, `factors` y `automatic` se guardan y cambian la huella, pero no llegan al motor mientras
  el modelo sea elástico; la tolerancia, las iteraciones, las particiones y la búsqueda lineal sí
  llegan.
- Con el resultado va lo que recibió el motor: «escalones: 1, el modelo es elástico», no el 20 del
  modelo.
- Hoy todo modelo es elástico (el Mohr-Coulomb del modelo es de la spec 008). El camino con una ley
  plástica está escrito y probado en la función (`stage_settings` con una ley de Mohr-Coulomb), y
  es el que usará la 008.
- La alternativa era respetar lo que diga el modelo siempre: entonces el valor por defecto, 20
  escalones, cuesta 20 actualizaciones de cada punto en cada fase elástica sin mover el número (la
  suite pasaba de 24 a 53 minutos, T7).

**Lo que decide el resultado** (`deciding_values`) sale ahora del modelo, con su motivo: «el valor
por defecto del programa (spec 007, estudio de la T7)» o «dado por el usuario». Gana la búsqueda
lineal y, con una ley plástica, el modo de los escalones. Desaparecen dos textos que ya no se
dicen: «el defecto del motor (D9)» y su variante de los escalones.

**La edición** (`edit.set_solver`), comprobada con las reglas del motor (regla nueva `solver` en
`model.problems`). `steps`, `factors` y `automatic` son tres maneras de repartir una fase: la que
se da es la que se toma y quita las otras dos; dos a la vez se rechazan.

**La operación**, `analysis_configure`, el nombre de la de OGR Slip2D que configura su análisis en
una llamada con argumentos tipados. Sin argumentos no cambia nada y devuelve los ajustes. Devuelve
también `deciding`, lo que irá con el resultado. Está en la línea de órdenes y en el servidor MCP
por el registro, como las demás; el catálogo (`docs/operaciones/catalogo.md`) está al día.

**El test**, `tests/test_solver_model_v0017.py`, 19 tests:

- los valores por defecto son los del motor;
- guardar y abrir es una identidad en las tres maneras de repartir; la versión 1 se lee con los
  valores por defecto y se guarda como 2; una versión 1 con la clave, una 2 sin ella o un valor de
  otro tipo se rechazan por su nombre;
- la huella cambia con cada uno de los siete ajustes y vuelve con él;
- con una ley plástica los siete llegan al `Stage`; en un modelo elástico, un escalón y el resto;
- **regla 7**: la zapata rígida del caso 008 en la malla gruesa de su estudio, resuelta con lo que
  la traducción da al motor para tres modelos (los valores por defecto, 5 escalones, tolerancia
  1e-2), da tres presiones distintas;
- lo que va con el resultado es lo que recibió el motor, y el `.h5` lo lleva;
- la edición rechaza por su nombre lo que no existe o no vale, y deshacer devuelve el mismo objeto;
- la operación: cada argumento llega al modelo en un paso de deshacer; un argumento desconocido, un
  valor de otro tipo y lo que el modelo rechaza, cada uno con su nombre; desde la línea de órdenes,
  la misma respuesta y el mismo rechazo.

Se adaptaron cuatro tests anteriores al formato nuevo:

- `test_model_file_v009`: la versión del archivo es 2, y la posterior que se rechaza, 3;
- `test_model_input_v009`: la regla `solver` en la tabla de reglas;
- `test_solver_settings_v0016`: `translate.solver_steps` es ahora `translate.stage_settings`;
- **`test_validation_cases_v009`, y esta hay que saberla.** Pedía que el `modelo.ogrfem2d` de cada
  caso, leído y vuelto a escribir, diera los mismos bytes. Ya no puede: los archivos de los casos
  son de la versión 1 y el programa escribe la 2. **No he tocado los archivos de los casos.** El
  test pide ahora que sean iguales salvo lo que añade la versión 2: su número y la sección
  `solver`, con los valores por defecto. La otra salida es reescribir los tres archivos en la
  versión 2 y dejar el test como estaba: es tocar los casos, y lo decide la propietaria.

**Lo que encontró la suite entera** (dos fallos en la primera corrida, corregidos antes del commit):
el de arriba, y que la regla `solver` no tenía su frase para la ventana (`gui/problems.py`, con su
traducción), que un censo exige de cada regla del modelo.

Mutaciones, 18 de 18 cazadas: la tolerancia por defecto del modelo distinta de la del motor; la
versión 1 obligada a traer `solver`; el archivo escribiendo las iteraciones como particiones; el
lector olvidando lo que dice el archivo; la huella sin los ajustes; la traducción sin dar los
ajustes a las fases; un modelo elástico con los escalones del modelo; la búsqueda lineal siempre
puesta; las particiones del motor tomadas de las iteraciones; todo ajuste dicho «por defecto»; un
modelo elástico diciendo los escalones del modelo; la manera de repartir dada sin quitar las otras;
dos maneras a la vez aceptadas; cero escalones aceptados; el modelo sin comprobar sus ajustes; la
operación sin la tolerancia; el paso de deshacer con otro nombre; y las claves de `automatic` sin
comprobar.
