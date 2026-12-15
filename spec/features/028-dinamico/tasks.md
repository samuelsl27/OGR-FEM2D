# Tareas — Spec 028, análisis dinámico en el tiempo

> **Escritas el 2026-12-15** con D1–D28 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes. Las tareas de interfaz cierran además con la lista por
componente de `spec/constitution/guia-de-interfaz.md`. Si una tarea pide tocar `rust/`, se para y se
propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D28, y la fila de la 028 en `plan_de_desarrollo.md`; lo
  leído de las dos fuentes, en `Referencias/Bibliografia/00_LEEME.md`.
- [x] T0b. **Los casos 070 a 074 escritos antes de medir el programa** (D26): `caso.md` y
  `esperado.json`; las referencias cerradas (`tests/_dynamics_028.py`) y el prototipo de una
  dimensión que las contrasta y estima el error (`comprobaciones/ondas_1d.py`).

## Parte A — v0.0.124: el motor

- [x] T1. **Las funciones del tiempo, la masa y Rayleigh** (`reference/dynamics.py`).

  *Hecho cuando:* la masa total es exacta en T3, T6, Q4 y Q8, en plano y en axisimetría; la matriz
  del T3 es la de ZT (17.18); la concentrada, la de la Fig. 17.1 (T3, T6) y 3/76–16/76 (Q8); las dos
  frecuencias dan ζ en las dos; cada función vale lo que dice antes, dentro y después de su tabla.
- [x] T2. **El paso en `solve_stage`** (D3, D4, D7, D10, D11).

  *Hecho cuando:* el oscilador contra su forma cerrada con orden 2; la energía constante con γ = ½, β
  = ¼ y decreciente con γ > ½; el movimiento impuesto por sus tres caminos; un paso que se parte; la
  ley plástica; sin `dynamics`, los mismos bits.
- [x] T3. **La fase dinámica** (`model.Stage.dynamic`, `analysis`): el peso de golpe, la reacción del
  apoyo soltado, la continuación entre fases, las historias y los máximos, las reglas de D19.
- [x] T4. **Las frecuencias naturales** (D21): la columna, f_i = (2i − 1)c/(4L); la viga biapoyada,
  ω_n = n²π²√(EI/m)/L²; la masa participante suma la total.
- [x] T5. **Cierre de la parte A**: regla 7, `docs/motor/dinamico.md`, el changelog, la suite entera.

  *T1 a T5 hechas el 2026-12-15* (CHANGELOG_v0.0.124): 31 tests; el oscilador con orden 2, la
  energía a 10⁻⁹, la viga de DYN-03 al 1 %. Lo encontrado: la aceleración de lo que se mueve tiene que
  pasar de una fase a otra (con ella, dos fases son una a 10⁻¹³; sin ella, a 10⁻³). Mutaciones, 8 de 8
  (la de β en los revestimientos sobrevivió a la primera y trajo su test).

## Parte B — v0.0.125: los contornos

- [x] T6. **El contorno absorbente y la base flexible** (D12, D14).

  *Hecho cuando:* una onda P y otra S salen sin reflejarse; con otro medio detrás, (Z₁ − Z₂)/(Z₁ +
  Z₂); el estrato sobre la base flexible da su amplificación armónica cerrada; la onda incidente a la
  mitad da lo mismo que la de afloramiento.
- [x] T7. **El campo libre y el atado** (D15, D16).

  *Hecho cuando:* el estrato con campo libre y con atado es la columna sola (Q4, redondeo; T6,
  medido); con los laterales fijos, no.
- [x] T8. **Los muelles, los amortiguadores y las masas** (D13), y el cierre de la parte B.

  *T6 a T8 hechas el 2026-12-15* (CHANGELOG_v0.0.125): 19 tests; el campo libre y el atado, iguales a
  10⁻¹³ con Q4 y Q8 y a 8·10⁻⁴ con T6. Mutaciones, 8 de 8. Las partes A y B van en un commit.

## Parte C — v0.0.126: el modelo, el archivo, los resultados y las operaciones

- [x] T9. **El modelo y su traducción** (D8–D18, D22, D24), con sus reglas y sus avisos.
- [x] T10. **El archivo 25 y la huella** (D25).
- [x] T11. **Los resultados**: `/stages/NNNN/dynamic`, las historias, el CSV y el espectro (D20, D21).
- [x] T12. **Las operaciones, el informe** y el cierre de la parte C.

  *T9 a T12 hechas el 2026-12-15* (CHANGELOG_v0.0.126): el modelo (`Model.dynamics`, `Stage.dynamic`), su
  traducción, el archivo 25, la huella, los resultados (`/stages/NNNN/dynamic`, las magnitudes de los
  nudos, las historias y el espectro) y 16 operaciones; 42 tests. Mutaciones, en el changelog.

## Parte D — v0.0.127: la ventana

- [x] T13. **El menú Dinámico, sus diálogos y sus marcas** (D23).
- [x] T14. **Las historias, el espectro y las magnitudes en la interpretación**; la traducción; la
  lista por componente; el cierre de la parte D.

  *T13 y T14 hechas el 2026-12-15* (CHANGELOG_v0.0.127): el menú Dinámico con siete diálogos, las
  marcas del lienzo y el menú Dinámico de la interpretación (historias, espectro, cómo se resolvió
  cada fase y la tabla); `results_open` da el `dynamic` de cada fase; 23 tests; dos hallazgos del
  diálogo (el orden de las fases y la casilla del vértice). Mutaciones, en el changelog.

## Parte E — v0.0.128: los casos y el cierre

- [x] T15. **070 a 074**: los modelos, la medida y los tests.
- [x] T16. **Cierre**: «Los RF, uno a uno» en `spec.md`; las fichas `VER-DYN`; el plan de desarrollo; el
  changelog, la versión 0.0.128, la suite entera.

  *T15 y T16 hechas el 2026-12-15* (CHANGELOG_v0.0.128): los cinco casos, construidos por el programa
  con la malla mapeada de cada uno y guardados en su carpeta, **cumplen** todos dentro de las
  tolerancias escritas antes de medir (070, la historia a 0.12 %; 071, la media cuadrática a 3.1 %;
  072, 4·10⁻⁵; 073, la llegada a 0.14 %; 074, 0.83 % y 3.8 % en el punto lejano); 7 tests. RF-5 queda
  en parte (sin test dinámico con bulones ni juntas). Las partes C, D y E van en un commit: la suite de
  la parte C vio la leyenda sin velocidades antes de su commit.

**Cerrada por la propietaria el 2026-12-15** («Apruebo y cierra»): D1–D28 aprobadas. El código es el
de c24c3be (suite 2523 de 2523). Sin subir.
