# 052 — Carga en faja sobre un suelo con E lineal en la profundidad (Gibson)

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-25` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Gibson (1967), deducido aquí: el asiento p/(2m) del semiespacio incompresible con G = m z; la capa del caso, por una serie de Fourier en x con un problema en z por modo resuelto aparte (`spec/completed/020-complementos-ssr/comprobaciones/gibson.py`) |
| Tipo de referencia | analítica (la serie de la capa, con su convergencia medida) |
| Tipo de análisis | deformación plana; elástico; E variable en cada punto de integración (spec 020, D12, D13) |

## Qué comprueba

La propiedad variable por punto (D12): E = E0 + α z evaluado en cada punto de integración, con la
profundidad desde una cota (la superficie, y = 0).

## Geometría, material, condiciones y carga

- La capa de la ficha, 7 m de ancho y 4 m de fondo; el lado izquierdo (x = 0), **eje de simetría**
  (la ficha no lo dice; con él la faja mide 2 m); x = 7, rodillos; la base, fija. La carga, 10 kPa
  vertical sobre 0 ≤ x ≤ 1 m. Sin peso.
- ν = 0.495, α = 299 kPa/m; **E0 = 29.9 kPa** (= α · 0.1 m), **no los 0.0001 de la ficha**: con E0 →
  0 y ν < 1/2 la compresibilidad de la capa más blanda da al asiento un término que crece como
  ln(1/E0) (`gibson.py`): con la ficha la capa asienta **54.96 mm** bajo la carga, no los 50 de
  Gibson (el límite ν = 1/2), y una malla solo ve hasta su primer punto de integración (por eso la
  referencia da 46.8 mm: un valor de su malla). Con E0 = 29.9 la serie converge y la malla puede
  resolver la superficie. **Hallazgo** (regla 6), anotado en la spec.

## Valor esperado y de dónde sale

El asiento de la superficie bajo la carga, de la serie de la capa (800 modos, 400 elementos en z;
entre 400 y 800 modos cambia menos de 0.03 %): **x = 0, 0.2, 0.4, 0.6, 0.8 m: 37.270, 37.122, 36.604,
35.464 y 32.740 mm**. El borde de la carga (x = 1) no se compara: la serie converge allí despacio.

## Tolerancias, escritas antes de medir

**1 %** en cada uno de esos puntos (nudos de la superficie; interpolación lineal entre nudos si no
caen en uno): el 1 % de los casos elásticos de la carga en faja (004, 006).

## Malla

Por su estudio (parte D): T6 graduados, finos cerca de la superficie bajo la carga.

## Resultado

**Medido (2026-12-11, T11)**: T6 de 0.1 m bajo la carga y 0.5 m lejos (1675): el asiento de x = 0 a 0.8 m a −0.056 % como mucho de la serie. En la suite.
