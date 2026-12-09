# 045 — Acuífero confinado en transitorio: Ferris

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-GW-23` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Ferris (a través de Tao y Xi 2006), la de la ficha: h = h0 + ΔH erfc(x/√(4Dt)); comprobada contra diferencias finitas en `spec/features/018-flujo-no-saturado-y-transitorio/comprobaciones/acuifero.py` |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; flujo estacionario inicial y transitorio saturado; dos casos |

## Qué comprueba

El transitorio desde un estacionario (spec 018, D2, D5): la primera fase de tiempo 0 es el
estacionario de sus condiciones, y las siguientes evolucionan con la altura nueva en el borde.

## Geometría, material, condiciones y fases

- Acuífero de 100 × 5 ft, entre y = −5 ft y 0 (todo saturado con alturas ≥ 0), en SI con
  1 ft = 0.3048 m.
- k = 4 ft/h; mv = 0.1 ft²/lb; γw = 62.4 lb/ft³ (D = 0.641 ft²/h); la retención de CON-09 (no se
  lee).
- Caso 1: fase 1 (t = 0) con altura 0 en los dos extremos; después 5 ft a la izquierda y 0 a la
  derecha. Caso 2: fase 1 con 5 ft en los dos; después 10 y 5 ft. Techo y base impermeables.
- Fases en 0, 1, 12, 24, 48, 72, 120, 240 y 600 h.

## Valor esperado y de dónde sale

h(x, t) = h0 + ΔH erfc(x/√(4Dt)); a 600 h en x = 50 ft, 0.36 ft (caso 1) y 5.36 ft (caso 2): las
lecturas de la ficha, 0.4 y 5.4. El borde derecho no se nota (erfc < 1e-3 en 100 ft a 600 h).

## Tolerancias, escritas antes de medir

- **1 %** de ΔH en h(x) para x ≤ 50 ft en cada tiempo.

## Malla, paso y resultado

Por fijar (T12).
