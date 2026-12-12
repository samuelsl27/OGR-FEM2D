# Tareas — Spec 020, complementos del análisis de taludes por SSR

> **Escritas el 2026-12-11** con D1–D22 de `spec.md` y el plan de `plan.md`.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde
  (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes: mutaciones sistemáticas, anotadas aquí. Las tareas de
interfaz cierran además con la lista por componente de `spec/constitution/guia-de-interfaz.md`. Si
una tarea pide tocar `rust/`, se para y se propone la rama corta (AGENTS.md).

## Antes de programar

- [x] T0. **Spec, plan y tareas**, con D1–D22, en un commit propio, con `plan_de_desarrollo.md` al
  día en la fila y la sección de la 020.
- [x] T0b. **Los casos 052 a 056 escritos antes de medir** (D18): `caso.md` y `esperado.json` con la
  fuente, los valores (`comprobaciones/gibson.py`, `curva_potencial.py`), las tolerancias y su
  porqué; las mallas por fijar. La coronación de Baker, resuelta en la fuente de la ficha.

  *Hecho el 2026-12-11.* Lo encontrado al escribirlos: **con el E0 de STR-25 (0.0001 kPa) y ν =
  0.495 la capa asienta 54.96 mm, no los 50 de Gibson**: la compresibilidad de la capa más blanda da
  un término en ln(1/E0) (con E0 = 1, 45.5 mm) que una malla no resuelve, así que el 46.8 de la
  referencia es un valor de su malla; el caso toma E0 = 29.9 kPa (`gibson.py`). La coronación de los
  ejemplos de Baker, en 6.434: la Parte 4 rotula «(6, 6)» y dibuja el vértice en 6.43. La geometría
  del círculo tangente y la monotonía de s(σn) con b ≥ 1/2, comprobadas contra una minimización
  directa (`curva_potencial.py`). Los cinco, en `PENDING` hasta la parte D.

## Parte A — v0.0.78: el motor

- [x] T1. **El sismo** (D5–D7): `Stage.seismic` del motor; la fuerza de masa γ (kh, kv − 1) en
  `stage_load` y en `excavation_force`; las reglas.

  *Hecho cuando:* con kh = kv = 0, los mismos bits; el sismo = la gravedad girada y escalada (un
  bloque elástico); kh y kv mueven el número.
- [x] T2. **Los valores por punto** (D12, D14): `Material.point_values`, `law_at`; `solver.Model.point_laws`
  y `geometry`; `analysis`; el SSR; el camino regularizado; las reglas (nombres, longitud, la ley de
  cada punto); la consolidación con E variable, negada.

  *Hecho cuando:* valores iguales a los del material dan los mismos bits; la columna edométrica con
  E lineal contra su integral cerrada; Rust = referencia; el SSR reduce cada punto.
- [x] T3. **La curva potencial** (D8–D11): `power_curve.py` (F, el potencial, los retornos, la
  tangente), KIND 4, la reducción, la variante de Rust que la delega, las reglas. Empieza
  `CHANGELOG_v0.0.78.md`.

  *Hecho cuando:* regla 8: con b = 1 los mismos estados que Mohr-Coulomb en trayectorias variadas;
  con b < 1 el círculo devuelto es tangente a la envolvente (con una distancia calculada aparte);
  la tangente consistente contra diferencias finitas; el vértice con r > 0 y su negativa con r = 0;
  el SSR, a/F exacto.
- [x] T4. **Regla 7 y cierre de la parte A**: kh, kv, cada valor por punto, a, b, d y r mueven el
  número; `docs/motor/`; el changelog, la versión 0.0.78, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.78). Lo encontrado: pasado el vértice de una envolvente
  curva las dos direcciones de una arista coinciden y su sistema es singular (el Newton de la arista
  arranca del retorno al plano); con b = 1 la recta sigue pasado el vértice y así la curva es
  Mohr-Coulomb en tensiones y tangentes (1e-14); la columna con E lineal converge con orden 2.
  Mutaciones, 5 de 5. Suite: 1970, 2 fallos que no eran del cambio de comportamiento: la clave de
  la rigidez guardada (`test_solver_elastic_kept`, el orden de la clave, corregido) y el test de
  reloj `test_case_005` (ambiental, verde solo).

## Parte B — v0.0.79: el modelo, el archivo, la traducción y la apertura

