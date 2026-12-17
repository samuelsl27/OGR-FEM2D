# OGR FEM2D v0.0.155

**Spec 037, parte F (T18 y T19): la tabla de fases, las unidades de tiempo y permeabilidad,
Duplicar material, y el cierre.** Sin cambios en el cálculo. **El archivo pasa a la versión 30.**

## Lo hecho

- **La tabla de fases (D19)**, en Análisis > Fases…: cada fase en una fila con su nombre, su tiempo
  en la unidad del proyecto, consolidación y dinámica. Insertar antes, insertar después y borrar se
  hacen al momento (un paso de deshacer cada uno); Aceptar aplica lo que cambió por sus operaciones
  (`stage_rename`, `stage_time`, `stage_consolidation`, `stage_dynamic`) y se para en la primera
  negativa, diciéndola.
- **Las unidades de tiempo y de permeabilidad mostradas (D19)**, en Análisis > Ajustes del
  proyecto: tiempo en s, min, h o días; permeabilidad en m/s, cm/s o m/día. Como el sistema de
  unidades, cambian lo que se muestra y cómo se lee lo escrito, **nunca lo guardado** (en s y m/s),
  y quedan fuera de la huella del modelo. Van en el modelo (`time_unit`, `permeability_unit`,
  **versión 30 del archivo**; uno anterior se lee con s y m/s). El tiempo vale para el reloj del
  flujo transitorio y de la consolidación (Tiempos de las fases y la tabla de fases); **lo dinámico
  sigue en segundos** (sus funciones de tiempo, historias y duraciones lo son). La permeabilidad,
  para Ks, la tabla k(ψ) y los contornos de permeabilidad; **la descarga, que es una velocidad del
  agua, sigue en m/s**. `project_settings` con `time_unit` y `permeability_unit`.
- **Duplicar material (D19)**: el botón Duplicar de Definir materiales; la copia lleva todas las
  propiedades, un id nuevo y el nombre con « (copy)», y ninguna región la toma. Operación nueva
  `material_duplicate`.
- **La propuesta a OGR-GUI (D18)**, en `spec/completed/037-interfaz-al-nivel-de-slip2d/propuesta-ogr-gui.md`:
  la ventana de gráficos (con la misma firma que `show_xy_chart`), exportar y copiar la imagen, la
  regla, los diálogos de editar contornos y el filtro, las opciones de visualización, la navegación
  y la medida, y las anotaciones dibujadas, cada una con su evidencia. Está escrita; **no se ha
  llevado aún a la sesión de OGR-GUI**.
- **El cierre**: los criterios de la spec, la fila del plan de desarrollo y las tareas. La spec queda
  hecha y **sin cerrar**: falta el OK de la propietaria a D1–D20 (D6 y D12 los decidió ella) y el
  repaso de la guía de interfaz componente a componente.

## Lo encontrado

- **Un valor convertido no se escribe igual**: 1e-6 m/s por 100 es 9.999999999999999e-05, no
  0.0001; y un tiempo leído de vuelta por la unidad puede no ser el mismo número. Los valores
  convertidos se muestran con 12 cifras significativas, y **una celda que no se toca no se vuelve a
  escribir**: se compara su texto con el mostrado, no su número con el guardado.
- La versión 29 ya estaba en un commit (v0.0.153), así que las unidades no cabían en ella sin
  romper los archivos que esa versión hubiera escrito: son la 30. Como con la 29: `without_30` en
  `tests/_format.py`, las aserciones de la versión y los modelos de los tutoriales, reconstruidos.

## Los tests

`tests/test_settings_v0155.py`: las unidades mostradas y leídas sin cambiar lo guardado ni la
huella (2 h son 7200 s; 1e-4 cm/s son 1e-6 m/s; un día, 86 400 s), la unidad desconocida rechazada
por la regla `units`; el archivo 30 y el 29 leído con s y m/s; por `project_settings`; los diálogos,
que muestran 1 h y 0.0001 cm/s, no reescriben lo que no se toca y leen lo escrito en la unidad; la
permeabilidad de los resultados en cm/s y la descarga en m/s; duplicar con todas las propiedades
menos el id y el nombre, por la operación y desde el diálogo; y la tabla de fases: insertar antes y
después, renombrar, tiempos en minutos, consolidación y borrar.

## La suite

La primera suite entera dio 2795 de 2796: `test_gui_transient_v0071::test_stage_times` esperaba los
tiempos escritos como `100.0` y ahora se muestran con 12 cifras, `100`; es el cambio de arriba, y se
le cambió lo que espera. La repetición: **2796 de 2796, en verde**, el test intermitente del SSR
incluido.
