# OGR FEM2D v0.0.27

**Spec 009, parte B: el modelo, los resultados y las operaciones.** En `main`, con la spec, el plan y
las tareas aprobados por la propietaria el 2026-12-05 (D1–D18), y su «continúa con el resto de
tareas hasta completar la spec».

## T7: el SSR en el modelo y en el archivo

- **El modelo** (D15):
  - `SsrSettings`: si se hace, en qué fase (por defecto, la última) y cómo se busca el factor, con
    los valores por defecto del motor;
  - `Material.ssr`, marcado por defecto (D11);
  - `SsrArea`, un polígono de búsqueda o de exclusión (D12);
  - `SolverSettings.cpu_percent`, por defecto 50 (D18).
- **El archivo, versión 4**: `ssr`, `ssr_areas`, `ssr` en cada material y `cpu_percent` en
  `solver`. Una versión anterior se lee con el SSR inactivo, todo marcado y el 50 %, y se guarda
  como 4.
- **La huella** cambia con cada campo del SSR, con la marca de un material y con cada área. **No
  cambia con los procesadores** (D18), ni con el id de un área o un área escrita desde otra esquina.
  La fase del SSR cuenta por su lugar.
- `docs/modelo/formato.md`, al día.

### Lo que se encontró

**Con la versión 4, los resultados de antes quedan obsoletos.** La huella del modelo incluye ahora el
SSR, también cuando está inactivo, así que un `.h5` calculado con la v0.0.26 o antes dice que su
modelo cambió. Es lo mismo que pasó con la versión 2 (spec 007, D9), y T7 lo pide así: «la huella
cambia con cada campo».

### Tests

- `tests/test_ssr_model_v0027.py`, 10 tests. Las 4 mutaciones se detectan:
  - `cpu_percent` dentro de la huella;
  - la marca sin escribir;
  - la clase de un área sin leer;
  - una versión 3 leída con los materiales sin marcar.
- **Los modelos de los casos 005 a 015** se leen y se reescriben iguales salvo lo que añade la versión
  4. `tests/_format.py` quita eso, y los censos de `test_validation_cases_v009` y
  `test_cases_013_015_v0025` lo usan. Los tests que construían una versión anterior desde un archivo
  de ahora (`test_model_laws_v0020`, `test_solver_model_v0017`) también lo quitan.

## T8: la validación

Las reglas `ssr` y `ssr_area` están en `model.RULES`, con su frase en `gui/problems.py` y su
traducción:
- **`ssr`**: los ajustes que el motor no admite (`strength_reduction.Settings.problems`), y una fase
  que no existe. Borrar la fase del SSR se rechaza por eso.
- **`ssr_area`**: un área que no es un polígono simple con área, sin un id propio o de una clase que
  no existe, y áreas de las dos clases a la vez (D12). El polígono se comprueba como el de una
  ventana de refinado (`geometry.polygon_problem`, la misma comprobación, ahora compartida).
- **`solver, cpu_percent`**: un entero de 1 a 100 (D18).

### Lo que se encontró

**Lo que el SSR no puede reducir no es un problema del documento.** Al principio, Hoek-Brown marcado
y «ningún material que reducir» (RF-7, D9) eran una regla del modelo, aunque fuera de dibujo. Una
mutación enseñó que así bloqueaban el mallado: `regions.build` valida el modelo entero, y un modelo
con el SSR activo y solo materiales elásticos no se podía mallar.

Se dejó como un material sin E: la regla `ssr_material`, en `model.ssr_material_problems`, que solo
cuenta con el SSR activo. El modelo se dibuja, se malla y se guarda con ella. `project_validate` la
lista y dice que no está listo, y el cálculo la rechazará (T9). La tarea decía «reglas `ssr` y
`ssr_area`»; la tercera tiene este porqué.

### Tests

`tests/test_ssr_validation_v0027.py`, 10 tests. Las 4 mutaciones se detectan:
- Hoek-Brown sin mirar la marca;
- lo que se reduce, comprobado sin el SSR activo;
- las dos clases sin comparar;
- la fase sin comprobar.

El censo de reglas (`test_gui_files_v0014`) pasa.

## T9: la traducción

`model/translate.py`:
- **`area_mask(malla, áreas)`** (D12) da qué elementos quedan elásticos en las pruebas:
  - con áreas de búsqueda, los enteros fuera de todas: no tocan el interior de ninguna;
  - con áreas de exclusión, los enteros dentro de alguna: la cubre.

  Un elemento es el polígono que pasa por sus esquinas y sus nudos intermedios, así que en T6 **el
  lado curvo cuenta**. Uno que el área corta sigue plástico en los dos casos.
