# 097 — El factor de seguridad de un bloque que se levanta: la cohesión, solo donde hay contacto

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (spec 053, D14: ningún caso abría una junta) |
| Fuente científica | USACE, EM 1110-2-2100 (2005), §5-2.c y ec. 5-3, pág. 5-2: en una base que se levanta, la cohesión solo cuenta en la longitud comprimida. `spec/completed/053-junta-que-se-abre/comprobaciones/bloque_a_mano.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; bloque elástico casi rígido; junta Mohr-Coulomb; reducción de resistencia de la junta |

> **Escrito antes de medir el programa** (spec 053, T2, 2026-12-31). El prototipo de la evaluación ya había dado valores
> de este bloque con otra implementación; están en la spec y la tolerancia no sale de ellos.

## Qué comprueba

Que la parte levantada de la base no resiste. Si conservara su cohesión, el factor sería el de toda la base (la última
columna), hasta un 34 % más alto: del lado inseguro.

## Geometría, materiales, contorno y fases

- Un bloque de **4 m de base y 2 m de alto** sobre una junta horizontal de lado a lado, con extremos abiertos. Es casi
  rígido: elástico, E = 5·10⁸ kPa, ν = 0.2, sin peso. Debajo, un metro de lo mismo con todos sus nudos fijos.
- La junta: k_n = k_s = 10⁶ kPa/m, Mohr-Coulomb, φ = 30°, ψ = 0; **c = 50 kPa**, σ_t = 0, reducida en el SSR.
- En la cara de arriba, presión y corte uniformes: **N = 400 kN/m** y el empuje **H**. En la base, M = 2H y e = M/N.
- Una fase, con **H = 120, 180, 240 y 280 kN/m**, y la reducción de resistencia (tolerancia de la búsqueda, 0.01).

## Valor esperado y de dónde sale

F = (c L + N tan φ)/H, con L = 3 (B/2 − e) cuando e pasa de B/6 (H > 133.3 kN/m) y toda la base si no.

| H (kN/m) | L (m) | F a mano | Tolerancia | F de un bloque rígido sobre los 41 pares | F con c en toda la base |
|---:|---:|---:|---:|---:|---:|
| 120 | 4.00 | **3.5912** | ±0.0100 | 3.5912 | 3.5912 |
| 180 | 3.30 | **2.1997** | ±0.0378 | 2.2182 | 2.3941 |
| 240 | 2.40 | **1.4623** | ±0.0308 | 1.4692 | 1.7956 |
| 280 | 1.80 | **1.1462** | ±0.0279 | 1.1522 | 1.5391 |

## Tolerancias, escritas antes de medir

**c s/H + 0.01**, con s = 0.1 m: lo que cambia F cuando la longitud comprimida cambia la separación entre pares, más la
tolerancia de la búsqueda. Con H = 120 la base no se levanta y queda **0.01**. La penúltima columna sale de
`bloque_en_pares.py`, sin el programa: es lo que la malla permite esperar, y no el valor esperado del caso.

## Malla

`tests/_jointed.blocks`, T6, 20 elementos en la base (**41 pares, a s = 0.1 m**), dos filas abajo y seis arriba.

## Seguimiento

- [x] Medido (spec 053, T9, 2026-12-31, v0.0.196): **cumple**. F = 3.586, 2.211, 1.469 y 1.148 (a mano, 3.591, 2.200,
  1.462 y 1.146). Con la ley de la v0.0.192 salían 3.586, 2.391, 1.789 y 1.539: la cohesión, en toda la base.
  Lo mide `tests/test_cases_095_098_v0196.py`.
