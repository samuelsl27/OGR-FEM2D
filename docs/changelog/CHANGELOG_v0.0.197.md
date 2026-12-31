# v0.0.197 — Los tests que miden con el reloj, el banco de tiempos y el congelado de los casos

Fecha: 2026-12-31. Spec 039, partes A y B. No cambia el programa ni ningún resultado.

## Qué hay

- **`test_gui_ssr_progress_v0028.py`, al tramo en serie** (037-09): es el que fallaba de vez en cuando en la suite en
  paralelo. `test_api_analysis_v0013.py` (033-01) ya iba desde el 2026-12-30.
- **`test_an_edit_while_calculating` no depende del reloj** (008-09): la edición se pide durante una reducción de
  resistencia de unos 18 s, que el test espera a ver en marcha y cancela al final. Antes era un túnel de tres fases, que
  podía acabar antes de que llegara la edición.
- **El banco de tiempos dice con cuántos hilos cargó NumPy** (INF-01; `poc/benchmark.py`). Lo apunta justo antes de
  importarlo, con si ya estaba cargado, y va en el `.json`, en el `.txt` y en el veredicto: sin un solo hilo, la medida no
  es válida (regla 12).
- **El congelado de los casos deja fuera lo que no usa** (006-09; `poc/freeze/build.py`), y cada comprobación dice las
  carpetas más grandes de lo congelado.

## Qué se encontró

- **Por qué pesaba el congelado en la CI** (527 MB en Linux, 257 en Windows, 120 en local): allí están instaladas todas
  las dependencias del programa. PyInstaller ve Matplotlib, su *hook* trae PIL, y su compatibilidad con Qt elige PySide6.
  Los casos solo necesitan NumPy, SciPy y el motor. En local da 127 MB, casi todo SciPy y NumPy, y su autoprueba pasa. La
  cifra de Linux llegará con el próximo push (039-01).
- **La CI está en verde en los tres sistemas**, con los tutoriales (032-05): corrida `wheels` 52934388739, de la v0.0.195.
- **INF-02 estaba hecho** desde el 2026-12-14: `wheels.yml` prueba cada sistema por separado.
- **160 archivos con CRLF en la copia de trabajo de este equipo** (INF-04), 14 de ellos con los dos finales mezclados.
  Reescritos en LF, con el mismo contenido que tenía git: no hay nada que confirmar por ellos. El resto de carpeta de OGR
  Slip2D que decía la entrada era del equipo anterior.

## Tests

- `test_freeze_v0197.py`, nuevo: lo que carga `casos.py` no toca ninguna exclusión, el comando las lleva todas y la
  lista de carpetas suma bien.
- `test_benchmark_v001.py::TestWhatNumpyLoadedWith`: como guion, con un valor del usuario, con NumPy ya cargado,
  importado, y el registro entero.

## Suite

La suite entera con `--jobs 8`: **3108 de 3108**, sin fugas ni tramos muertos. Los nueve archivos que comparan con el
reloj corren solos al final. La segunda pasada seguida es la de la v0.0.198, que lleva los mismos tests y los nuevos.
`TestBusy`, además, 20 de 20 con la suite corriendo a la vez.
