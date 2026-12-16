# v0.0.166 — Spec 035, parte A: los contornos térmicos especiales en el motor

Fecha: 2026-12-16.

## Qué hay

- **La junta que aísla** (D4): `Contact`, el contacto q = h_j (T⁻ − T⁺) entre las caras de una junta,
  K_j = h_j [[M, −M], [−M, M]] dentro de la conducción (Zienkiewicz y Taylor 2000, ec. 7.7b).
- **El factor n** (D9; TM 5-852-6, §2-4): `Fixed.n_freezing` y `n_thawing`.
- **La convección con h variable** (D12): `Convection.h_function`; el método θ con la convección del
  principio y del final del paso.
- **El termosifón** (D13): `Thermosyphon` y `Convection.device`; la regla al principio de cada paso; lo
  que hizo, en `ThermalResult.devices`.
- **El balance energético superficial** (D15–D22): `climate.py` (Saito y Šimůnek 2009; Saito et al.
  2006; FAO-56) y `SurfaceSide`, por Picard en los tres solvers; la partida «surface» del balance.
- `docs/motor/termico.md`, su sección.

## Qué se encontró

- **T12, ec. 2.19**: la corrección de estabilidad de la referencia es (1 + 10Ri)⁻¹ en la estable y va
  dentro de los logaritmos; su fuente (Saito y Šimůnek 2009, ecs. 40–41) la multiplica y es 1 + 10Ri.
  Con la de la referencia la resistencia bajaría con una atmósfera estable (mutación 5 de los tests).
- **T12, ec. 2.8**: G_sc = 118 MJ/m²/día con el factor (24)(60)/π, que es para G_sc por minuto (0.0820
  MJ/m²/min): R_a saldría 1440 veces mayor. **T12, ec. 2.11**: tan⁻¹δ por tan δ.
- **T12, ec. 2.20**: L_a = 2.45·10³ MJ/kg es por m³ de agua evaporada, no por kg.
- **El FAO-56 en HTML** reproduce sus ejemplos 8–10 con las fórmulas escritas de nuevo (32.19, 11.67 h,
  25.11, 10.90 h, 14.46); el HTML tiene erratas menores en los ejemplos 8 y 11 (anotadas en la
  bibliografía).
- **Haynes y Zarling (1988) y Hwang (1976)**, de pago: fuera lo que solo dan ellos (D14, D29).

## Tests

`tests/test_boundaries_v0166.py`: 27 tests y siete mutaciones (el contacto sin sus bloques cruzados, los
factores n cambiados, h del principio en la matriz del final, la regla del termosifón al revés, la ψ de la
referencia, σT⁴ en celsius, q₀ sin el 273.15), cada una detectada. Sin nada nuevo, los mismos bits: los
176 tests térmicos de antes, sin cambios.

## Suite

La suite entera (`--jobs 8`, sobre la instantánea en un worktree): **2912/2914**; los dos que fallaron
son de reloj y coincidieron con otras corridas en el equipo (el intermitente conocido del SSR,
`test_during_the_ssr`, y `test_the_default_grace_stops_between_stages`): en verde solos (3/3 y 8/8).
