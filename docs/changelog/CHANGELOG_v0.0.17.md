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

## T14 — La interfaz: los ajustes del cálculo y la ventana de cálculo por iteración (2026-11-29)

**Análisis → Ajustes del cálculo** (`gui/dialogs/solver_settings.py`), justo después de los ajustes
del proyecto. Dos bloques:

- **Convergencia**: la tolerancia (sin unidad, y el diálogo dice de qué es cociente), las
  iteraciones permitidas en un incremento y la búsqueda lineal.
- **Escalones de una fase**: escalones iguales, factores de carga o tamaño automático, y solo se
  puede escribir en la manera elegida; debajo, las particiones permitidas.

Lo que muestra sale del modelo, y lo que da es una sola `analysis_configure` con lo que cambió: un
paso de deshacer. Un rechazo (lo que no es un número, la coma incluida; lo que el modelo no admite)
se dice en el diálogo, que sigue abierto.

- **Sin valor por defecto donde no lo hay** (guía, §10): los cuatro números del tamaño automático y
  los factores de carga empiezan vacíos, «(por dar)», y aplicar sin ellos se rechaza diciendo qué
  falta. El estudio de la T7 no dio valores para el tamaño automático: sin mínimo no termina.
- **Los valores por defecto del programa, a la vista**, leídos de `model.SolverSettings` y no
  escritos aparte, con un botón que los escribe en el diálogo (Aplicar los pone en el modelo).
- **La nota de que en elástico no cambian el resultado**, y que cada fase se resuelve con un
  escalón, siempre visible: hoy todo modelo es elástico.

**La ventana de cálculo** dice, mientras una fase se resuelve, «Escalón 7 de 22 (carga de 0.3 a
0.325 de la de la fase); iteración 3 de 50; residuo 1.000e-06; particiones: 1». Sin «de 22» cuando
el tamaño es automático, que no prevé ninguno.

**El registro, por iteración.** La ventana lee el progreso cada 0.1 s, no lo oye, así que escribe
las iteraciones que el progreso trae (las últimas 200) sin repetir ninguna:

- las que cayeron entre dos lecturas porque hubo más de 200 se cuentan en una línea, no se
  inventan; el `.h5` las guarda todas;
- al terminar, las que quedaron después de la última lectura salen del resultado del trabajo. Un
  cálculo elástico termina antes de la primera lectura y aun así tiene su registro entero;
- el cuadro del registro ya no se reescribe entero en cada lectura: se añaden las líneas nuevas.
  Con 60 000 iteraciones leídas en 300 lecturas, ninguna lectura pasa de 0.25 s.

**Cancelar** para el cálculo en su próxima iteración (T13). Los textos lo dicen: «Cancelando: el
cálculo se para en su próxima iteración, o se para su proceso», y «Cancelado: las fases resueltas
antes están escritas» en lugar de «Cancelado entre dos fases».

**Una fase que no converge** se dice en el resumen con hasta dónde llegó: «Llegó a 0.4906 de la
carga de la fase; el incremento más pequeño probado fue 0.003125 de ella».

**La interpretación** dice, junto al campo, cómo se resolvió la fase que se ve (incrementos,
partidos, máximo de iteraciones, tolerancia) y, si el cálculo se paró en una fase que no convergió,
hasta dónde llegó (D11).

**La ayuda** del programa: la página «Calcular» dice lo de la ventana y lo de cancelar como son
ahora, y gana un párrafo con los ajustes del cálculo.

**El test**, `tests/test_gui_solver_v0017.py`, 12 tests. `test_gui_compute_v0015` se adaptó en el
texto de la cancelación.

**No comprobado en la ventana: cancelar en mitad de una fase larga.** Un modelo elástico resuelve
cada fase en milisegundos, y el proceso del cálculo no se puede hacer plástico desde un test. Está
comprobado una capa más abajo (`calculate` y el trabajo, T13, con una fase plástica de verdad); en
la ventana, el camino es el mismo que el de cancelar entre fases, que sí se prueba.

**Lista por componente** (guía de interfaz):

