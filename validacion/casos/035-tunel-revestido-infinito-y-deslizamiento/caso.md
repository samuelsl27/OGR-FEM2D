# 035 — El túnel revestido con el contorno exterior infinito, adherido y con deslizamiento total

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-STR-07` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Schwartz y Einstein (1980), vol. 1, §2.4, ecs. (2.3a–f) (deslizamiento total) y (2.4a–h) (sin deslizamiento): `spec/completed/016-interfaz-estructural-y-contornos-infinitos/comprobaciones/einstein_schwartz_deslizamiento.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; dos fases; contorno exterior infinito; interfaz estructural |

## Qué comprueba

El caso 025 con el contorno a 5a e infinito (spec 016, D1–D3), y **la interfaz estructural**
(D4) con una junta lisa entre el revestimiento y el terreno: el deslizamiento total de la fuente.

## Geometría, materiales, contorno y fases

- Cuarto de corona, a = 2.5 m y b = 12.5 m (5a; la ficha lee ≈ 12.5 m en su figura), rodillos en
  los ejes, el arco exterior infinito con el polo en el centro.
- Terreno elástico, E = 6000 MPa, ν = 0.2; revestimiento Euler-Bernoulli, E = 20 000 MPa, ν = 0.2,
  0.5 m, con el giro impedido en sus extremos (simetría).
- σxx = 30 y σyy = 15 MPa (K = 2, compresión positiva). Fase 1, el terreno; fase 2, el hueco
  excavado y el revestimiento instalado.
- **Sin deslizamiento**: el revestimiento comparte los nudos (013). **Deslizamiento total**: la
  interfaz con una junta del lado del terreno, elástica, kn = 10⁸ MPa/m, ks = 0.

## Valor esperado y de dónde sale

N(θ) de (2.4a) y de (2.3a), en `esperado.json`: adherido, de 14.6 a 36.6 MN/m; con deslizamiento,
de 25.28 a 25.95 MN/m. M, informativo (como en el 025).

## Tolerancias, escritas antes de medir

**N, 2.25 % en cada nudo**: la del 025 (1 %) más la parte del campo que el elemento infinito no
lleva en r = 5a, el término (a/r)³, 1.25 % de ur en el contorno. **M, informativo** (decisión de
la propietaria del 2026-12-07 para el 025).

## Malla y resultado

Por fijar con su estudio en la T17 (regla 9).
