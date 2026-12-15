# Tareas — Spec 029, conducción de calor

> **Escritas el 2026-12-15** con D1–D26 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D26, y la fila de la 029 en `plan_de_desarrollo.md`.
- [x] T0b. **Los casos 075 a 077 escritos antes de medir el programa** (D23): `caso.md` y
  `esperado.json`; las referencias cerradas (`tests/_thermal_029.py`) y los prototipos que las
  contrastan y estiman el error (`comprobaciones/conduccion_1d.py`, `comprobaciones/placa.py`).

## Parte A — v0.0.130: el motor

- [x] T1. **Las matrices**: la conductividad (isótropa, anisótropa, tabla), la capacidad, la fuente y
  los lados (flujo y convección), en T3, T6, Q4 y Q8, plano y axisimetría.

  *Hecho cuando:* el perfil lineal es exacto a redondeo en los cuatro elementos, isótropo y girado;
  la capacidad total es ∫ρc dV; la placa con fuente es exacta con T6 y Q8; la malla de 8 T3 da 200.
- [x] T2. **El estacionario y el transitorio** (D11, D15, D18): el método θ, los pasos que crecen,
  Picard, el balance, la cota, la observación por paso.

  *Hecho cuando:* JCZ (7.144) con orden 1 (θ = 1) y 2 (θ = ½); el transitorio largo tiende al
  estacionario; el balance a redondeo; la convección con h = 0 y con h grande; la tabla constante igual
  a la constante; el aviso de la cota con dientes; el problema singular, negado; el mismo problema
  como agua en el núcleo.
- [x] T3. **Cierre de la parte A**: regla 7, `docs/motor/termico.md`, el changelog, la suite entera.

  *T1 a T3 hechas el 2026-12-15* (CHANGELOG_v0.0.130): 24 tests; el perfil lineal a 10⁻¹² en los cuatro
  elementos, la placa de 8 T3 a 10⁻⁹, el agua del núcleo a 10⁻¹¹, el balance a redondeo, el orden 1 y 2
  en el tiempo. Mutaciones, 7 de 7 (la de la tabla sobrevivió a la primera y trajo su test).

## Parte B — v0.0.131: el modelo, el archivo, los resultados y las operaciones

- [x] T4. **El modelo y su traducción** (D4, D6, D8–D10, D14, D16, D18), con sus reglas.
- [x] T5. **El archivo 26 y la huella** (D24).
- [x] T6. **Los resultados**: `/stages/NNNN/thermal`, el catálogo, la consulta, la sección, el balance
  y las historias (D19–D21).
- [x] T7. **Las operaciones, el informe** y el cierre de la parte B.

  *T4 a T7 hechas el 2026-12-15* (CHANGELOG_v0.0.131): el modelo, la traducción por fase (con la junta
  que no aísla y el vértice que manda en una esquina), el archivo 26, la huella, el grupo `thermal`
  del `.h5`, el catálogo, la sección, el balance, las historias, nueve operaciones y el informe; 18
  tests. Mutaciones, 7 de 7.

## Parte C — v0.0.132: la ventana

- [x] T8. **El menú Térmico, sus diálogos y sus marcas** (D22).
- [x] T9. **Las magnitudes, la sección y el balance en la interpretación**; la traducción; la lista
  por componente; el cierre de la parte C.

  *T8 y T9 hechas el 2026-12-15* (CHANGELOG_v0.0.132): el menú Térmico con sus diálogos, las marcas del
  lienzo, las magnitudes y el menú Calor de la interpretación; 13 tests. Mutaciones, 4 de 4.

## Parte D — v0.0.133: los casos y el cierre

- [x] T10. **075 a 077**: los modelos, la medida y los tests.
- [x] T11. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-THM`; el plan de desarrollo;
  el changelog, la versión 0.0.133, la suite entera.

  *T10 y T11 hechas el 2026-12-15* (CHANGELOG_v0.0.133): los tres casos **cumplen** con los números del
  prototipo (075 A, 200 a 3·10⁻¹⁴; 075 B, 2.5·10⁻⁴ °C; 076, 0.130 %; 077, 0.061 y 0.013 °C); 5 tests. Las
  partes C y D van en un commit. Queda el OK de la propietaria a D1–D26.

**Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D26 aprobadas. El código es el
de 2430d46. Sin subir.