- *Acción.* En el menú Análisis; con `tr()` y su traducción; deshabilitada sin modelo, con su
  porqué. Sin atajo: no es frecuente. Sin icono: Slip2D no tiene una acción igual (sus ajustes del
  análisis son una página de los ajustes del proyecto).
- *Diálogo.* Título que dice qué se edita; dos bloques con título; los valores salen del modelo;
  los que mueven el número, señalados en la primera línea y en la nota; el botón principal dice
  «Aplicar»; Esc cierra sin aplicar; el foco sigue la lectura; probado sin `exec()`.
  - La tolerancia no lleva unidad porque no la tiene, y el diálogo lo dice.
  - La validación es al aplicar, no al escribir, como en los demás diálogos del programa.
  - «Toda opción tiene su test que mueve el número»: en la ventana ningún ajuste lo mueve, porque
    el modelo es elástico. El test comprueba que cada campo llega al modelo; que el modelo llega al
    motor y que el motor mueve el número está en la T11 y en la T7.
- *Proceso largo.* Progreso con lo que se hace (fase, escalón, iteración, residuo); Cancelar que
  para de verdad; la ventana no se congela (medido); un final con su resumen; el fallo nombra la
  fase y dice hasta dónde llegó.
- *Resultado.* Los ajustes que decidieron el resultado, a la vista en la interpretación y en el
  informe (T11); cómo se resolvió cada fase, también.
- *Mensaje.* Cada rechazo dice qué falta y cómo se escribe («como 1e-7», «como 0.25 0.5 1»).
- *Lienzo.* No aplica: no se toca.

Mutaciones, 26 de 26 cazadas, una de ellas después de reforzar el test. En el diálogo: sin dar
las particiones; sin dar los escalones iguales; los factores sin el último; el tamaño automático
dado vacío; los factores dados vacíos; el botón de los valores por defecto escribiendo los del
modelo; los valores por defecto a la vista escritos aparte; los factores siempre editables; el
diálogo cerrándose con un rechazo; la tolerancia leída siempre de lo escrito, con la coma admitida.
En la ventana principal: la acción fuera del menú; apuntada a otra operación; el diálogo aplicando
por otra operación; la acción ofrecida sin modelo. En la ventana de cálculo: cada lectura
registrando todo lo que trae; sin recordar cuántas iteraciones registró; sin decir las que se
cayeron; el final sin leer las que faltaban; las particiones sin decir; «de cuántos» dicho siempre;
la fase sin decir mientras llegan iteraciones; el resumen sin decir hasta dónde llegó. En la
interpretación: sin decir cómo se resolvió la fase; diciéndolo de una fase no resuelta; sin decir
la fase que no convergió.

**La que sobrevivía**: el cuadro del registro reescrito entero en cada lectura. Con 60 000 líneas
seguía por debajo de 0.25 s por lectura (la corrida tardaba el triple), así que el test de «no se
para» no la veía. Ahora el test cuenta cuántas veces se escribe el cuadro entero: una.

## T15 — El cierre de la spec 007 (2026-11-29)

### El barrido de la regla 12: lo que cambia el resultado va con él

| Qué | Dónde se ve |
|---|---|
| Tolerancia, iteraciones máximas, particiones máximas | «Lo que decide el resultado», con si es el valor por defecto o lo dio el usuario (T11) |
| Los escalones: uno en un modelo elástico; con una ley plástica, el modo y sus valores | Lo mismo (T11) |
| La búsqueda lineal, puesta o quitada | Lo mismo (T11) |
| **Los valores de la búsqueda lineal** (tolerancia 0.8, amplificación 5, longitud de paso de 0.01 a 25, 6 búsquedas) | **No se veían: encontrado en este barrido.** El modelo no los puede cambiar, pero cambian el resultado. Ahora van en el motivo de la fila de la búsqueda lineal, leídos de lo que recibe el motor |
| El suelo de redondeo (1e-12 de las fuerzas en juego) | Solo cuando actúa: los incrementos que convergieron por él se cuentan en el informe, en la operación y en la interpretación (T13) |
| Cómo se resolvió cada fase: incrementos, partidos, máximo de iteraciones | El `.h5`, el informe, `results_open` y la interpretación (T13, T14) |
| Hasta dónde llegó una fase que no converge | El `.h5` (`/failed`), el informe, `results_open`, el resumen del cálculo y la interpretación (T13, T14) |
| La variante del motor | Ya iba con el resultado (spec 006) |

