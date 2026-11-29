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

## T13 — Los incrementos en el `.h5`, el progreso por iteración y cancelar dentro de la fase (2026-11-29)

**El `.h5` guarda los incrementos de cada fase** (D11): de cada uno, el factor de carga inicial y
final, cómo terminó (`converged`; `floor`, por el suelo de redondeo y no por la tolerancia; `cut`,
partido, con el motivo que dio el motor), sus iteraciones y los residuos de más de la búsqueda
lineal. `StageOutcome.increments` vuelve a entrar en la comparación: una fase leída del archivo es
igual a la del motor, incrementos incluidos.

**Una fase que no converge deja escrito hasta dónde llegó** (D2, RF-3). La fase no se escribe, como
antes; el archivo gana `/failed`, con el factor de carga alcanzado, el incremento más pequeño
probado, todos sus incrementos (el último, `failed`) y la historia del residuo. Para eso el error
del motor lleva ahora `increments` y `stage_history`: cuatro líneas en `solver.py`, que no mueven
ningún número.

**El formato del `.h5` no cambia de versión.** Los incrementos y `/failed` son opcionales, como los
valores recuperados de la v0.0.15: un archivo anterior se lee como antes y dice que no los tiene
(`Results.increments(k)` es `None`), y un programa anterior lee los archivos nuevos.

**El progreso, por iteración** (D10, RF-10). `calculate` oye cada iteración del motor y la cuenta:
el incremento, los que la fase va a probar como mínimo, sus factores de carga, la iteración de
cuántas, el residuo y las particiones. Con él y sin él los resultados son los mismos.

**Cancelar dentro de una fase** (D10). `should_stop` se pregunta antes de cada corrección, además de
entre dos fases. La fase a medias no se escribe, las anteriores quedan, y el `.h5` dice `cancelled`
y en qué fase.

**El trabajo en subproceso** escribe una iteración como mucho cada 0.1 s, y mira el archivo de
parada al mismo ritmo. No se pierde ninguna: el progreso lleva las últimas 200 iteraciones oídas
(`recent`) y cuántas van (`seen`), y quien lo lee de vez en cuando puede reconstruir el registro
entero. El resumen del trabajo dice el factor alcanzado, y su resultado lleva además las últimas
iteraciones oídas, para quien no llegó a leerlas mientras corría.

**El informe** dice, por fase resuelta, sus incrementos, los partidos, el máximo de iteraciones de
uno y la tolerancia; los que convergieron por el suelo de redondeo (D12, RF-4), solo cuando los
hay; y de la fase que no convergió, el factor de carga alcanzado y el incremento más pequeño
probado. La operación `results_open` devuelve lo mismo.

**El test**, `tests/test_results_increments_v0017.py`, 15 tests. El modelo del programa es elástico
hasta la spec 008, así que una fase que plastifica, se parte o no converge se alcanza poniendo en
la entrada del motor el material de Tresca que el motor ya tiene (`_Plastic`, en el propio test).
La faja de `_models.strip` (b = 1 m) a 30 kPa y después a 100 kPa, con c = 10 kPa:

- la carga de Prandtl es (2 + π) c = 51.4 kPa (de Souza Neto et al. 2008, ec. 7.178). La primera
  fase plastifica y converge; la segunda no se puede aguantar y se para en el 49 % de su carga, a
  **1.25 veces la de Prandtl**. Queda por encima porque la malla es muy gruesa (un lado de elemento
  bajo la faja), y una solución en desplazamientos no subestima la carga de colapso. El test pide
  que esté entre 1.0 y 1.5 veces: es una comprobación de que el factor alcanzado tiene sentido
  físico, no una validación (la validación es el caso 008);
- los incrementos y la historia del archivo son los del error del motor, uno a uno;
- las iteraciones que oye `progress` son la historia de cada fase, una a una;
- un archivo sin incrementos se lee y lo dice; unos incrementos a medio escribir se rechazan;
- con una tolerancia que ninguna aritmética alcanza (1e-300), una fase elástica converge por el
  suelo de redondeo, y el archivo, la operación y el informe lo dicen;
- parar en la primera consulta, entre dos fases, dentro de la segunda fase y en mitad de una fase
  larga: cada una deja escritas las fases que debe.

Se adaptaron dos tests de la spec 006 que listaban los avisos de un cálculo y no esperaban las
iteraciones: `test_api_analysis_v0013` (su contexto de prueba las deja pasar) y
`test_results_progress_v0012` (la lista lleva ahora las dos iteraciones de la fase que se resuelve).
El segundo lo encontró la suite entera, no yo.

**Hallazgo, sin corregir (regla 6): una fase que no cambia nada, después de una fase plástica, se
resuelve.** Lo encontré al montar el test, con las dos fases a la misma carga por error:

- la primera fase converge con la tolerancia de 1e-7, y deja un desequilibrio de ese orden;
- el motor decide que una fase «no cambia nada» cuando su desequilibrio es menor que 1e-12 de las
  fuerzas en juego (`NO_LOAD`). El que dejó la fase anterior es cien mil veces mayor, así que la
  segunda fase se resuelve: 20 incrementos de dos iteraciones, **todos convergidos por el suelo de
  redondeo**;
- el resultado es bueno (el equilibrio queda mejor que antes), pero cuesta 20 incrementos, la fase
  sale como «resuelta» y el informe dice «convergidos por el suelo de redondeo: 20».

Hoy no le pasa a ningún modelo del programa, que es elástico: una fase elástica converge hasta el
redondeo. Le pasará al primer modelo plástico de la spec 008 con una fase sin cambios. No lo he
tocado: decidir cuándo una fase no cambia nada es del motor (spec 002) y mueve qué fases salen como
resueltas. Propuesta para la 008: que el umbral de «no cambia nada» tenga en cuenta la tolerancia
con la que convergió la fase anterior.

Mutaciones, 24 de 24 cazadas. En el archivo: las iteraciones y las búsquedas de un incremento
cambiadas de sitio; el motivo de una partición sin escribir; unos incrementos a medias leídos; una
tabla de otra forma leída; una fase leída sin sus incrementos; el estado «por el suelo» contado al
revés. En el motor: los incrementos fuera de la comparación; el error sin el incremento que falló;
el error sin su historia. En el cálculo: sin escribir hasta dónde llegó la fase; sin decir el factor
alcanzado; el motor sin preguntar si para; una parada dentro de la fase dicha «incompleta»; las
particiones sin oír; los incrementos previstos sin contar las particiones; los factores de carga al
revés. En el trabajo: todas las iteraciones escritas; todas guardadas; el archivo de parada mirado
en cada iteración; el resumen sin el factor alcanzado. En el informe y la operación: el suelo de
redondeo sin decir; la fase no convergida sin decir (en los dos); un archivo anterior diciendo
incrementos que no tiene.
