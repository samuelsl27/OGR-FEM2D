# OGR FEM2D v0.0.65

**Spec 017, parte C: el flujo en la ventana.** En `main`; no toca el motor ni `rust/`.

## Lo nuevo

- **El menú *Agua*** tiene las entradas del flujo (D13), cada una con su operación
  (`gui/inventory.py`) y en español:
  - *Propiedad hidráulica (flujo)...*: Ks (sin valor por defecto, escrito como texto: 2e-6), K2/K1,
    el ángulo de K1 y la función k(ψ) con solo los parámetros que lee (`hydraulic_property_set`);
  - *Añadir condición del flujo...*: la clase, el valor y la casilla de la cara de rezume
    (desmarcada por defecto, D3, dicho en el diálogo); después se pulsan los segmentos o los vértices,
    como las restricciones; un tramo que sigue al anterior lo alarga; un caudal va en un vértice y
    una infiltración en un segmento (dicho si no);
  - *Condiciones del flujo...*: el valor de cada una y si actúa en la fase que se ve, desde ella o
    solo en ella (`flow_condition_stage`), y borrar una; *Borrar condición del flujo*, pulsándola;
  - *Ajustes del flujo...*: los del núcleo, con sus valores por defecto dichos;
  - *Añadir sección de descarga* (dibujarla, abierta y de lados rectos) y *Secciones de descarga...*
    (borrarlas);
  - *Calcular solo el flujo*: lo que dice `flow_run`, fase a fase.
  - En *Propiedades hidráulicas*, el método *Flujo por elementos finitos*, que avisa si al material
    le falta su propiedad hidráulica.
- **El lienzo** dibuja las condiciones del flujo que actúan en la fase (una línea gruesa a lo largo
  del tramo, o un rombo en el vértice, con su clase y su valor) y las secciones de descarga.
- **La interpretación**: las magnitudes del flujo en el selector cuando algún material lo usa
  (altura total, de presión, presión del flujo, velocidades, gradiente y permeabilidad), dibujadas
  sobre los triángulos del flujo; su valor bajo el cursor (`results_query` `at`); el menú *Flujo*
  con *Flujo de la fase...* (convergencia, balance, cara de rezume y el caudal de las secciones) y
  *Líneas de flujo y superficie libre* (doce líneas repartidas, la isolínea p = 0 y los nudos de la
  cara de rezume sujetos a P = 0).

## Lo que se encontró (regla 6)

- **La interpretación guardaba la fusión de los triángulos por fase y nivel**: un campo del flujo
  (otros triángulos) reutilizaba la de las tensiones y fallaba. La clave lleva ahora si es del flujo.
- **El test de tiempo de la interpretación del caso 005** (`test_gui_interpret_v0015`,
  `test_case_005`, el primer dibujo ≤ 1 s) falla hoy también con el código de la v0.0.62, sin el
  flujo: 1.03–1.08 s medidos en un worktree de `HEAD` (la máquina, más lenta hoy que el 2026-12-05,
  0.6 s). No se toca su umbral; se dice.

## Tests

- `tests/test_gui_flow_v0065.py` (10): el menú y su español; los diálogos (propiedad, ajustes,
  condiciones), colocar, cambiar y borrar condiciones, dibujar y borrar secciones, calcular solo el
  flujo, la interpretación con y sin flujo.
- Los censos al día: el texto español de cada `tr()`, los textos iguales en español (`K2/K1`), las
  convenciones del catálogo con las del flujo, el menú *Agua* de la 010.