### Lo que cambió en el código

Solo la fila de la búsqueda lineal de `translate.solver_values`, que ahora dice sus valores, con
su texto y su traducción. `test_solver_model_v0017` lo comprueba contra lo que recibe el motor y
contra los valores del libro. Dos mutaciones, las dos cazadas: otro de sus valores en el sitio de
la tolerancia, y una búsqueda quitada dicha todavía con sus valores.

### El barrido de la regla 7: ninguna opción que no haga nada

| Opción nueva | El test que demuestra que hace algo |
|---|---|
| Los siete ajustes de `Stage` | `test_solver_settings_v0016`, `test_steps_v0016`, `test_line_search_v0016`: cada uno mueve la presión de la zapata del caso 008 |
| Los siete de `SolverSettings` | `test_solver_model_v0017`: cada uno llega al `Stage`; y tres modelos que difieren en uno dan tres presiones |
| Los siete argumentos de `analysis_configure` | `test_solver_model_v0017`: cada uno llega al modelo |
| Los campos del diálogo | `test_gui_solver_v0017`: cada uno llega al modelo por su operación |
| `progress` y `should_stop` | No mueven ningún número, y eso es lo que se prueba (bit a bit con y sin ellos); `should_stop` cambia qué fases quedan escritas |
| El ritmo de escritura del trabajo (0.1 s) y las 200 últimas iteraciones | No mueven ningún número; `test_results_increments_v0017` prueba lo que hacen |

No se encontró ninguna opción sin efecto. **Con un matiz que hay que saber**: en un modelo elástico,
que hoy son todos, ningún ajuste del cálculo mueve el número. Están expuestos porque la 008 los
necesita (D9), y el diálogo lo dice.

### Cada requisito con su test

| RF | Test |
|---|---|
| RF-1, los valores por defecto y su estudio | `test_solver_settings_v0016`; `docs/motor/convergencia.md` |
| RF-2, por encima del colapso no converge | `test_case008_prandtl_v0016` (la variante de carga, a 1.05 (2 + π) c) |
| RF-3, la fase no convergida dice hasta dónde llegó | `test_stage_loop_v0016`; `test_results_increments_v0017` |
| RF-4, el suelo de redondeo se dice | `test_stage_loop_v0016`; `test_results_increments_v0017` |
| RF-5 y RF-6, los escalones | `test_steps_v0016`; `test_solver_model_v0017` |
| RF-7, la estrategia de robustez y lo que dice | `test_stage_loop_v0016`; `test_line_search_v0016` |
| RF-8, los dos casos de robustez | No convergen: hallazgo aceptado, con su causa. `test_nonassociated_v0016` |
| RF-9, los incrementos y la historia por fase | `test_results_increments_v0017` |
| RF-10, el progreso por iteración y cancelar | `test_stage_loop_v0016`; `test_results_increments_v0017`; `test_gui_solver_v0017` |
| RF-11, cada ajuste mueve el número | `test_solver_settings_v0016`; `test_solver_model_v0017` |
| RF-12, Tresca en un punto de Gauss | `test_tresca_point_v0016` |
| RF-13, la referencia primero y la identidad con Rust | `test_case008_prandtl_v0016`; `test_tresca_point_v0016` |

### Los casos

Los casos 001 a 008 pasan dentro de su tolerancia con la suite entera: 967 de 967 tests. Ningún caso de
validación se ha tocado en la parte B: ni sus `esperado.json`, ni sus modelos (los `modelo.ogrfem2d`
de los casos 005 a 007 siguen siendo archivos de la versión 1 y se leen así; abajo, la decisión 5).

### Lo que queda a la propietaria

**Decisiones tomadas al programar, por confirmar:**

1. **Un modelo elástico se resuelve con un escalón diga lo que diga el modelo** (T11). Es la
   decisión del 2026-11-29 llevada a los ajustes nuevos. La alternativa, respetar siempre lo que
   diga el modelo, cuesta 20 actualizaciones por punto y fase sin mover el número.
