# Tareas — Spec 041, agua, consolidación y térmico

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D19 de `spec.md` y el plan de `plan.md`. Se
> ajustan al OK de la propietaria.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: versiones v0.0.N…, núcleo v0.2.36 y lo
> de N5, N6 y N12 en T1, T22 y T24.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a D1–D16 y su respuesta a las tres dudas (I-60, 018-08, 029-04).
- [ ] T1. **Leer y medir, sin tocar el programa** (scripts en `comprobaciones/`):
  - el 022, el 023 y el 047 con el embalse exacto (D2), con la carga parcheada en memoria: cuánto se mueven;
  - Z&T (19.77) y (19.79) para S ∂pₛ/∂t (D8), y cómo entra hoy el cambio de pₛ en `engine/analysis.py`;
    `grep` de los casos y tests con Kw finito y pₛ que cambia;
  - qué estado inicial hace que el exceso impuesto sea Terzaghi con p₀ uniforme (D6). Si no hay uno limpio, se
    propone cerrar 019-07 entera;
  - DA11, §2: unidades de ψ y de T, signos y g (D10);
  - que el almacenamiento por elemento del núcleo (llegó en la v0.2.26; FEM2D fija hoy la v0.2.36) lo admite la
    llamada de `model/flow` (D5), y que `water_level_at` sigue con sus dos modos en la v0.2.36 (D3);
  - *completado con la reproducción terminada (2026-12-29, sin aprobar)*: «Lo que hay hoy en el código» es de la
    v0.0.178; se vuelve a mirar en la versión de `main` del día, también lo que la spec cita con archivo y línea
    en «Lo que bloquea al traductor en el agua»;
  - qué leyes tienen E y ν constantes (D5);
  - ~~si entra D19: la temperatura de un nudo con convección frente al tamaño de la malla~~ (D19 no entra:
    decidido el 2026-12-29).
  - Si algo no sale como dicen las decisiones, se para y se reporta (regla 6).

## Parte A — v0.0.N: el agua en el modelo

- [ ] T2. «Anillo entero» en el balance, las secciones, el caudal en un vértice y el agua almacenada: ventana,
  informe y API (D4), y en las líneas del calor; con su traducción. Test: el texto cambia con el tipo de análisis.
- [ ] T3. Los dos modos nuevos del agua de la grieta, con la superficie nombrada y la negativa si no cubre (D3).
  Tests: la identidad con «bajo una cota» bit a bit; p = γw (y_nf(x) − y) con un nivel inclinado; la negativa.
- [ ] T4. La apertura de un `.ogr` con esos modos (020, D20), con su test.
- [ ] T5. El embalse exacto en el motor: `EdgeLoad` con la presión hidrostática, `edge_forces` y
  `_cut_edge_forces` (D2). Test: la resultante ½ γw d² y su punto, en un lado recto y en uno curvo.
- [ ] T6. `_ponded` con la presión hidrostática. Test de la identidad «sumergido = seco con γ′» con el nivel que
  corta lados.
- [ ] T7. Los casos 022, 023 y 047 medidos con T5–T6. Si alguno sale de su tolerancia, se para y se reporta.
- [ ] T8. El changelog; la suite; el commit.

## Parte B — v0.0.N+1: la consolidación

- [ ] T9. El origen de mv («dado» o «de la elasticidad») en `Hydraulic`, `core_properties` con Ss = γw (1/Eoed +
  n/Kw) y la negativa sin E constante (D5). Tests: Ss frente a la fórmula; la negativa; la regla 7.
- [ ] T10. El caso CON-07 contra Terzaghi (`caso.md` y `esperado.json` escritos antes de medir; malla fijada,
  regla 9) y la identidad «desacoplado en 1D = acoplado del 048».
- [ ] T11. U por fase (D7): resultados, interpretación, historia e informe, con su traducción. Test con el 048
  frente a `terzaghi.degree`, con la tolerancia escrita antes de medir.
- [ ] T12. S ∂pₛ/∂t (D8). Tests: bit a bit con S = 0; la identidad de T1 con Kw finito.
- [ ] T13. El exceso inicial (D6), solo si T1 dio su definición. Test: Terzaghi con p₀ uniforme = la carga
  instantánea del 048.
- [ ] T14. La ventana y el informe de B (D12); `docs/motor/consolidacion.md` y `flujo.md`; el changelog; la
  suite; el commit.

## Parte C — v0.0.N+2: el térmico

- [ ] T15. La temperatura con dos valores en un tramo (D9), en el modelo, `stage_conditions` y el diálogo. Tests:
  el campo lineal exacto (la parcela) y la regla 7.
- [ ] T16. θ «del flujo» (D10, 034-05). Tests: la columna saturada igual a θ = θs dado, bit a bit; la regla 7; la
  negativa sin flujo.
- [ ] T17. La curva «desde la retención» (D10, 034-04), con su pendiente. Tests: la identidad con las ecs. 17 y 19
  punto a punto; T* con ψ_w0 = 0; la pendiente frente a la diferencia finita.
- [ ] T18. El diálogo del agua que se hiela y el informe; `docs/motor/termico.md`; el changelog; la suite; el
  commit.

## Parte D — v0.0.N+3: los casos y el cierre

- [ ] T19. El archivo en la versión 35 (D13): leer la 34, la huella, las ediciones y las operaciones de la API y el
  MCP con los campos nuevos.
- [ ] T20. `pendientes.md`: las 11 entradas marcadas; 019-07, con lo que no se hizo cerrado y su porqué.
- [ ] T21. Los criterios de finalización; el changelog; la suite; el commit.

## Parte E — v0.0.N+4, solo si entran las dudas

- [ ] T22. I-60 (D17): un material sin retención en un transitorio con θr = θs, y el aviso si se desatura. Test:
  el 043 sin retención igual que con ella, bit a bit.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: GW-17 frente al programa de referencia
    solo a igual factor de tiempo (su modelo lleva k = 4,9·10⁻⁵, no la del manual: D17, N5). Lo que destraba en el
    traductor no es criterio de esta tarea (D17).
- [ ] T23. 018-08 (D18): el campo inicial desde un nivel freático. Test: un transitorio sin cambios en las
  condiciones, hidrostático, se queda en h = constante.
- [ ] T24. EJ-THM-01 con los 47 tubos dibujados como huecos y la convección en su contorno (D19, decidido el
  2026-12-29: 029-04 sigue cerrada). Va como comparación, no como validación: Yan et al. (2019) no está en la
  bibliografía.
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: si entra, EJ-THM-01 se vuelve a medir
    en la clave y en el lateral (y = 1 m) frente a lo de N6 (D19), como comparación; el lateral, sin investigar
    hasta hoy, se mira antes de dar una causa.
- [ ] T25. Las entradas nuevas en `pendientes.md`; el changelog; la suite; el commit.