- [x] T5. **El modelo y el archivo 15** (D16): `Stage.kh`, `kv`; la ley `power_curve`;
  `Variation`; el contorno `tension_crack` y `TensionCrack`; reglas; `ogr_file` (lee la 14),
  `formato.md`, la huella, `edit.py`.
- [x] T6. **La traducción** (D2–D5, D13): `cracks.py`, `variations.py`; el sismo de cada fase; el
  agua de la grieta; los valores por punto; lo que se niega; `*_values` con el resultado.

  *Hecho cuando:* la grieta seca = un material con σt = 0 en la franja; la llena = la presión dada
  a mano; la variación con Δ = 0, los mismos bits; desde la cima del estrato = desde una cota en un
  estrato horizontal; el corte; el error de un valor negativo.
- [x] T7. **La apertura de Slip2D** (D20): el sismo con su signo, la grieta y su agua, la curva, los
  no drenados; lo que no viene, dicho.
- [x] T8. **Las operaciones y el informe** (D15, D16): los argumentos nuevos; el catálogo; el
  informe; el changelog, la versión 0.0.79, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.79). Lo encontrado: shapely no parte una región por una
  línea que acaba en su borde (la grieta de Slip2D se alarga un pelo para partir); la presión de la
  grieta sale de la malla (el terreno un pelo a cada lado de x) y coincide con la hidrostática a
  10⁻⁶. La suite: 1992; los fallos, el formato 15 en los tests de versiones y las tablas de reglas
  (al día) y el test de reloj `test_case_005`, que falla igual en la v0.0.78 (1.11 frente a 1.21
  s: el equipo, ambiental).

## Parte C — v0.0.80: la ventana

- [x] T9. **Los diálogos** (D17): kh y kv en las fases; la curva y las variaciones en el material;
  el contorno de grieta y su agua; la flecha del sismo; traducción; menús.
- [x] T10. **Cierre de la parte C**: la lista por componente de la guía; el changelog, la versión
  0.0.80, la suite entera.

  *Hecho el 2026-12-11* (CHANGELOG_v0.0.80). Suite: 1999, un fallo, el test de reloj
  `test_case_005` (ambiental, el mismo de las partes A y B).

## Parte D — v0.0.81: los casos y el cierre

- [x] T11. **052 y 053**: las mallas, los modelos, las medidas.
- [x] T12. **054 y 055**.
- [x] T13. **056** y las fichas con su «Seguimiento».
- [x] T14. **Cierre**: «Los RF, uno a uno» en `spec.md`; el plan de desarrollo; el changelog, la
  versión 0.0.81, la suite entera.

  *Hechas el 2026-12-11* (CHANGELOG_v0.0.81). 052 a −0.056 % (en la suite); 053 a +0.4 %; 055 dentro
  (cocientes −1.8 y −3.0 %); **054 (cz = 0 a +5.2 %, y colapsos falsos con la búsqueda lineal y con
  H/20) y 056 (−5.3 %, comparación) quedan como hallazgos para la propietaria**. Lo encontrado además:
  el Newton de la curva no aceptaba un residuo en su redondeo (corregido, test nuevo).

## Segunda vuelta — v0.0.82: D1–D22 y los casos 054 y 056

- [x] T15. **D1–D22 revisadas** con la documentación, la bibliografía y la red: la tabla de
  veredictos en `spec.md` («Segunda vuelta de D1–D22»).
- [x] T16. **056**: el mismo modelo por equilibrio límite en OGR Slip2D (llena, seca, sin grieta);
  la comparación pasa a 1.584 (D18).
- [x] T17. **054**: el mismo modelo por equilibrio límite; el terraplén con c = 0.1 kPa y la
  búsqueda lineal; la malla, H/10 frente a H/20.
- [x] T18. Las notas de D2 y D12 en la ayuda de los diálogos; el análisis y el prompt de RS2 en
  `Referencias/Analisis_spec020/`; el changelog, la versión 0.0.82, la suite entera.

  *Hechas el 2026-12-11* (CHANGELOG_v0.0.82). El borde de 054 a, aceptado por la propietaria el
  2026-12-12: la variante lleva su «aceptado» (hasta 5.5 %), que el banco y el test leen.

*Cerrada el 2026-12-12 por la propietaria*, con D1–D22 de la segunda vuelta y el borde de 054 a
aceptado.
