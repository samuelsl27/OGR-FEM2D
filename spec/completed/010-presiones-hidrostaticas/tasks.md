# Tareas — Spec 010, presiones intersticiales hidrostáticas

> **Aprobadas por la propietaria (2026-12-06)**, con D1–D17 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada una:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas
(`{etiqueta: (archivo, texto, sustituto)}`), anotadas aquí. Las tareas de interfaz cierran además
con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar
`rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas aprobados**, con D1–D17, en un commit propio, con:
  - la petición a OGR-Core (`pedido_ogr_core_agua.md`), entregada a la propietaria para su sesión;
  - `plan_de_desarrollo.md` al día en la fila y la sección de la 010 (los geosintéticos a la 016,
    dos interpoladores, `TI-GRAV`, los casos 022 y 023, las cuatro versiones) y en las de la 011 y la
    016.

  *Hecho cuando:* todo eso está en el commit, y la spec 016 dice que recibe los geosintéticos.

  *Hecho (2026-12-06)*: OK de la propietaria a D1–D17 y al plan; `plan_de_desarrollo.md` (la fila y
  la sección de la 010, la fila y la sección de la 016) y el «Fuera de alcance» de la spec 016, al
  día. La petición, en esta carpeta, para que la propietaria la lleve a la sesión de OGR-Core.
- [x] T0b. **Los casos 022 y 023 escritos antes de medir** (D15): `caso.md` y `esperado.json` con
  la fuente, el valor esperado, la tolerancia y su porqué, el dominio, el material, el agua, los
  ajustes del cálculo y del SSR (tolerancia de búsqueda 0.002), la malla a `null` y el estudio por
  hacer (dos familias; la más fina de A). En `PENDING`. Antes, sobre la página:
  - la fig. 6.28 y la tabla 6.4 de DWB (renderizadas);
  - el `caso.md` y el `modelo.ogr` del caso 005 de Slip2D;
  - el `caso.md` del 021 (sus contornos y su material).

  *Hecho cuando:* los dos casos están en un commit propio, antes de cualquier medida, y el test de
  los casos los reconoce como pendientes.

  *Hecho (2026-12-06)*: `validacion/casos/022-talud-sumergido-ssr` y `023-arai-tagyo-ej3-ssr`, en
  `PENDING` de `tests/test_validation_cases_v001.py`. Mutaciones (quitar uno de `PENDING`, fijarle la
  malla): 2 de 2 detectadas. Sobre la página: la fig. 6.28 y la tabla 6.4 de DWB, renderizadas; el
  `caso.md` y el `modelo.ogr` del caso 005 de Slip2D (el nivel, γw = 9.81, Hu = 1, γsat sin usar, la
  superficie sin asignar, que aquí va explícita por D11); el `esperado.json` del 021, del que sale el
  023. Decidido al escribirlos:
  - el 022 en SI con conversión exacta y γw = 62.4 pcf, el del libro, que se dice con el resultado;
  - el dominio de la ficha, con su estudio;
  - la B del 022 en 0.14H y 0.07H, como la del 021;
  - **la malla de los dos, la más fina de A**, escrita ya en el criterio (decisión de la propietaria
    para la 009);
  - no dicen `"se_corre_en": "banco"` hasta tener malla y runner.

## Parte A — v0.0.31: el agua en el motor

- [x] T1. **La entrada del motor** (D1, D5): `Stage.pore_pressures` y `Stage.unit_weights`, una por
  punto de integración o None, con sus reglas en `validate()`; `docs/motor/entrada.md`. Empieza
  `CHANGELOG_v0.0.31.md` y `docs/motor/agua.md`.

  *Hecho cuando:* cada regla rechaza lo suyo con su sitio (número, finitos, γ ≥ 0); None es lo de
  hoy. Mutaciones: quitar cada comprobación.

  *Hecho (2026-12-06, v0.0.31)*, con T2: las dos reglas en el censo de `test_engine_input_v002`
  (quitar la de longitud la hace fallar).
- [x] T2. **La presión y el peso por punto en la carga de la fase** (D1, D5):
  - `stage_load` con f_int(p m) (la rutina de la referencia, una vez por fase) y con la fuerza de
    masa de un γ por punto (`loads.body_forces` con un γ por punto de la regla);
  - las tensiones iniciales, efectivas: el motor no les suma nada (corregido en la T3: abajo);
  - las tensiones que entrega el motor, efectivas, con `StageOutcome.pore_pressures`.

  *Hecho cuando:* sin agua, los casos 005 a 021 y la suite dan lo mismo bit a bit (se comprueba
  sobre las tensiones y los desplazamientos de un modelo de cada clase); p = 0 explícito = None; un
  campo constante total con agua y sin peso no se mueve en la primera fase; f_int(p m) con p
  uniforme es la presión sobre el contorno (identidad de la divergencia). Mutaciones: el signo de
  p m, sin la componente σzz, p sumada en las dos variantes con rutinas distintas, el estado inicial
  sin p₁, el peso del material en lugar del del punto.

  *Hecho (2026-12-06, v0.0.31)*: `test_water_engine_v0031.py` (16 tests); `docs/motor/agua.md`;
  `docs/motor/entrada.md`. El «bit a bit» se comprueba con == en el talud plástico de la 009 con la
  referencia y con Rust. f_int(p m) se calcula una vez por fase con la referencia para las dos
  variantes, así que la mutación «rutinas distintas» no se puede escribir. Mutaciones: 8 de 8 (en el
  changelog). Hallado al escribir el test del campo total (regla 6, sin consecuencia): la idea de un
  bloque «sujeto todo alrededor» no lo estaba (las esquinas de arriba quedaban libres en y). El test
  compara ahora con y sin agua, que es el invariante.
- [x] T3. **Las identidades del motor** (D16: 1, 2, 3, 4, 8 y 9), sobre modelos discretos con p
  dada por el test:
  - la columna hidrostática;
  - el talud sumergido frente al seco con γ′;
  - la altura sobre la coronación;
  - el nivel bajo el modelo;
  - el SSR asociado con p fija, con 1 y con W procesos;
  - Rust frente a la referencia.

  Antes de medir, las tolerancias en el changelog: redondeo (1e-9 relativo) en 1 a 3; bit a bit en
  4; en el SSR, la misma tabla de respuestas.

  *Hecho cuando:* todas en verde. Si una exacta no lo es, se para y se reporta (regla 6).
  Mutaciones: ponderar p con otra regla, embalse sin la componente del lado inclinado, recalcular p
  en cada prueba.

  *Hecho (2026-12-06, v0.0.31)*: `test_water_identities_v0031.py`. Errores de 1e-15 a 3e-15 y la
  misma tabla del SSR en las tres variantes del talud (en el changelog). **Hallado**: la regla del
  estado inicial del plan dejaba el esqueleto traccionado con el peso desde cero. Se reportó, y **la
  propietaria decidió que el motor recibe la tensión inicial en efectivas** y que el preproceso
  convierta el campo total (T7). Mutaciones: 4 de 4. «Embalse sin la componente del lado inclinado»
  y «recalcular p» no se pueden escribir en el motor: el embalse y p los da el test, y el motor no
  calcula p.

## Parte B — v0.0.32: el modelo y el preproceso

- [x] T4. **La fijación del núcleo con la capa del agua** (D2): `pyproject.toml`, el `.venv`
  (`pip install --no-deps --force-reinstall`) y lo que pida su changelog, en un commit propio; la
  suite entera con la versión nueva en su cabecera. **Si la etiqueta no existe, la parte B se para
  aquí y se dice.** A la propietaria, la fila de `docs/consumidores.md` de OGR-Core.

  *Hecho (2026-12-06, v0.0.32)*: OGR-Core v0.2.23 (`ogr_core.hydraulic.water_rules`). Su changelog no
  pide nada obligatorio. Cambian `pyproject.toml`, el `.venv`, `AGENTS.md` y las listas de
  `test_project_setup_v001` y `test_gui_window_v0014`.
- [x] T5. **El agua en el modelo y en el archivo** (D3, D5, D6, D10, D11):
  - `WaterSurface`; el agua de cada material y de cada fase; γsat, K y Kz por material;
  - `WaterSettings` (γw = 9.81); `WaterGrid`; el campo gravitatorio con la superficie real;
  - sus reglas en `problems()` con su frase;
  - formato 5, que lee la 4; la huella; las ediciones puras.

  *Hecho cuando:* la 4 se lee sin agua; la 5 guarda y lee cada campo con los mismos bytes; la huella
  cambia con cada cosa que cambia u y no con lo que no; un material con método de superficie y sin
  superficie no es válido. Mutaciones: un campo sin escribir, sin leer o fuera de la huella.

  *Hecho (2026-12-06, v0.0.32)*: `test_water_model_v0032.py`; mutaciones 9 de 9. **El campo
  gravitatorio con la superficie real pasa a la T7**, con su cálculo, su diálogo y su operación: toca
  la interfaz y el informe, que son de ella. **Las operaciones del agua se adelantan de la T8**: el
  censo exige una operación por cada edición pública. Las de la T8 que quedan: `field_set` con la
  superficie real.
- [x] T6. **El preproceso** (`model/water.py`; D2, D4, D5, D7–D11):
  - p por punto y por fase con la capa del núcleo;
  - la columna con las regiones de este modelo;
  - el peso por punto (γsat bajo el nivel si se pide);
  - el embalse como cargas de lado normales;
  - la negativa si la superficie no cubre;
  - los cortes de succión contados;
  - `to_engine` con todo, y `deciding_values` del agua.

  *Hecho cuando:* cada método da la expresión escrita en el test y la misma u que `pore_pressure_at`
  en el proyecto de Slip2D del caso 005; identidades 5, 6 y 10; regla 7 para γw, Hu, Hu automático,
  γsat, interpolador, ru, u constante y la superficie de cada fase. Mutaciones: Hu sin acotar, el
  embalse con una línea piezométrica, Ru sin el agua embalsada, la columna con γsat sin pedirlo, la
  rejilla sin el recorte del nivel freático.

  *Hecho (2026-12-06, v0.0.32)*: `model/water.py`, `test_water_pressure_v0032.py`; mutaciones 9 de 9.
  - Decidido en la tarea: **los niveles freáticos de una fase son los que usan sus materiales en
    ella**.
  - El campo total, a efectivas, se adelanta de la T7.
  - **Hallado**: la columna contaba dos veces los puntos en un lado vertical (4 % en los estratos).
    Ahora se toman dos verticales a un pelo del punto.
  - La comparación con el núcleo en el proyecto del caso 005 de Slip2D se pasa a la T9, que trae la
    apertura.
  - Las mutaciones del núcleo (Hu, embalse piezométrico, recorte) no se pueden escribir aquí: son del
    núcleo, y sus tests las cubren.
- [x] T7. **`TI-GRAV` y el agua en el campo de estratos** (D6): σ′v = σv − u, σ′h = K σ′v, σ′z =
  Kz σ′v, con u de la primera fase. K y Kz son del material en `TI-GRAV` y del estrato en el campo de
  estratos. **El campo total del usuario, a efectivas** (σ₀ + p₁ m), solo en los materiales que
  empiezan con campo: el motor no suma nada desde la T3. La conversión, en `conventions`. Los textos
  viejos que decían «spec 009».

  *Hecho cuando:*
  - superficie horizontal, elástico, K = ν/(1 − ν): la primera fase no mueve nada (redondeo);
  - **en el SSR asociado de un talud grueso, F con el peso inicial = F desde cero** dentro de la
    tolerancia de la búsqueda. Si no, se para y se reporta (regla 6);
  - K y Kz mueven el número.

  Mutaciones: K sobre la total, u de la última fase, la columna sin el agua embalsada.

  *Hecho (2026-12-06, v0.0.32)*: `test_water_field_v0032.py`; mutaciones 7 de 7. **El SSR asociado del
  caso 019 grueso da el mismo intervalo con el campo y con el peso desde cero** (h = 4 y 2).
  **Hallado**: un punto sobre el nivel freático tomaba el peso de arriba. Ahora toma el lado de su
  elemento. `field_set` con la superficie real (lo que quedaba de la T8), hecho aquí.
- [x] T8. **Las operaciones** (D3): `water_surface_set` y `water_surface_delete`, `hydraulic_set`,
  `water_settings`, `water_grid_set` y `water_grid_delete`; `material_set` con γsat, K y Kz;
  `field_set` con la superficie real. Desde la ventana, la línea de órdenes y el MCP; el catálogo.

  *Hecho cuando:* argumentos desconocidos o fuera de rango dan un error con su nombre; un paso de
  deshacer; el censo de operaciones en verde.

  *Hecho (2026-12-06, v0.0.32)*: en la T5 (`test_water_model_v0032`, `TestTheOperations`) y en la T7
  (`field_set`).
- [x] T9. **La apertura de Slip2D trae el agua** (D3, D10, D11): las superficies, las propiedades
  hidráulicas, la rejilla y la superficie resuelta explícita, todo dicho en el informe. Lo que no se
  trae (filtración, desembalse, B-bar, `allow_suction`), también dicho.

  *Hecho cuando:* el caso 005 de Slip2D se abre y da, punto a punto, la u de Slip2D; el informe lo
  dice todo.

  *Hecho (2026-12-06, v0.0.32)*: `test_water_import_v0032.py`, con el talud del caso 005 construido con
  el núcleo (los tests no leen el repositorio de Slip2D): la u, igual bit a bit. Mutaciones: 6 de 6.
- [x] T10. **Los resultados** (D12):
  - p por fase en el `.h5` (opcional, sin cambiar `format_version`);
  - u y las efectivas en el catálogo y en las consultas;
  - el informe y lo que decide el resultado.

  *Hecho cuando:* un `.h5` de la v0.0.30 se lee con p = 0; σ = σ′ − p m en un único sitio; el censo
  de `deciding_values`. Cierra `CHANGELOG_v0.0.32.md`.

  *Hecho (2026-12-06, v0.0.32)*: `test_water_results_v0032.py`; mutaciones 6 de 6. Las magnitudes de
  siempre son las totales, y las efectivas son gemelas con `_eff`, como en el programa de referencia
  («Effective Sigma 1»); el factor de resistencia, sobre la efectiva.

## Parte C — v0.0.33: la interfaz

- [x] T11. **El menú *Agua* y las superficies**: añadir un nivel freático o una línea piezométrica
  (por clic o por tabla), editarla y borrarla, con su asignación a materiales al terminar (como
  P07), su símbolo y su número en el lienzo.
- [x] T12. **Los diálogos**:
  - propiedades hidráulicas por material, con la superficie de cada fase y Hu propio o automático;
  - ajustes del agua (γw);
  - la rejilla, con tabla, lectura de texto y tipo;
  - γsat, K y Kz en el de materiales;
  - la superficie real en el de la tensión de campo.
- [x] T13. **El dibujo y la interpretación**: el embalse y el agua en el lienzo; σ, σ′ y u en la
  interpretación; el informe en la ventana; traducciones.

  *Hecho cuando (C entera):* los censos de traducción, de menús y de operaciones en verde; cada
  diálogo lee del modelo y aplica por su operación; la lista de la guía de interfaz. Cierra
  `CHANGELOG_v0.0.33.md`.

  *Hecho (2026-12-06, v0.0.33)*: `test_gui_water_v0033.py` (17 tests); mutaciones 7 de 7. La
  asignación al terminar entra en el mismo paso que la superficie (`water_surface_set` con
  `materials`), y si se cancela la superficie entra sola. El embalse se dibuja relleno bajo cada
  nivel freático. Se encontraron y se corrigieron dos fallos de la propia parte: el lienzo con el
  campo de la superficie real y el símbolo al revés.

## Parte D — v0.0.34: los casos y el cierre

- [x] T14. **El caso 022** (SLP-35):
  - el estudio de malla con dos familias y el del dominio;
  - la malla, la más fina de A;
  - el banco con las dos variantes y la identidad entre ellas;
  - Slip2D (Spencer) en el mismo modelo, en «F_slip2d».
- [x] T15. **El caso 023** (SLP-12): lo mismo, con Slip2D (Bishop y Spencer, su caso 005) y el
  cociente con el 021.
- [x] T16. **Las medidas sin criterio**:
  - la curva F–L/H del ej. 5 de G&L sobre el talud del 019, con γ/γw dicho;
  - SLP-14 (Ru = 0.5) con Slip2D al lado;
  - la sensibilidad a las iteraciones y a las particiones en 022 y 023.
- [x] T17. **El cierre**:
  - los RF, uno a uno, con sus tests;
  - el barrido de las reglas 7 y 12;
  - las fichas (SLP-12, 35, 14, 07, 104 y 48) con su «Seguimiento» y las anomalías de la revisión;
  - el plan de desarrollo, la hoja de ruta y la 011, que es la siguiente;
  - `CHANGELOG_v0.0.34.md`;
  - la spec, en manos de la propietaria para cerrarla.

  *Hecho (2026-12-06, v0.0.34)*:
  - **022**: la malla A con h = 0.4572 m da [1.59375, 1.5957] frente a 1.60 (−0.39 y −0.27 %). Las
    dos alturas de agua dan el mismo intervalo en las cinco mallas. El dominio hondo y la
    sensibilidad no mueven F. Slip2D: Spencer 1.5989 y 1.5970.
  - **023**: la malla A con h = 1 m da [1.11914, 1.12109] frente a 1.138 (−1.66 y −1.49 %). La
    sensibilidad no mueve F, y no sale embalse por redondeo. Slip2D: Bishop 1.1200. El cociente con
    el 021 es 0.7958, frente a 0.7843 publicado y 0.7930 de Slip2D.
  - **Las medidas sin criterio**: la curva de G&L ej. 5, con el mínimo (1.32) entre L/H = 0.6 y 0.8,
    y con L/H = 1 igual al 019 prueba a prueba; SLP-14.
  - En el banco con `run_ssr_case` y la identidad de las variantes; `test_cases_022_023_v0034.py`;
    mutaciones 4 de 4. Las fichas, el plan de desarrollo y la hoja de ruta, al día.
  - `CHANGELOG_v0.0.34.md`.

  (**Spec cerrada el 2026-12-06 por la propietaria**, con la suite entera en verde en local en
  `f9bf925`, sin esperar a su CI, run 47701709381.)
