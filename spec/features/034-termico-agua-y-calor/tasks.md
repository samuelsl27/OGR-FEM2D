# Tareas — Spec 034, el agua y el calor

> **Escritas el 2026-12-16** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22; Kurylyk et al. (2014) bajado a
  `Bibliografia/13_Termico_y_cambio_de_fase/` y anotado en su `00_LEEME.md`, con lo que falta.
- [x] T1. **Las comprobaciones** (`comprobaciones/adveccion.py`): la solución estacionaria, el Péclet
  de celda, Lunardini, el prototipo con la advección.
- [x] T1b. **Los casos 088 y 089 escritos antes de medir el programa** (D15): `caso.md` y
  `esperado.json`, sus tolerancias del prototipo.

## Parte A — v0.0.162: el motor

- [x] T2. **La matriz de advección** (`Assembly.advection`, D3) y el Péclet de celda (D9).

  *Hecho cuando:* la matriz de un T3, un T6 y en axisimetría, frente a su integral escrita aparte; un
  campo uniforme no cambia (K_adv 1 = 0); el aviso con P > 1 y no con P < 1.
- [x] T3. **Los tres solvers con la advección y el balance** (D8, D10).

  *Hecho cuando:* sin velocidad, los mismos bits; con q = 0, lo mismo que sin advección; con q
  perpendicular al gradiente, la recta; la columna de T3 frente a la solución estacionaria y frente al
  prototipo en transitorio; el NCZ con advección frente al prototipo (089); el balance a la identidad.
- [x] T4. **Cierre de la parte A**: `docs/motor/termico.md`, el changelog, la suite entera.

  *T0 a T4 hechas el 2026-12-16* (CHANGELOG_v0.0.162): 11 tests y seis mutaciones; la errata de la ficha
  de VER-THM-08; el prototipo, a −1.55 mm de Lunardini como el numérico publicado (−1.6 mm).

## Parte B — v0.0.163: el modelo, el archivo, los resultados y las operaciones

- [x] T5. **El ajuste** (`ThermalSettings.advection`), su regla (D7) y las velocidades por punto desde
  el flujo de la fase (D5); `calculate` pasa el flujo al calor.
- [x] T6. **El archivo 33** (D12): escribe y lee; lee la 32; la huella.
- [x] T7. **Los resultados**: el balance con la advección, lo dicho con el resultado (D11) y el informe.
- [x] T8. **Las operaciones** (D14).
- [x] T9. **Cierre de la parte B**: la regla 7 en el modelo, el changelog, la suite entera.

  *T5 a T9 hechas el 2026-12-16* (CHANGELOG_v0.0.163): 12 tests y tres mutaciones; el archivo 33; la
  columna de T3 con tres veces el error del prototipo lineal, de malla.

## Parte C — v0.0.164: la ventana

- [x] T10. **Ajustes térmicos**: la casilla de la advección (D13), con `tr()` y su español.
- [x] T11. **Cierre de la parte C**: la lista de la guía de interfaz, el changelog, la suite entera.

  *T10 y T11 hechas el 2026-12-16* (CHANGELOG_v0.0.164): 3 tests y dos mutaciones.

## Parte D — v0.0.165: los casos y el cierre

- [x] T12. **Los casos 088 y 089** medidos contra su referencia con su tolerancia escrita antes; las
  fichas con su «Seguimiento».
- [x] T13. **Cierre de la spec**: los RF uno a uno, el changelog, la suite entera, y el OK de la
  propietaria a D1–D22.

  *T1b y T12 hechas el 2026-12-16* (CHANGELOG_v0.0.165): los dos casos cumplen; el tema de ayuda. T13: cerrada por
  la propietaria el 2026-12-16 («las apruebo»), D1–D22 aprobadas.
