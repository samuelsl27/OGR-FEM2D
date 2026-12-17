# 049 — Capa entre placas rígidas: Mandel

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-02` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Mandel (1953), no está en la carpeta: la solución se deduce aquí de las ecuaciones de Biot (Zienkiewicz y Taylor 2000, §19.3, con α = 1 y agua incompresible) con las hipótesis de Mandel, y se comprueba contra diferencias finitas en `spec/completed/019-no-drenado-y-consolidacion/comprobaciones/mandel.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; consolidación acoplada; placa rígida y lisa sobre una junta (spec 015) |

## Qué comprueba

El acoplamiento en dos dimensiones: la presión inicial q/2 (no uniforme en la deformación, sí en la
presión), el efecto de Mandel-Cryer (la presión del centro sube por encima de la inicial antes de
bajar), una junta en una fase acoplada (D13) y el contorno drenante lateral.

## Geometría, material, condiciones y fases

- Media capa por la simetría, 0 ≤ x ≤ a = 1.25 m, 1 m de espesor; x = 0, rodillos (u = 0) e
  impermeable; la base, rodillos (v = 0, la placa inferior lisa) e impermeable; x = a, libre y
  **drenante** (presión nula).
- E = 200 kPa, ν = 0.3, k = 1e-4 m/s, γw = 9.81: c = k (λ + 2G)/γw = 0.00274445 m²/s (la ficha,
  0.002744). Agua incompresible.
- **La placa**: una región elástica rígida encima (sin permeabilidad: no se acopla, D6), unida a la
  capa por una junta elástica con ks = 0 (lisa) y kn alto; su rigidez y kn, del estudio. **q = 1 kPa**
  sobre la placa (la ficha no lo da).
- Fase 1, estática y no drenada (la carga instantánea); después, fases de consolidación hasta los
  tiempos de la ficha (Tv = c t/(3 a²) = 1e-4 … 1, es decir t = Tv · 1707.99 s) y los del
  estudio.

## Valor esperado y de dónde sale

p/q en el centro (x = 0, a media altura) frente al tiempo, y a lo largo de la línea media en los
tiempos de la ficha: la serie de `mandel.py` (p(x, 0⁺) = q/2).

## Tolerancias, escritas antes de medir

- **1 % de q** en p en el centro en cada tiempo y a lo largo de la línea media en los de la ficha.

## Malla, paso y resultado

**T6 uniformes de 0.05 m y 20 pasos por fase**; la placa, E = 10⁸ kPa y 0.5 m, sobre una junta de
kn = 10⁶ kPa/m y ks = 0 (`comprobaciones/estudios_048_051.txt`). Con una placa de 10¹⁰ kPa el residuo
no bajaba de 4·10⁻⁷: la rigidez 5·10⁷ veces la del suelo lo deja en el redondeo.

**Medido** (2026-12-11): p/q a **0.44 %** de q en el centro como mucho (en Tv = 0.3) y a **0.25 %** en
la línea media; el instante, q/2; el efecto de Mandel-Cryer (0.53 q en el centro en Tv = 0.01).
