# v0.0.201 — El test que cancela un mallado ya no depende del reloj

Fecha: 2027-01-01. Solo cambia un test. No cambia el programa ni ningún resultado.

## Qué hay

- **`test_api_mesh_job_v0014.py` pregunta a un mallado largo lo que solo vale mientras no ha acabado**: 3000 nudos en el
  contorno, unos 32 s en este equipo, que el test cancela siempre. Antes lo preguntaba a uno de 60 nudos, que a veces
  acababa antes. Corregido con el OK de la propietaria («Sí, arréglalo», 2027-01-01).
- Son tres sitios: recoger un mallado recién lanzado, que se rechaza porque no ha acabado; cancelarlo por la API, y
  cancelarlo desde el diálogo de la ventana.
- El modelo que cambia mientras se malla sigue con el mallado corto. Ahí el orden no importa: se rechaza igual si el
  mallado ya había acabado.

## Qué se encontró

- **El fallo era del test.** El 2026-12-31, en la CI de Windows con Python 3.13 (corrida 52857337560, v0.0.190), el
  mallado acabó en 0.91 s, antes de la cancelación, y el programa respondió `done`, que es lo correcto.
- **Se conocía desde la v0.0.187**, donde se atribuyó a lo que tardaba `taskkill`. El núcleo dejó de usarlo en la
  v0.2.40, y el fallo se volvió raro sin desaparecer. No se sabe por qué la cancelación llegó tarde en esa máquina.

## Tests

- **Con un retraso puesto a propósito** de 9 s antes de cancelar o de recoger, solo para comprobarlo: el test anterior
  falla en los tres sitios y el nuevo pasa.
- Con una cancelación que no cancela, el test nuevo falla.
- Repetido 20 veces, de cuatro en cuatro y con otros cálculos en el equipo: 20 de 20.

## Suite

La suite entera, con `ogr_core 0.2.42`, Python 3.14 en Windows y `--jobs 6`: **3122 de 3122**, sin fugas ni tramos
muertos. La primera pasada dio 3120, porque coincidió con la suite de otro programa: a dos tests ajenos a este cambio
(`test_the_collapse` y `test_005_the_identity_is_made_by_its_boundary`) les faltó memoria. En la repetición pasan.
