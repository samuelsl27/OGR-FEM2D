# 051 — Zapata en faja no drenada: Prandtl con cu = c′ cos φ′

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-CON-05` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Prandtl (1921), a través de de Souza Neto, Perić y Owen (2008), ec. (7.178), como el caso 008; cu = c′ cos φ′ del Mohr-Coulomb no drenado con ψ = 0, deducido en `spec/completed/019-no-drenado-y-consolidacion/comprobaciones/cilindro.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb con ψ = 0 en tensiones efectivas, no drenado; fases de carga |

## Qué comprueba

El no drenado con plasticidad en deformación plana (D6): la carga de colapso de una zapata flexible
sobre un suelo no drenado calculado en tensiones efectivas, que tiende a la de Prandtl con la
resistencia no drenada que da la trayectoria de tensiones (Small 1977, según la ficha).

## Geometría, material, condiciones y fases

- Media capa de 16 m de ancho y 8 m de fondo (la tabla de la ficha), la zapata de **semianchura
  b = 1 m** (la ficha no la da) en la esquina, una presión uniforme. x = 0 y x = 16, rodillos; la
  base, fija. Sin peso ni tensión inicial.
- E′ = 200 kPa, ν′ = 0.3, c′ = 1 kPa, φ′ = 20°, ψ = 0; no drenado, agua incompresible.
- Fases estáticas con q creciente.

## Valor esperado y de dónde sale

**q_lim = (2 + π) c′ cos φ′ = 4.831517 kPa** (la ficha, 4.83).

## Tolerancias, escritas antes de medir

- La última fase convergida y la primera que no converge, dentro de **±5 %** de q_lim (la banda de
  la variante (b) del caso 008, la zapata flexible).

## Malla, paso y resultado

**T6 graduados con ventanas: 0.1 m en los 2 × 2 m bajo la zapata, 0.2 m hasta 5 × 4 m; 10 escalones
por fase; las presiones 3, 4.6, 4.75, 4.9 y 5.05 kPa** (10120 nudos;
`comprobaciones/estudios_048_051.txt`). Con 0.25 y 0.125 m, el salto de 3.0 a 4.6 falla antes del
colapso: la horquilla la fijan también las fases.

**Medido** (2026-12-11): **converge 4.75 y falla 4.9** frente a (2 + π) cu = 4.8315 (−1.7 % y +1.4 %).
