# Tareas — Spec 021, cuadriláteros y malla mapeada

> **Escritas el 2026-12-12** con D1–D19 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D19, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila de la 021.
- [x] T0b. **Los casos 057 a 060 escritos antes de medir** (D17): `caso.md` y `esperado.json` con
  la fuente, los valores (los de los casos 001, 002, 008 y 010), las tolerancias y su porqué, y el
  protocolo del estudio de malla; las mallas por fijar.

## Parte A — v0.0.83: el motor

- [x] T1. **La regla y las formas**: `quadrature.GAUSS_2X2` y `rule_for` con 4 y 8;
  `element_q4.py` y `element_q8.py` (las funciones, sus derivadas, `NODES_L`, `CORNERS`,
  `DIVISOR`, `CENTRE`, `local_of`, `outside`); `triangle.py` con coordenadas locales de cualquier
  forma y el peso w det J / D; los triángulos con `DIVISOR = 2`.

  *Hecho cuando:* los triángulos dan los mismos bits (sus tests de hoy); la regla, contra las
  cifras de la tabla 9.1 y la integral exacta de ξ^p η^q (p, q ≤ 3); las formas: partición de la
  unidad, δ en los nudos, derivadas contra diferencias finitas, reproducción de 1, x, y (Q4) y de
  la serendípita (Q8); el área y el volumen del anillo, exactos.
- [x] T2. **El solver y las cargas**: `solver.SHAPES` con 4 y 8; `loads.side_nodes` con cuatro
  esquinas; `local_coordinates` con la forma; las reglas de la entrada (`element_kind`,
  `degenerate_element`, juntas, infinitos y bulones con cuadriláteros, la tabla de lo validado).

  *Hecho cuando:* la prueba de la parcela A y C (Zienkiewicz y Taylor, §10.3–10.4) con Q4 y Q8,
  rectos y distorsionados, en deformación plana y en axisimetría (con el campo exacto de la
  axisimetría), da el campo lineal a redondeo; un Q8 solo con el mínimo de apoyos, singular, y dos,
  no (fig. 9.14); una carga de lado y una de masa contra su integral; una puntual en un punto
  conocido; la referencia y Rust, iguales; las reglas, cada una con su test.
- [x] T3. **Las mallas del motor**: `mesh_structured.rectangle` y `mesh_radial.quarter_annulus` con
  4 y 8.

  *Hecho cuando:* el área exacta (Arquímedes en los arcos), los lados compartidos con el mismo
  nudo, det J > 0; el hueco de Kirsch con Q8 converge al refinar (una comprobación, no el caso).
- [x] T4. **Regla 7 y cierre de la parte A**: el elemento mueve el número (el mismo modelo con T6,
  Q4 y Q8 da números distintos y los tres convergen a la misma solución); `docs/motor/entrada.md`
  (elementos, regla, lados); el changelog, la versión 0.0.83, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.83). Lo encontrado: la variante de NumPy es la de la
  prueba de concepto (T6 fijo, sin mantener) y no sirve para cuadriláteros (RF-1 corregido a la
  referencia y Rust); la ec. (4.42) de de Souza Neto et al. tiene N2 y N4 cambiadas respecto de su
  figura; el área de un Q8 es exacta con 2 × 2 (det J de grado 3 en cada dirección); el Q8 en el
  hueco de Kirsch converge mucho antes que el T6 con la misma familia. Mutaciones, 8 de 8.

## Parte B — v0.0.84: la malla

- [x] T5. **La topología y la calidad**: un sitio para las esquinas, los lados y el polígono de un
  elemento de 3, 4, 6 u 8 nudos; `quadratic.promote` con celdas de 3 o 4 esquinas; `checks` con
  cuadriláteros (D7); `boundary_map` con los lados de cualquier elemento.