2. **`SolverSettings` lleva siete ajustes**, no los cuatro que nombraba D9: entran el tamaño
   automático y la búsqueda lineal, que el motor ya tenía.
3. **El `.h5` no cambia de versión de formato** (T13): los incrementos y `/failed` son opcionales.
   Y `/failed` va más allá de la letra de D11, que pedía los incrementos por fase: guarda también
   hasta dónde llegó la fase que no se escribe. Para eso el error del motor lleva dos datos más.
4. **La operación se llama `analysis_configure`**, como la de OGR Slip2D que configura su análisis.
5. **Los `modelo.ogrfem2d` de los casos 005 a 007 siguen en la versión 1**, y el test que pedía
   «leído y escrito, los mismos bytes» pide ahora «los mismos salvo lo que añade la versión 2»
   (T11). La alternativa es reescribir esos tres archivos en la versión 2: es tocar los casos de
   validación, aunque no cambie ningún número, y por eso no lo he hecho sin preguntar.

**Hallazgo sin corregir** (T13): una fase que no cambia nada, después de una fase plástica, se
resuelve sobre el desequilibrio que dejó la anterior. Es para la spec 008.

**Sin hacer:**

- **Nada se ha subido.** La CI (Linux, Windows y macOS) no ha corrido estos cambios; la suite local
  es de Windows.
- **Los resultados de versiones anteriores quedan obsoletos** con esta (la huella incluye los
  ajustes). No hay nada que migrar: se vuelve a calcular.
- `stash@{0}` («T11 en curso») es el trabajo de la T11 de antes de las decisiones de la T7. Ya está
  dentro de la T11, rehecho; no lo he borrado.

## La CI de `cb0424b`: un rojo del test, no de la ventana (2026-11-29)

Subidos los doce commits pendientes, la CI (run 46279989410) salió con 13 trabajos en verde de 15.
Los dos rojos, el mismo test en los dos, y un solo fallo de 967 en cada uno:
`test_it_does_not_stand_still_with_thousands_of_iterations` (T14), que mide que ninguna de 300
lecturas de la ventana de cálculo pase de 0.25 s. Una lectura dio 0.257 s en Windows con Python
3.12 y 0.258 s en macOS con Python 3.13.

**Lo que mide en local**: 1.7 ms de media por lectura y 9 ms la peor (la primera). Una lectura de
0.257 s es 150 veces la media: no es trabajo de la ventana.

**La causa más probable, y lo que está comprobado de ella.** Una recolección completa de basura
recorre todos los objetos vivos del proceso, y el proceso de la suite, con 215 tests ya corridos,
tiene muchos. Medido aquí: con 6 millones de objetos vivos, una recolección completa tarda 0.3 s;
con esos objetos apartados (`gc.freeze`), 1 ms. El test crea 60 000 listas, lo justo para
provocar una. **No está comprobado que la lectura lenta de la CI fuera una recolección**: no lo
puedo reproducir con el Python de aquí (3.14, que no llegó a hacer ninguna completa en la prueba),
y los dos rojos fueron con 3.12 y 3.13.

**Lo que se cambió**: solo el test. Aparta los objetos que dejaron vivos los tests anteriores
mientras mide, y los devuelve al terminar. El umbral (0.25 s), las 300 lecturas y las 60 000
iteraciones son los mismos; la basura que hace la propia ventana se sigue recogiendo. Si vuelve a
fallar, el mensaje dice qué lectura fue, cuántas recolecciones hubo y cuánto duró la más larga, y
con eso se sabrá si era esto.

El test sigue teniendo dientes, comprobado con dos mutaciones: una lectura que se para 0.3 s falla
(y el mensaje dice cuál: la 149), y el cuadro del registro reescrito entero en cada lectura, también.

El programa no cambia: su proceso tiene los objetos de una ventana, no los de una suite.

## La CI de `5786d4d`: la hipótesis de arriba era falsa (2026-11-29)