- **`ssr_input(modelo)`** da lo que recibe `strength_reduction.run`:
  - la fase (su id, o la última);
  - los ajustes de la búsqueda;
  - una marca por material (D11);
  - la máscara de las áreas sobre la malla del modelo;
  - los procesos, por la regla del núcleo (`workers_for_share`, D18).

  Rechaza un modelo sin SSR y lo que el SSR no puede reducir (`ssr_material`, T8).
- **`ssr_values`**, dentro de `deciding_values` (regla 12). Con el SSR activo da:
  - la fase;
  - cada ajuste de la búsqueda (los del modo que se usa), con si es el valor por defecto o el del
    usuario;
  - el criterio de rotura y las reglas de reducción, con su fuente;
  - si se reduce cada material;
  - los avisos de ψ < φ (D7) y de los residuales (D10) en los reducidos;
  - cuántos elementos dejan elásticos las áreas.

  Sin el SSR, nada. Sus textos están en `report_messages`, con su español.

### Tests

`tests/test_ssr_translate_v0027.py`, 10 tests. Las áreas se prueban en una malla escrita a mano:
dos T6, uno con un lado curvo; un área entre la cuerda y el nudo intermedio corta el elemento.

Las 4 mutaciones se detectan:
- el elemento solo por sus esquinas;
- la exclusión como búsqueda;
- las marcas sin leer;
- los avisos sin mirar la marca.

## T10: las operaciones

- **`ssr_configure`**: `active`, `stage` (o `last_stage` para volver a la última), `mode`,
  `initial`, `step`, `tolerance`, `final`, `f_min`, `f_max` y `max_trials`. Devuelve los ajustes y lo
  que decide el resultado.
- **`ssr_area_set`**: un área nueva (de búsqueda por defecto, con id propio: `a1`, `a2`…) o una
  cambiada, su clase o sus vértices.
- **`ssr_area_delete`**: borra un área.
- **`material_set`**, con `ssr`.
- **`analysis_configure`**, con `cpu_percent`.

Las ediciones están en `model/edit.py` (`set_ssr`, `set_ssr_area`, `delete_ssr_area`). Cada una es
un paso de deshacer, con su nombre en español. Por la línea de órdenes y por el servidor MCP
responden lo mismo, porque las dos salen del registro. El catálogo
(`docs/operaciones/catalogo.md`) se regeneró desde el código.

### Tests

`tests/test_ssr_ops_v0027.py`, 10 tests:
- cada argumento llega al modelo como un paso;
- sin argumentos, nada;
- `last_stage`;
- los rechazos, por su nombre y con la regla del modelo;
- las áreas y sus ids;
- la marca y los procesadores;
- la línea de órdenes.

El censo de operaciones (`test_api_model_v0013`) lleva las ediciones nuevas.

Las 3 mutaciones se detectan:
- el modo sin comprobar;
- `last_stage` ignorado;
- el id del área sin devolver.

## T11: el `.h5` con `/ssr`

`results/store.py`, y el formato en `docs/resultados/formato.md`. `/ssr` es opcional y no cambia
`format_version`:
- sus atributos: la fase, los ajustes, el factor, el intervalo, la razón, las cuentas y los
  procesos;
- `/ssr/trials/NNNN`: la fila de cada prueba y, si convergió, sus campos como los de una fase.
  **Su desplazamiento es el de la fase desde su principio**: lo resta el escritor. Lleva también
  la tabla de leyes de la prueba y el material de cada elemento.

`Results.ssr()` da la tabla. `Results.trial(j)` da los campos de una prueba como la única fase de un
archivo: la recuperación, las consultas y el dibujo de una fase sirven para una prueba sin cambiar
nada. El factor de resistencia de una prueba usa sus leyes reducidas (`Results.law_index`).

### Tests

`tests/test_ssr_results_v0027.py`, 5 tests. Las 3 mutaciones se detectan:
- el desplazamiento sin restar el de partida;
- la recuperación de una prueba escrita en la última fase;
- las pruebas sin comprobar al abrir.

La primera no se veía con una prueba que partía de desplazamiento nulo: el túnel sin excavar no se
mueve. El test se pasó a una tercera fase, que parte del túnel ya excavado.

## T12: el SSR en `calculate`

`results/calculate.py`. Con el SSR activo, después de las fases:
- el SSR parte del estado del final de la anterior a la suya, guardado al pasar;
- se hace también si la fase del SSR no converge sin reducir (F < 1, caso 016 b), y no si no
  convergió una anterior, lo que se dice;
- el progreso es por prueba, con el intervalo que acotan;
- la parada deja las fases válidas y `/ssr` cancelado;
- las pruebas corren en los procesos del porcentaje del modelo (D18).

