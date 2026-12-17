# 039 — Flujo radial hacia un pozo en un acuífero confinado

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-15` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Thiem (1906), la que la ficha cita de Davis y DeWiest (1966): `spec/completed/017-flujo-estacionario/comprobaciones/pozo_y_dique.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | axisimétrico; flujo estacionario saturado y confinado; una fase |

## Qué comprueba

El flujo en axisimetría con un caudal impuesto como infiltración en la pared del pozo, con la casilla
de cara de rezume desmarcada (spec 017, D2 y D3). **Espera a la axisimetría del solver del núcleo**
(`pedido_ogr_core_flujo.md`): hasta entonces el programa se niega a resolver el flujo en
axisimetría.

## Geometría, material, condiciones y fase

- Rectángulo de r = rw = 0.15 m a re = 40 m y de 5 m de alto (el espesor del acuífero, b).
- k = 0.002 m/s, isótropa.
- Altura total 16 m en r = re; infiltración q = −Q/(2π rw b) = −0.026526 m/s en la pared del pozo
  (sale agua), con Q = 0.125 m³/s; techo y muro sin condición (impermeables).

## Valor esperado y de dónde sale

h(r) = H − Q/(2πkb) ln(re/r), con Q/(2πkb) = 1.98944 m: 4.887 m en la pared, 8.661 m a 1 m y
13.242 m a 10 m (`esperado.json`). El caudal de una sección vertical, Q (total del anillo: el
programa da los caudales totales en axisimetría, D2).

## Tolerancias, escritas antes de medir

- **h(r), 0.5 %** para r ≥ 0.5 m; junto a la pared, lo que diga el estudio de malla.
- **El caudal, 1 %**.

## Malla y resultado

**T6 graduada**: cota 2 m y una ventana de 0.1 m hasta r = 2 m, 10 570 nudos
(`comprobaciones/estudio_039.txt`).

**Medido** (2026-12-08, con OGR Core 0.2.24, su árbol `0f679b1`, sin etiqueta todavía): la altura media
de la pared a **+0.15 %** de Thiem, h(r) para r ≥ 0.5 m a **0.037 %**, el caudal por r = 10 m a
**+0.64 %** de Q (tol. 0.5 % y 1 %). Con el núcleo fijado (0.2.23) el programa se niega a resolverlo,
con su motivo; cuando se fije la 0.2.24, el test lo mide.