La segunda corrida (run 46287684879) salió igual: 13 trabajos en verde de 15, y el mismo test en
rojo en dos, esta vez los dos de Windows (Python 3.11 y 3.12). Pero ahora el test decía qué había
medido, y **no era la basura**:

| Trabajo | Lectura más lenta | Cuál | Recolecciones mientras medía | La más larga |
|---|---|---|---|---|
| Windows, Python 3.12 | 0.267 s | la primera (0) | 4 | 0.1 ms |
| Windows, Python 3.11 | 0.277 s | la primera (0) | 4 | 0.1 ms |

**La causa: la primera lectura llevaba dentro el primer pintado de la ventana.** El test mostraba
la ventana y empezaba a medir sin dejarla pintarse; el primer `processEvents`, que está dentro de la
primera lectura, pagaba ese pintado. Medido aquí, por partes:

| | Primera lectura | De ella, pintar | Media de las 300 |
|---|---|---|---|
| Como estaba el test | 7 a 10 ms | 6 a 9 ms | 1.7 ms |
| Con la ventana ya pintada antes, con texto | 3 a 4 ms | 2 a 3 ms | 1.6 ms |

Ya era la lectura más lenta en mis medidas locales, y no lo relacioné. En las máquinas de la CI, sin
pantalla ni tarjeta gráfica, ese primer pintado es un cuarto de segundo. **Que con el cambio baje
allí en la misma proporción no lo sé**: lo dirá la CI.

**Lo que se cambió**: otra vez solo el test.

- Antes de medir, la ventana muestra otro cálculo y se pinta, con texto. Después se miden las 300
  lecturas del cálculo de la prueba, la primera incluida.
- Se quita lo de apartar los objetos (`gc.freeze`), que respondía a una causa que no era.
- El mensaje de un fallo dice además cuánto de la lectura fue oír, mostrar y pintar.

**Lo que esto no es**: una ventana de cálculo que se pare mientras calcula. Pintarse por primera
vez es una vez, y el test de la spec 006 que mide que la ventana no se para durante un cálculo de
verdad (`test_gui_compute_v0015`) pasó las dos veces en los nueve trabajos de tests.

**Lo que hice mal**: subí un arreglo sobre una causa «probable, sin comprobar» en lugar de añadir
primero el diagnóstico y subir solo eso. Costó una corrida de la CI.

## La CI de `bbd37de`: en verde en las tres plataformas (2026-11-29)

Run 46295194415: los 15 trabajos en verde. Compilación y congelado en Linux, Windows y macOS, y la
suite entera (967 tests, casos de validación incluidos) en las tres con Python 3.11, 3.12 y 3.13.
El test de la ventana de cálculo pasó en los nueve: con la ventana ya pintada antes de medir, la
primera lectura queda por debajo de 0.25 s también en las máquinas de la CI.

Fueron tres corridas para una spec: dos en rojo por el mismo test nuevo (13 de 15 las dos veces) y
esta. El programa no cambió entre ellas.

## El cierre: la spec 007, cerrada (2026-11-29)

La CI de `e8b410e` (run 46313769583, solo documentación), en verde en los 15 trabajos.

La propietaria da la spec por cerrada y **confirma las dos decisiones principales** de «Lo que queda
a la propietaria» (T15):

- la 1: un modelo con todos los materiales elásticos se resuelve con un escalón diga lo que diga el
  modelo;
- la 5: los `modelo.ogrfem2d` de los casos 005 a 007 siguen en la versión 1 del formato, y el test
  que los lee y los vuelve a escribir pide los mismos bytes salvo lo que añade la versión 2. Los
  casos no se tocan.

Las otras tres (los siete ajustes de `SolverSettings`, el `.h5` sin cambio de versión con
`/failed`, y el nombre `analysis_configure`) se cierran con la spec, tal como están programadas.

**El hallazgo de la T13** (una fase que no cambia nada, después de una fase plástica, se resuelve
sobre el desequilibrio que dejó la anterior) va al borrador de la spec 008, en la lista de lo que hay
que reevaluar antes de abrirla.

`stash@{0}` («T11 en curso») sigue sin borrar: su trabajo está ya dentro de la T11, y no se borra
sin el OK de la propietaria.
