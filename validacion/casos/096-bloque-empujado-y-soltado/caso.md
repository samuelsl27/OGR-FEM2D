# 096 — Un bloque que se empuja, se suelta y se empuja al revés

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna (spec 053, D14: ningún caso abría una junta) |
| Fuente científica | Contacto sin tracción de un bloque rígido, por equilibrio, con presión lineal: la longitud comprimida es 3 (B/2 − e), como en USACE, EM 1110-2-2100 (2005), §5-2.c. `spec/completed/053-junta-que-se-abre/comprobaciones/bloque_a_mano.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; bloque elástico casi rígido; junta Mohr-Coulomb; cinco fases |

> **Escrito antes de medir el programa** (spec 053, T2, 2026-12-31). El prototipo de la evaluación ya había dado valores
> de este bloque con otra implementación; están en la spec y la tolerancia no sale de ellos.

## Qué comprueba

Que la junta que se levanta vuelve a su sitio al descargar. Si la abertura se tomara por permanente, el bloque quedaría
inclinado al soltarlo, con la base a compresión donde no toca.

## Geometría, materiales, contorno y fases

- Un bloque de **4 m de base y 2 m de alto** sobre una junta horizontal de lado a lado, con extremos abiertos. Es casi
  rígido: elástico, E = 5·10⁸ kPa, ν = 0.2, sin peso. Debajo, un metro de lo mismo con todos sus nudos fijos.
- La junta: k_n = k_s = 10⁶ kPa/m, Mohr-Coulomb, φ = 30°, ψ = 0; c = 200 kPa, para que no deslice; σ_t = 0.
- En la cara de arriba, presión y corte uniformes: **N = 400 kN/m** y el empuje **H**. En la base, M = 2H y e = M/N.
- Cinco fases, con la carga total: **H = 0, 240, 0, −240 y 0 kN/m**.

## Valor esperado y de dónde sale

| Fase | H (kN/m) | Longitud comprimida (m) | Compresión máxima (kPa) |
|---:|---:|---:|---:|
| 1, 3 y 5 | 0 | 4 (toda) | 100, uniforme |
| 2 | 240 | **2.400**, contra el lado hacia el que se empuja | **333.33** |
| 4 | −240 | 2.400, contra el otro | 333.33 |

Con el empuje, el bloque gira p/(k_n L) = 1.3889e-04 rad; al soltarlo, el giro vuelve a 0.

## Tolerancias, escritas antes de medir

- **Longitud comprimida: ±0.1 m**, la separación entre pares. Se toma del borde al punto medio entre el último par
  cerrado y el primero abierto.
- **Compresión máxima: ±13.9 kPa** (4.2 %), lo que cambia 2N/L cuando L cambia esa separación.
- **Al soltar: ±1 kPa en todos los pares** (1 % de N/B), y el giro, a menos del 1 % del que tuvo. Un bloque rígido volvería
  a 100 exacto. Este es elástico, y el corte que queda preso entre los pares que se abrieron y los que no, con resultante
  nula, lo deforma un poco: del orden de k_n B/E por H/L = 0.8 kPa.

Un bloque rígido sobre los mismos 41 pares, sin el programa (`bloque_en_pares.py`), da 2.45 m y 333.3 kPa.

## Malla

`tests/_jointed.blocks`, T6, 20 elementos en la base (**41 pares, a s = 0.1 m**), dos filas abajo y seis arriba.

## Seguimiento

- [x] Medido (spec 053, T9, 2026-12-31, v0.0.196): **cumple**. Empujado, 2.45 m comprimidos y 333.6 y 333.7 kPa, con un
  giro de 1.3898·10⁻⁴ y −1.3895·10⁻⁴ rad. Al soltarlo, toda la base comprimida, con 100.28 y 100.37 kPa como máximo y un
  giro de −9·10⁻⁹ rad. Con la ley de la v0.0.192 quedaba inclinado 4.9·10⁻⁵ rad y con 180.2 kPa en el borde.
  Lo mide `tests/test_cases_095_098_v0196.py`.
