# OGR FEM2D v0.0.152

**Spec 037, parte C (T9 a T11): seleccionar, arrastrar y editar contornos.** Sin cambios en el
cálculo. Adaptado de OGR Slip2D (sus diálogos de contornos y su modo de selección, leídos sin
tocarlos), como pidió la propietaria («lo que puedas reaprovechar de Slip2D, genial»).

## Lo hecho

- **Seleccionar (D9)**, sin ninguna herramienta activa: un clic sobre un contorno lo selecciona,
  Mayús+clic lo añade o lo quita, arrastrar una ventana selecciona lo que queda dentro entero, un clic
  en el vacío o Esc la vacía; lo seleccionado se dibuja en naranja encima del modelo. **Edición >
  Seleccionar todo (Ctrl+A)**, **Filtro de selección… (Ctrl+F**, el de Slip2D**)** y **Borrar lo
  seleccionado** (también Supr en el lienzo).
- **Editar lo seleccionado (D10)**, en Contornos, por valores en las unidades mostradas: **Mover**,
  **Copiar** (las copias quedan seleccionadas), **Girar** (ángulo y pivote; por defecto el centro de
  lo seleccionado), **Escalar** (uniforme o por ejes), **Convertir** a otra clase y **Editar
  coordenadas** (una tabla con filas nuevas, borrar y Pegar desde una hoja de cálculo). Cada una, un
  paso de deshacer por contorno; lo que hay en los vértices (condiciones, cargas puntuales, extremos
  de tramos) se mueve con ellos. Deshabilitadas sin selección, diciendo qué hacer.
- **Arrastrar un vértice (D11)**: pulsar sobre él y soltar en otro sitio lo mueve, con el enganche y
  una línea discontinua de vista previa; un paso de deshacer.
- **El modelo y las operaciones**: `edit.rotate_boundary`, `scale_boundary`, `copy_boundary` y
  `set_vertices`, y `boundary_edit` con `rotate`, `scale`, `copy` y `set_vertices` (también para el
  servidor MCP y la línea de órdenes). Un giro de un múltiplo de 90° es exacto (sin el 6·10⁻¹⁶ del
  coseno); un contorno con arcos solo se escala con el mismo factor en x y en y (un arco sigue siendo
  arco solo así), y si no, se dice.

## Lo encontrado

- **Un contorno exterior no se puede copiar encima de sí mismo**: la copia desplazada solapa un
  tramo con el original y el modelo la rechaza («run along each other»), con razón. El primer test
  lo intentaba; ahora copia una excavación dentro del exterior.
- **El test intermitente del SSR** (`test_gui_ssr_progress_v0028::test_during_the_ssr`) volvió a
  fallar en la suite de la parte B. Aislado pasa en 2,5 s (el primer tanteo llega a los 2,5 s). En
  las suites A y B se corrieron a la vez otros tests (`--jobs 4`), lo que la memoria del proyecto
  ya advierte que no se haga: la suite de B+C se corrió sin ninguna otra carga (abajo).
- La suite de la parte B no se hizo commit sola: B y C van juntas tras una suite limpia.

## Los tests

En `tests/test_interface_v0150.py`: girar un ángulo recto exacto y otro conservando las distancias al
pivote; escalar por ejes, el arco que no se deja escalar de forma no uniforme y sí uniforme;
copiar y reescribir vértices (con el mismo número y con otro); un clic, Mayús, el vacío, una ventana
y el filtro; un vértice arrastrado es un paso; las acciones sobre la selección (copiar, girar,
borrar); los diálogos (escalar uniforme, la coma rechazada, pegar una tabla, el filtro). Los censos:
cada edición del modelo con su operación y cada diálogo nuevo con su página de ayuda.

## La suite

La primera suite de B y C (2759 tests, `--jobs 8`, sin ninguna otra carga en el equipo) dio
2758: **la página del catálogo de operaciones** (`docs/operaciones/catalogo.md`) no tenía los
argumentos nuevos de `boundary_edit` (`angle`, `sx`, `sy`, `vertices_xy`); se regeneró desde el
código, como dice el test. El test intermitente del SSR pasó. La suite se repitió con la página
regenerada antes del commit: 2758 de 2759, sin otra carga en el equipo. El que falló fue
otra vez `test_gui_ssr_progress_v0028::TestTheStop::test_during_the_ssr` (`KeyError` del
identificador del trabajo), que solo pasa en paralelo (tres de cuatro suites con `--jobs 8`) y
aislado pasa.

**La causa probable, sin corregir (regla 6)**: el bucle del test espera al primer tanteo
mientras el estado del trabajo es `running` y sale en cuanto es otro; pero el núcleo tiene
también el estado `queued` (`ogr_core.api.jobs`), y con el equipo cargado el grupo de procesos
deja el trabajo en cola al principio: el bucle sale al instante, sin progreso, y
`win._progress[win.followed]` no existe. Es un fallo del test, no del programa. La corrección
propuesta, esperar mientras el estado sea `queued` o `running`, queda para el OK de la
propietaria.
