# OGR FEM2D v0.0.132

**Spec 029, parte C (T8 y T9): el térmico en la ventana.**

## Lo nuevo

- **El menú Térmico**, entre Dinámico y Estadística (D22): ajustes térmicos, propiedades térmicas,
  añadir condición térmica (se pone con clics en tramos o vértices, como las restricciones), las
  condiciones (su valor y si actúan en la fase mostrada, desde ella o solo en ella, y borrar), borrar
  condición, las funciones del tiempo y los puntos de control (los diálogos de la 028), añadir y ver
  las secciones de transferencia de calor, y calcular solo el calor. Cada entrada, con su operación
  (inventario) y desactivada con su porqué.
- **El lienzo**: las condiciones térmicas que actúan en la fase (una línea roja clara en su tramo o un
  rombo en su vértice, con su clase, su valor y su función) y las secciones de transferencia.
- **La interpretación**: la temperatura, el flujo de calor (x, y y módulo) y el gradiente en la lista
  de magnitudes con el análisis térmico activado, con su unidad (°C, W/m², °C/m), de dónde salen y su
  convenio; el menú **Calor** con «Calor de la fase…»: cómo se resolvió, su intervalo, el balance,
  el calor por cada sección, los avisos y el contorno adiabático.
- Las traducciones al español de todo lo nuevo (regla 2).

## Lo encontrado

- **La cota de la capacidad consistente avisaba sin decir dónde**: en el caso 077 la da el elemento
  grueso del fondo (0.1 × 0.5 m), donde la temperatura no cambia; el aviso dice ahora el elemento.

## Comprobado

- `tests/test_gui_thermal_v0132.py`: el menú y su lugar, sus operaciones y su español; desactivadas
  sin modelo y con su porqué; los ajustes (nada tocado, nada hecho; una operación con lo que cambió;
  una negativa dicha en el diálogo); las propiedades con su tabla y sin ellas; una condición puesta,
  negada donde su clase no va, cambiada en una fase (desde ella o solo en ella) y borrada; una sección
  dibujada y borrada; las marcas del lienzo; la interpretación con y sin análisis térmico.
