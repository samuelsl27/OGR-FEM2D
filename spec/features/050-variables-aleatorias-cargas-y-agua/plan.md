# Plan — Spec 050, cargas y nivel de agua como variables aleatorias

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` aún sin el OK de la propietaria. El qué y el
> porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos.

## Enfoque

La maquinaria de la 027 no cambia: el plan de muestras, el pool de procesos, los acumuladores y lo que se guarda.
Lo nuevo son tres objetos en `VARIABLE_TARGETS` (`load`, `water`, `flow`), lo que `offered` ofrece de ellos y lo
que `with_values` cambia en el modelo de cada muestra. Para eso, las cargas y las condiciones de flujo ganan un
id (D4).

## Formulación

- **El desplazamiento de una superficie** (D2): cada vértice (x, y) pasa a (x, y + Δh). Una superficie con x
  estrictamente monótona lo sigue siendo. Lo demás (la presión, el peso saturado, el agua embalsada, la tensión
  de campo de la superficie real) lo hacen las reglas de siempre con la superficie nueva.
- **El desplazamiento de una altura total** (D3): cada valor de la condición en cada fase, h → h + Δh.
- **Las cargas** (D4): el valor de la muestra sustituye a `start_value`, `end_value` o `magnitude`; el total de
  la fase sigue siendo factor × valor (004, D10; regla 10).
- **La media y la desviación** son las de la 027 (D8: la de la población en las estimas puntuales, la de la
  muestra con n − 1 en Monte Carlo y el hipercubo). Con media 0, el coeficiente de variación no tiene valor
  (027, D7, «sin valor donde μ = 0»).
- **Las soluciones cerradas del caso** (D8), evaluadas en cada muestra:
  - (A) Michell (1902), en Timoshenko y Goodier (1951), §34, ec. (f): σ_1 = (q/π)(α + sin α) en el (x, z) de
    cada punto, la que ya compara el caso 004 (`esperado.json`);
  - (B) σ_v = Σ γ_i e_i sobre el punto (con el peso saturado bajo el nivel), u = γ_w (h − y), σ′_v = σ_v − u.
    **La forma exacta del modelo de la columna se escribe en T1** (dónde cambia el peso de seco a saturado, K,
    las condiciones), antes de medir;
  - (C) la de la presa del caso 038 (`spec/completed/017-…/comprobaciones/presa_confinada.py`), con la altura
    de aguas arriba de la muestra.

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `ogr_fem2d/model/model.py` | `VARIABLE_TARGETS` con `load`, `water`, `flow`; `id` en `DistributedLoad`, `PointLoad` y `FlowCondition`; sus reglas | RF-1, RF-2, RF-5 |
| `ogr_fem2d/model/ogr_file.py` | la versión (hoy 34) sube; los ids al leer las de antes | RF-5 |
| `ogr_fem2d/model/statistics.py` | `offered`, `value_of`, `variable_problems` (la media 0 y las distribuciones solo positivas), `with_values` | RF-1 a RF-4 |
| `ogr_fem2d/model/edit.py`, `model/loads.py`, `model/flow.py` | crear cargas y condiciones con id; borrar una carga borra su variable | RF-5 |
| `ogr_fem2d/gui/dialogs/statistics.py`, `gui/i18n/` | los objetos nuevos en el diálogo | — |
| `ogr_fem2d/api/ops/statistics.py`, `ogr_fem2d/mcp/` | los mismos en la API | — |
| `ogr_fem2d/report/` | el nombre de la variable con su objeto | — |
| `validacion/casos/<nuevo>/` | el caso de D8 | — |

## Estrategia de pruebas

- **Por objeto**: `with_values` aplica Δh a la superficie y a la altura, y el valor a la carga, sin tocar el
  modelo del usuario (027, RF-6).
- **Las reglas**: una lognormal con media 0 se niega; una superficie que nadie usa no se ofrece; una carga
  borrada deja su variable inválida con su porqué.
- **El archivo**: un modelo de la versión 34 se lee con ids nuevos, estables al guardar y volver a abrir.
- **Regla 7**: la desviación de Δh mueve la desviación de u en un punto; la de una carga, la de una tensión.
- **El caso** de D8, en el banco.

## Riesgos

- **Dar id a las cargas y a los flujos** toca todo lo que los crea, los copia o los borra (la ventana, la API, la
  apertura de Slip2D, el DXF). Un `grep` de `DistributedLoad(`, `PointLoad(` y `FlowCondition(` en T1 da la
  lista.
- **Un Δh grande** puede cruzar la superficie del terreno o dejar un material sin agua; la muestra se resuelve
  con las reglas del modelo, y si no las cumple, sale de la estadística con su porqué (027, D6). Lo cuenta el
  resultado.
- **La tensión de campo de la superficie real** depende del nivel de la primera fase (010, D6): con Δh, cambia
  también el estado inicial. Es lo correcto (el nivel incierto lo es desde el principio), y se dice en la ayuda.
- **El caso (B)** pide puntos por debajo del nivel más bajo de todas las muestras: con Monte Carlo, ese nivel
  depende de la semilla. Se fijan los límites de la variable (027, mínimo y máximo) y los puntos por debajo del
  límite inferior.
