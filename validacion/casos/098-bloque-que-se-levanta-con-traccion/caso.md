# 098 — Un bloque que se levanta de una junta con resistencia a tracción

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (spec 053, D14: ningún caso abría una junta) |
| Fuente científica | Equilibrio de un bloque rígido con presión lineal y una junta que se rompe a σ_t y deja de tirar; deducción propia, comprobada por otro camino (muelles que se rompen): `spec/completed/053-junta-que-se-abre/comprobaciones/bloque_a_mano.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; bloque elástico casi rígido; junta Mohr-Coulomb con σ_t > 0; dos fases |

> **Escrito antes de medir el programa** (spec 053, T2, 2026-12-31). El prototipo de la evaluación ya había dado valores
> de este bloque con otra implementación; están en la spec y la tolerancia no sale de ellos.

## Qué comprueba

Que al llegar a σ_t la junta se abre y su tracción cae a cero (spec 053, D4). Si siguiera tirando con σ_t mientras se
separa, el bloque tocaría en más longitud.

## Geometría, materiales, contorno y fases

- Un bloque de **4 m de base y 2 m de alto** sobre una junta horizontal de lado a lado, con extremos abiertos. Es casi
  rígido: elástico, E = 5·10⁸ kPa, ν = 0.2, sin peso. Debajo, un metro de lo mismo con todos sus nudos fijos.
- La junta: k_n = k_s = 10⁶ kPa/m, Mohr-Coulomb, φ = 30°, ψ = 0; c = 50 kPa, **σ_t = 20 y 50 kPa**.
- En la cara de arriba, presión y corte uniformes: **N = 400 kN/m** y el empuje **H**. En la base, M = 2H y e = M/N.
- Dos fases, con la carga total: **H = 0 y 240 kN/m**.

## Valor esperado y de dónde sale

La punta de la grieta está a σ_t y más allá no hay tracción. Con p en el borde comprimido, el equilibrio de fuerzas da
p = 2N/L + σ_t, y el de momentos, **L − σ_t L²/(2N) = 3 (B/2 − e)**, de la que se toma la raíz menor.

| σ_t (kPa) | L sin abrir (m) | Tolerancia | En los 41 pares (m) | Compresión máxima (kPa) | Tolerancia | En los 41 pares (kPa) |
|---:|---:|---:|---:|---:|---:|---:|
| 20 | **2.564** | ±0.1 | 2.55 | **331.96** | ±12.17 | 332.00 |
| 50 | **2.940** | ±0.1 | 2.95 | **322.08** | ±9.25 | 321.24 |

## Tolerancias, escritas antes de medir

Las del 096: **la separación entre pares, 0.1 m**, en la longitud, y 2 N s/L² en la compresión máxima. Las columnas «en
los 41 pares» son de un bloque rígido, sin el programa (`bloque_en_pares.py`), y no son el valor esperado.

## Malla

`tests/_jointed.blocks`, T6, 20 elementos en la base (**41 pares, a s = 0.1 m**), dos filas abajo y seis arriba.

## Seguimiento

- [x] Medido (spec 053, T9, 2026-12-31, v0.0.196): **cumple**. 2.55 m y 332.3 kPa con σ_t = 20; 2.95 m y 321.6 kPa con
  σ_t = 50. Con la ley de la v0.0.192, que seguía tirando con σ_t abierta, 300.3 y 283.6 kPa.
  Lo mide `tests/test_cases_095_098_v0196.py`.
