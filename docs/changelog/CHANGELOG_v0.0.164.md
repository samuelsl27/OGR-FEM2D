# OGR FEM2D v0.0.164

**Spec 034, parte C (T10 y T11): la advección en la ventana.**

## Lo nuevo

- **Térmico > Ajustes térmicos** (D13): el bloque «El agua que se mueve», con la casilla «Advección: el
  flujo del agua lleva calor (convección forzada)» y su nota (la velocidad de Darcy del flujo de cada
  fase, ρ_w c_w de las constantes de arriba, que cada fase del calor necesita su flujo y que el Péclet
  de celda por encima de 1 se dice). Se da en **un solo paso** de `thermal_settings`, con el resto de
  los ajustes; el valor sale del modelo. Con `tr()` y su español.
- Sin flujo en el modelo, la casilla se guarda igual (el modelo puede recibir el flujo después) y el
  cálculo la niega diciendo la fase (D7).

## Comprobado

- La lista de la guía de interfaz para un diálogo: bloque con título, el valor por defecto del modelo,
  la nota de que va con el resultado, su test de la regla 7, probado sin pantalla.
- `tests/test_gui_advection_v0164.py` (3): la casilla en un paso y leída de nuevo; sin flujo, guardada y
  negada al calcular con la fase; el español. **Dos mutaciones** (la casilla no leída del diálogo, ni
  puesta desde el modelo), cada una hace fallar alguno.