`Calculated` lleva `ssr_status`, `ssr_factor` y `ssr_reason`. El trabajo del cálculo
(`api/worker.py`) pasa el progreso del SSR y su resumen, y acaba cancelado si se paró el SSR.
`analysis_run` rechaza antes de empezar lo que el SSR no puede reducir.

**Las preguntas de una prueba son las de una fase.** `results_query`, `results_summary`,
`results_table`, `results_field` y `results_yielded` aceptan `trial`: el índice de la prueba en la
tabla, que da `results_open` en `ssr`. Una prueba que no convergió, una prueba y una fase a la vez o
una prueba de unos resultados sin SSR se rechazan por su nombre, con su español.

**La deformación de una prueba** sale de su desplazamiento desde el principio de la fase (D14), y no
del total: los dos campos de una prueba son del mismo trozo de camino.

### Tests

`tests/test_ssr_calculate_v0027.py`, 10 tests:
- la tabla del archivo es la de `strength_reduction.run`, bit a bit;
- lo mismo con el progreso, y el progreso que se oye;
- F < 1;
- una fase anterior que no converge;
- desde la fase anterior, con el desplazamiento de partida restado;
- la parada;
- dos procesos;
- las preguntas de una prueba: el resumen de una prueba da el desplazamiento máximo de su fila;
- lo que no se puede reducir, rechazado antes de escribir.

Las 3 mutaciones se detectan:
- el SSR desde el final de su propia fase;
- el SSR sin hacer cuando su fase falla;
- las pruebas escritas sin restar su desplazamiento de partida.

## T13: el informe

`report/info.py`: una sección **«Reducción de resistencia (SSR)»** con:
- la fase;
- el factor crítico y su intervalo;
- por qué paró la búsqueda, dicho en palabras;
- las pruebas: las de la tabla y las calculadas, en cuántas tandas y procesos;
- los elementos reducidos y los que dejaron elásticos las áreas;
- una fila por prueba: si convergió, con su mayor desplazamiento y sus iteraciones, o hasta dónde
  llegó.

Lo que decide el factor va en la sección de siempre (T9). Un modelo con SSR sin calcular lo dice, y
un SSR parado dice que no hay factor. **El informe de un modelo sin SSR no cambia.** Todo, en
español.

### Lo que se encontró

**Dos valores del informe eran un dato anidado y no una línea.** El test del informe los vio, y el
informe se rompía:
- el «sí/no» de cada material en lo que decide el resultado (T9), escrito con `word()`;
- la fase del SSR, escrita con `part()`.

`word()` y `part()` son para un campo dentro de otra línea; como valor de una fila hace falta
`say()`. Corregidos los dos.

### Tests

`tests/test_ssr_report_v0027.py`, 4 tests. Las 2 mutaciones se detectan: la sección sin las
pruebas, y la sección en un modelo sin SSR.

## T14: los modelos de los casos (cierra la parte B)

`tests/_cases_model.py`. Los constructores leen su `esperado.json` y no miden nada:
- **`model_ssr_footing(caso, variante, h, familia)`**, para 016 y 017: la geometría, el material y
  los ajustes del caso hermano (013 y 014), con una presión normal hacia el terreno en el tramo de
  la carga, en una fase, y el SSR de esa fase. Las familias de malla son A (crecimiento 2, la del
  hermano) y B (1.5).
- **`model_slope(caso, h)`**, para 018 a 021: su contorno; su material con el peso cargado desde cero
  (`body_force`, sin tensión inicial, D13); los lados verticales sujetos en x, la base fija y el resto
  libre; malla uniforme.

Un caso sin su malla fijada no se construye con ella.

**Las presiones y los F de las variantes se comprobaron otra vez contra sus fórmulas**, escritas en
el test: (2 + π) c, y c N_c(φ) con la N_c de Davis y Selvadurai. El F de cada variante es la raíz de
(c/F) N_c(φ_F) = q por bisección, y en 016 es q_c/q exacto. Coinciden con los `esperado.json` del
T0b a 1e-9.

### Tests

`tests/test_ssr_cases_model_v0027.py`, 8 tests:
- lo que dice cada `esperado.json` frente al de su hermano y a la fórmula;
- el modelo de cada caso;
- las dos familias de malla;
- en el motor: las fuerzas de la presión suman q b, y las del peso, γ por el área; las restricciones
  nudo a nudo;
- la negativa sin malla.

Las 6 mutaciones de los constructores se detectan:
- la presión en MPa;
- la presión con el otro signo;
- los lados del talud libres;
- el peso sin cargar;
- la tolerancia de la búsqueda, la del programa;
- la familia B con el crecimiento de la A.
