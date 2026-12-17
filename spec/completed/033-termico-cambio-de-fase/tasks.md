# Tareas — Spec 033, el cambio de fase y las leyes de propiedades térmicas

> **Escritas el 2026-12-16** con D1–D24 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D24; las fuentes bajadas a
  `Bibliografia/13_Termico_y_cambio_de_fase/` y anotadas en su `00_LEEME.md`, con lo que falta.
- [x] T1. **Las comprobaciones** (`comprobaciones/cambio_de_fase.py`): Neumann y Lunardini deducidas y
  comprobadas; el prototipo de una dimensión con la entalpía concentrada y el NCZ.
- [x] T1b. **Los casos 084 a 086 escritos antes de medir el programa** (D20): `caso.md` y
  `esperado.json`, sus tolerancias del prototipo.

## Parte A — v0.0.156: el motor

- [x] T2. **Las leyes en un punto** (`engine/reference/freezing.py`): las tres curvas con f y f', la
  capacidad, la entalpía, la capacidad aparente, los candidatos de T*, Johansen y Côté y Konrad (D5–D9).

  *Hecho cuando:* cada curva y su derivada frente a diferencias finitas; C_a = dh/dT; la entalpía con
  ρc constante y sin agua, la de la 029; Johansen y Côté y Konrad frente a sus formas escritas aparte
  (Dai, CK04, BM18), sin helar y helado; los límites (S_r = 0 y 1, θ = 0).
- [x] T3. **La entalpía y el NCZ en el transitorio** (`thermal.py`, D3, D4): la entalpía por nudo, el
  NCZ con el signo de TGR (21), Picard sobre K, el balance con su latente (D16); el estacionario con las
  leyes (D12); los campos del agua (D15).

  *Hecho cuando:* sin agua, los mismos bits; con ρc constante y sin latente, la 029 concentrada con
  θ = 1 a la tolerancia; el balance con latente a la tolerancia; la congelación del agua pura de TGR
  (tabla E1) contra Neumann; el NCZ con un paso de un día; la columna de Q4 igual al prototipo.
- [x] T4. **Cierre de la parte A**: regla 7 en el motor, `docs/motor/termico.md`, el changelog, la
  suite entera.

  *T0 a T4 hechas el 2026-12-16* (CHANGELOG_v0.0.156): 23 tests y ocho mutaciones; el signo de Q del
  NCZ, errata de la fuente; Picard sobre k que cicla con Johansen no saturado (D4 ampliada).

## Parte B — v0.0.157: el modelo, el archivo, los resultados y las operaciones

- [x] T5. **El modelo** (`ThermalWater`, las constantes de `ThermalSettings`), sus reglas (D14) y la
  traducción por fase a `Water` y `Constants`; la negativa de θ ≠ 1 o no concentrada.
- [x] T6. **El archivo 31** (D17): escribe y lee; lee la 30; la huella.
- [x] T7. **Los resultados**: el `.h5` (f, θ_u, θ_i), el catálogo («agua no congelada», «fracción
  helada»), el latente del balance, las notas (D15) y el informe.
- [x] T8. **Las operaciones** (D19) y la consulta.
- [x] T9. **Cierre de la parte B**: la regla 7 en el modelo (cada opción mueve el número), el changelog,
  la suite entera.

  *T5 a T9 hechas el 2026-12-16* (CHANGELOG_v0.0.157): 13 tests; el archivo 31, la huella que no
  cambia sin agua, el `.h5` con `water` y tres magnitudes nuevas.

## Parte C — v0.0.158: la ventana

- [x] T10. **Propiedades térmicas**: el bloque «Agua y hielo» (D18), con `tr()` y su español.
- [x] T11. **Ajustes térmicos**: las constantes. Las magnitudes nuevas en Interpretar.
- [x] T12. **Cierre de la parte C**: la lista de la guía de interfaz, el changelog, la suite entera.

  *T10 a T12 hechas el 2026-12-16* (CHANGELOG_v0.0.158): 6 tests; las casillas que no son de la
  elección, desactivadas y vacías (regla 7); los defectos, del modelo.

## Parte D — v0.0.159: los casos y el cierre

- [x] T13. **Los casos 084 a 086** medidos contra su referencia con su tolerancia escrita antes; las
  fichas con su «Seguimiento».
- [x] T14. **Cierre de la spec**: los RF uno a uno, el changelog, la suite entera, y el OK de la
  propietaria a D1–D24.

  *T1b y T13 hechas el 2026-12-16* (CHANGELOG_v0.0.159): los tres casos cumplen, con los números del
  prototipo. T14: cerrada por la propietaria el 2026-12-16, D1–D24 aprobadas.

## Ampliación — v0.0.160 (D25–D29, pedida por la propietaria el 2026-12-16)

- [x] T15. **El motor**: Côté y Konrad helado con n_f y S_rf, la k_s del cuarzo, la curva de Anderson y Tice.
- [x] T16. **El modelo, el archivo 32, las operaciones y el diálogo.**
- [x] T17. **Los casos**: 086 rehecho y 087 (VER-THM-12, Johansen), escritos antes de medir.
- [x] T18. **Cierre de la ampliación**: el changelog, la suite entera (2856/2857; el intermitente del
  SSR, en verde solo) y el commit.
