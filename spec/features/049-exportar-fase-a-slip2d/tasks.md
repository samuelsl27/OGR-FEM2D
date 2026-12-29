# Tareas — Spec 049, exportar una fase al `.ogr` de OGR Slip2D

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` y el plan de `plan.md`, sin el OK de la
> propietaria. **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones de las partes
> y lo que T1 mira del núcleo.

Pequeñas y verificables, ordenadas por dependencia. Al terminar cada parte:
- este archivo y el changelog de su parte, al día;
- la suite entera en verde (`QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8`);
- el commit en `main`, sin push hasta que la propietaria lo pida.

Cada test lleva su cabecera y tiene dientes.

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*: las versiones se numeran al abrir la spec, a
partir de la que tenga `main` ese día (v0.0.N, v0.0.N+1); el 2026-12-29, `main` está en la v0.0.182.

## Antes de programar

- [ ] T0. **El OK de la propietaria** a las decisiones (D1–D14) y a las dudas abiertas (D5, D7, D8).
- [ ] T1. **El prototipo, sin tocar el programa**: un script en `comprobaciones/` que construye a mano un
  `Project` del núcleo con el caso 019 y lo guarda.
  - Abrirlo con `open_slip2d` y en OGR Slip2D (a mano o con su MCP): ¿lo abre?, ¿da Bishop 1.380?
  - Medir el TPS del núcleo con 500, 2000 y 5000 puntos (D7).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: qué núcleo fija cada programa ese día
    (los dos, `ogr-core` v0.2.36 el 2026-12-29) y lo que se marcó «a revisar al abrir» en la spec: si el `Project`
    de esa versión tiene algo que la exportación o la apertura deban tratar.
  - Si algo no sale como dicen la spec o el plan, se para y se reporta (regla 6).
- [ ] T2. Añadir a `spec/pedidos/nota-ogr-slip2d-2026-12-17.md` lo de D12, con lo que haya dado T1 (sin
  enviar).

## Parte A — v0.0.N: exportar una fase

- [ ] T3. `export_slip2d.py`: la geometría de la fase, con las excavaciones y los huecos (D4), con sus tests.
- [ ] T4. Los materiales y su resistencia (D5), con un test por ley.
- [ ] T5. Las cargas, el sismo, las grietas y los bulones (D6), con sus tests.
- [ ] T6. El agua: las superficies y la rejilla de presiones (D7), con el test hidrostático.
- [ ] T7. El informe y sus textos (RF-5), con el test que recorre todos los tipos de objeto.
- [ ] T8. La ida y vuelta del caso 019 (D11).
- [ ] T9. La operación de la API, la herramienta del MCP, el menú y el diálogo (D10), con su traducción y su
  ayuda.
- [ ] T10. Changelog; suite; commit.

## Parte B — v0.0.N+1: los soportes al abrir

- [ ] T11. Los soportes de Slip2D con equivalente, como bulones y geosintéticos (D8), con sus valores por
  defecto en el informe.
- [ ] T12. Changelog; suite; commit.

## El cierre

- [ ] T13. El caso 019 exportado, calculado en OGR Slip2D por Bishop (fuera de la suite); la cifra al
  changelog.
- [ ] T14. `docs/modelo/` (la exportación); `spec/pendientes.md` con las 2 entradas marcadas y lo que quede;
  los criterios de finalización; changelog; suite; commit.
