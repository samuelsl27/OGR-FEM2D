# 047 — Presa de tierra en estacionario y tras un desembalse: el SSR

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-67` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Huang y Jia (2009), FS de equilibrio límite y de SSR publicados (sin conseguir), a través del manual de la ficha |
| Tipo de referencia | comparación |
| Tipo de análisis | deformación plana; flujo estacionario y transitorio no saturado; Mohr-Coulomb; reducción de resistencia en cuatro estados |

## Qué comprueba

El SSR con las presiones de un instante del transitorio (spec 018, D11): el desembalse rápido como
fases con tiempo, y el factor en cada una. **Es una comparación**: la ficha no documenta la
permeabilidad, la retención, el almacenamiento, las condiciones del flujo ni la duración del
desembalse; se eligen aquí (T14) y se dicen.

## Geometría, material, condiciones y fases

- La presa de la ficha: H = 21.3 m, coronación 7.3 m, taludes de 18° (aguas arriba) y 23° (aguas
  abajo), cimiento de 7.3 m que sale 33.5 m a cada lado; el embalse a 17.1 m.
- c = 13.8 kPa, φ = 37°, γ = 18.2 kN/m³, E = 1e5 kPa, ν = 0.3; ψ = φ (como el 041, para que el SSR
  converja). **Elegido aquí** (la ficha no lo da): ks = 1e-5 m/s, k(ψ) y retención de van Genuchten
  con α = 1 1/m y n = 2, θs = 0.35, θr = 0.05, mv = 1e-4 1/kPa; sin χ.
- Flujo: altura total 24.4 m en el terreno y el paramento de aguas arriba bajo el embalse mientras
  está; después, presión nula en ese terreno y cara de rezume en el paramento; cara de rezume en el
  paramento seco, la coronación y el talud de aguas abajo; presión nula en el terreno de aguas abajo.
  El embalse, además, como carga normal γw (24.4 − y) mientras está. El desembalse, instantáneo.
- Estados: seco; estacionario con el embalse lleno; 90 h y 1500 h tras el desembalse instantáneo.

## Valor esperado y de dónde sale

Sin tolerancia. Al lado, los FS de Huang y Jia (equilibrio límite y SSR): 2.43 y 2.50 (seco), 1.70 y
1.78 (estacionario), 1.92 y 2.08 (90 h, aguas abajo), 2.03 (90 h, aguas arriba), 2.38 y 2.42 (1500
h, aguas abajo) y 2.80 (1500 h, aguas arriba).

## Malla y resultado

**T6 uniforme, h = 4 m** (1829 nudos), sin estudio: es una comparación (`comprobaciones/ssr_047.txt`;
con 3 m, más de 12 min por estado).

| Estado | Talud | OGR FEM2D | Huang y Jia, equilibrio límite | Huang y Jia, SSR |
|---|---|---|---|---|
| Seco | aguas abajo | 2.48 | 2.43 | 2.50 |
| Estacionario | aguas abajo | 1.73 | 1.70 | 1.78 |
| 90 h | aguas abajo | 1.80 | 1.92 | 2.08 |
| 90 h | aguas arriba | 2.01 | 2.03 | – |
| 1500 h | aguas abajo | 2.23 | 2.38 | 2.42 |
| 1500 h | aguas arriba | 2.61 | 2.80 | – |

Los dos estados sin transitorio quedan dentro del intervalo de las referencias; los transitorios, por
debajo (−6 a −14 %), con el mismo sentido: el factor sube del estacionario a las 90 h y a las 1500 h,
y aguas arriba por encima de aguas abajo. La diferencia depende de la permeabilidad y la retención,
que la ficha no da.
