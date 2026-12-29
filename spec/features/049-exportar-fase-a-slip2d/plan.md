# Plan — Spec 049, exportar una fase al `.ogr` de OGR Slip2D

> **Borrador del 2026-12-17**, completado con la reproducción terminada (2026-12-29, sin aprobar) en el riesgo del
> núcleo. Con las decisiones de `spec.md` aún sin el OK de la propietaria. El qué y el porqué, en la spec; aquí,
> el cómo: los módulos, el orden y los riesgos.

## Enfoque

Un módulo nuevo, `model/export_slip2d.py`, que es el espejo de `model/import_slip2d.py`: recibe el modelo, la
fase y (si hace falta) el archivo de resultados, construye un `ogr_core.project.Project` en memoria y lo guarda
con `Project.save`. Devuelve el mismo `Report` que la apertura (`brought`, `not_brought`, los valores puestos),
con sus textos en `model/import_messages.py` o en uno hermano. Sin fórmulas: los convenios son los de la
apertura, invertidos.

## Formulación (los convenios)

- **Las cargas** (004, D6, y la apertura): la normal de FEM2D empuja hacia el terreno; donde la de Slip2D
  apunta hacia fuera, cambia de signo. Una carga con ángulo, de vuelta a la orientación de Slip2D. El valor, el
  total de la fase (factor × valor, regla 10).
- **El sismo** (020, D5 y D20): kh positivo hacia +x en FEM2D. Slip2D lleva la magnitud y el sentido de la
  rotura: kh < 0 → de derecha a izquierda, kh > 0 → de izquierda a derecha; kv con el signo cambiado (Slip2D
  lo da positivo hacia abajo).
- **Las regiones de la fase** (D4): con Shapely (ya dependencia), la unión de las regiones no excavadas en la
  fase; su borde exterior es el contorno `EXTERNAL`; cada agujero, una región con el material del hueco; los
  bordes entre materiales distintos, contornos `MATERIAL`. Se reusa lo que ya hace la apertura al revés
  (`_geometry`, `_ring`) donde se pueda.
- **La rejilla de presiones** (D7): de `results/store.py`, la presión de los nudos de esquina en la fase k (la
  magnitud de presión que ya se dibuja), con el convenio de presión positiva de Slip2D; `GridValueType
  .PORE_PRESSURE` y el interpolador `tps`.

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `ogr_fem2d/model/export_slip2d.py` | nuevo: la conversión y el informe | RF-1 a RF-5 |
| `ogr_fem2d/model/import_slip2d.py` | los soportes al abrir (D8) | RF-6 |
| `ogr_fem2d/model/import_messages.py` | los textos del informe, con `tr()` | RF-3, RF-5 |
| `ogr_fem2d/api/ops/project.py` | la operación de exportar | RF-1 |
| `ogr_fem2d/mcp/` | la herramienta que la llama | RF-1 |
| `ogr_fem2d/gui/main_window.py`, `gui/menus.py`, `gui/dialogs/` | «File > Export > OGR Slip2D Model…» y su diálogo (la fase) | RF-1 |
| `ogr_fem2d/gui/i18n/`, `gui/help/entries.py` | traducción y ayuda | — |
| `tests/` | la ida y vuelta; cada regla de D4 a D8 | todos |

## Estrategia de pruebas

- **La ida y vuelta** (D11): exportar → `open_slip2d` → comparar, con el caso 019 y con un modelo de tests con
  una excavación de superficie, un túnel, una carga, sismo, una grieta, un bulón y agua.
- **Cada regla**, un test: la excavación que toca el exterior; el hueco; cada ley de D5; el sismo con los dos
  signos; la carga normal; la rejilla de una fase hidrostática, contra γ_w (h − y) por el interpolador del
  núcleo.
- **Regla 7**: elegir otra fase cambia el archivo (otra excavación, otra carga).
- **Fuera de la suite**: el 019 exportado en Slip2D, con Bishop, frente a 1.380; la cifra al changelog.

## Riesgos

- **Que el `Project` del núcleo que fija FEM2D no pueda guardar algo** que Slip2D, con el suyo, espera, o al revés.
  El pedido de D12 lo pregunta; T1 abre en Slip2D un `.ogr` escrito aquí. *Completado con la reproducción terminada
  (2026-12-29, sin aprobar)*: hoy los dos fijan `ogr-core` v0.2.36 (antes decía v0.2.26 aquí y v0.2.30 en Slip2D),
  así que el riesgo queda en que, al abrir la spec, fijen versiones distintas; T1 lo mira en los dos `pyproject.toml`.
- **El TPS con miles de puntos** (D7) puede ser lento o mal condicionado en Slip2D. T1 mide el tamaño razonable.
- **La geometría de la unión** (D4) puede dejar vértices muy próximos o tramos degenerados que el núcleo
  rechace al resolver las regiones. Se limpian con la tolerancia de la apertura (`_key`, `snap`).
- **Lo que el informe no diga** sería una pérdida en silencio. Cada objeto del modelo que no va se cuenta en el
  informe; un test recorre todos los tipos de objeto del modelo.