- [x] T6. **La radial** con 4 y 8; los ajustes (`element_kind` de la radial).
- [x] T7. **La malla mapeada** (`mesh/mapped.py`, D8): las esquinas, la igualación de las
  divisiones, el interior, los elementos, la numeración, la salida y sus notas; las reglas
  `mapped_region` y `mapped_divisions`; `geometry.validate` con la clase `mapped` (Q4 y Q8 solo con
  ella y con la radial; ventanas y juntas con cuadriláteros, negadas); `mesher.mesh` la llama.

  *Hecho cuando:* un cuadrilátero recto da el mapa bilineal; los nudos de un arco, en el círculo;
  el área de un dominio con arcos, la de los lados isoparamétricos; dos regiones vecinas comparten
  los nudos de su lado; la igualación (una cadena de lados, una forzada, dos forzadas distintas);
  las negativas, cada una con su test; T3 y T6 por la diagonal más corta; la misma entrada, los
  mismos nudos.
- [x] T8. **Cierre de la parte B**: `docs/malla/entrada.md`; el changelog, la versión 0.0.84, la
  suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.84). Lo encontrado: la comprobación de los nudos que unen
  abanicos suponía triángulos (la esquina opuesta de un cuadrilátero no es un lado); un círculo de
  cuatro arcos tiene cuatro esquinas a 180° (se malla con un núcleo cuadrado y cuatro bloques). La
  partición de las juntas, sacada de `_mesh_once` a `_split_joints` para la mapeada de triángulos.
  Mutaciones, 9 de 9.

## Parte C — v0.0.85: el modelo, el archivo, los resultados

- [x] T9. **El modelo**: la regla `quadrilaterals` (D12) con su frase; el centroide y los lados
  generales (`field.py`, `cracks.py`, `water.py`, `loads.py`, `translate.py`); el archivo 16
  (`ogr_file`, `formato.md`).
- [x] T10. **Los resultados**: la SPR con el polinomio del elemento (D11), el dibujo, la
  localización y las consultas.

  *Hecho cuando:* los triángulos, los mismos bits (el test de la v0.0.14); un campo bilineal (Q4) y
  uno de la serendípita (Q8) recuperados exactos en una malla distorsionada; el dibujo y las
  consultas de una malla de cuadriláteros.
- [x] T11. **Las operaciones y el informe** (D15): `mesh_settings`, el catálogo, el informe; el
  changelog, la versión 0.0.85, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.85). Lo encontrado: la localización de un punto rechazaba
  todo punto de un cuadrilátero (miraba coordenadas locales negativas).

## Parte D — v0.0.86: la ventana

- [x] T12. **El diálogo de la malla** (la clase mapeada con su tamaño, Q4 y Q8), el lienzo (los
  cuadriláteros y sus contornos), la traducción; la lista por componente de la guía; el changelog,
  la versión 0.0.86, la suite entera.

  *Hecha el 2026-12-12* (CHANGELOG_v0.0.86). Lo encontrado: el mensaje de «Mallado» suponía la cota
  B, que la mapeada no tiene. Las partes B, C y D van en un commit, con la suite entera.

## Parte E — v0.0.87: los casos y el cierre

- [x] T13. **057**: el modelo en bloques, su estudio de malla, la medida.
- [x] T14. **058**: Q4 y Q8, ψ = 0 y 30°, sus estudios, las medidas; la plasticidad del Q4 y del Q8
  en deformación plana, abierta si cumplen.
- [x] T15. **059 y 060**: las zapatas con Q8, sus estudios y las medidas; la plasticidad del Q8 en
  axisimetría, abierta si cumple.
- [x] T16. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas con su «Seguimiento»; el plan
  de desarrollo; el changelog, la versión 0.0.87, la suite entera.

  *Hechas el 2026-12-12* (CHANGELOG_v0.0.87). 057 (+0.18 % y 0.057 %, 900 Q8, en la suite); 058 (Q8
  con 8 × 32; Q4 con 32 × 128 y 64 × 256, en la suite con Rust); 059 (+1.85 %, 962 Q8) y 060
  (+1.44 %, 3848 Q8), en el banco. La familia de 057 se enmendó antes de medir (los arcos de 90°
  piden 9 divisiones como poco). **Hallazgos para la propietaria**: el Q4 con ψ = 30° y el 060 solo
  cumplen con la malla siguiente a la familia escrita, y las zapatas con Q8 piden 50 iteraciones.

*Cerrada el 2026-12-12 por la propietaria*, con D1–D19 aprobadas y los tres hallazgos aceptados.
