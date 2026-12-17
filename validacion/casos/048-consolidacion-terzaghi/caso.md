# 048 — Consolidación unidimensional de una capa: Terzaghi

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-01` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Terzaghi (1923), la serie de la ficha, deducida otra vez de las ecuaciones de Biot (Zienkiewicz y Taylor 2000, §19.3, con α = 1) y comprobada contra diferencias finitas en `spec/completed/019-no-drenado-y-consolidacion/comprobaciones/terzaghi.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; consolidación acoplada (spec 019); una fase estática no drenada y fases de consolidación |

## Qué comprueba

El acoplamiento de Biot de la spec 019 (D2–D8): el no drenado como paso de tiempo nulo (la carga
instantánea deja p = q en toda la columna, agua incompresible), la disipación con el esquema θ, las
fases de consolidación con su tiempo y el contorno drenante de una condición de presión nula.

## Geometría, material, condiciones y fases

- Columna de 10 m de alto y **1 m de ancho** (la ficha no da la anchura; su figura sugiere ≈ 1:10).
- E = 200 kPa, ν = 0.3 (elástico: la ficha da c y φ sin decir si se usan; con la carga de 1 kPa no
  importan), k = 0.01 m/s, γw = 9.81 (el control de la ficha): Eoed = 269.23 kPa, cv = 0.274445 m²/s
  (la ficha, 0.2744), t = Tv · 364.371 s. **Agua incompresible** (D7, el defecto).
- Rodillos en los dos lados y en la base; la base y los lados, impermeables; la cara superior,
  drenante (una condición de presión nula, D8). Sin peso propio ni presión de agua previa.
- **q0 = 1 kPa** (la ficha no lo da). **La carga instantánea** en lugar de la rampa de Tv0 = 1e-4:
  la fase 1 es estática y el material no drenado (D6): p = q en toda la columna, la condición inicial
  de la serie. Después, fases de consolidación hasta Tv = 1e-4, 1e-3, 1e-2, 1e-1 y 1 (y las que el
  estudio del paso añada).

## Valor esperado y de dónde sale

p/q en el eje y U = s/s∞ con s el asiento de la cara superior y s∞ = q H/Eoed = 0.037143 m
(con agua incompresible la carga instantánea no asienta). La serie, en `esperado.json`.

## Tolerancias, escritas antes de medir

- **1 % de q** en p a lo largo del eje, en cada Tv;
- **0.01 en U** (absoluto) en cada Tv.

## Malla, paso y resultado

**T6 graduados con ventanas del mallador: 0.05 m en el metro superior, 0.2 m hasta 4 m, 0.5 m el
resto** (5537 nudos), **40 pasos por fase** (`comprobaciones/estudios_048_051.txt`). El error de
Tv = 1e-4 es de la malla (la capa que disipa mide 0.2 m); el de Tv = 1, del paso uniforme de la fase
de 0.1 a 1 (Euler implícito).

**Medido** (2026-12-11): p/q a **0.34, 0.27, 0.28, 0.27 y 0.67 %** de q en Tv = 1e-4 … 1; U a 0.0042
como mucho; el instante, p = q a 6·10⁻¹⁰.
