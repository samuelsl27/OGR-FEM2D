# 032 — Corte directo de una junta con tensiones uniformes

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-JNT-23` (en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | La ley de la junta: Lourenço (1996), tesis, TU Delft, §4.2, ecs. (4.10), (4.13) y (4.15), sin ablandamiento; Barton y Choubey (1977), ec. (2); en forma cerrada a lo largo del ensayo: `spec/completed/015-juntas/comprobaciones/corte_uniforme.py` |
| Tipo de referencia | identidad (la ley contra su fuente en un ensayo uniforme, spec 015, RF-7) |
| Tipo de análisis | deformación plana; bloques elásticos; junta Mohr-Coulomb o Barton-Bandis; cuatro fases |

## Qué comprueba

La ley de la junta dentro de un modelo entero, en un ensayo en que todos los pares de nudos de la
junta siguen el mismo camino (lo que pide la regla 8 para la junta, RF-7): el cierre bajo la
presión, la rigidez tangencial, la resistencia de pico, la dilatancia mientras desliza, el aumento
de la resistencia al subir la presión y la reanudación del deslizamiento; con residual y con
Barton-Bandis. El ensayo de la ficha gira (P19: σn de −6.4 a −0.4 MPa); este no.

## Geometría, materiales, contorno y fases

- Dos bloques de 1 × 1 m, uno encima del otro; la junta horizontal entre ellos, de lado a lado,
  extremos abiertos. Bloques E = 50 GPa, ν = 0.01 (no intervienen: el campo de cada bloque es
  uniforme).
- El bloque de abajo: v = 0 en la base y u = 0 en todos sus nudos. El de arriba: **u impuesto igual
  en todos sus nudos** (el deslizamiento de la junta, sin giro) y v libre; la presión p arriba.
- Junta (ficha): kn = ks = 10 GPa/m; c = 10 kPa, φ = 30°, σt = 0; series con ψ = 0, 10, 20 y 30°.
  **Con residual** (que la ficha no prueba: su residual es el pico): c_r = 0, φ_r = 20°, ψ = 0.
  **Barton-Bandis**: JRC = 10, JCS = 100 MPa, φr = 30°, ψ = 0, tope de 70°.
- Cuatro fases (totales): (1) p = 3 MPa; (2) u = 1 mm; (3) p = 9 MPa; (4) u = 2 mm.

## Valor esperado y de dónde sale

Al final de cada fase, en todos los pares: σn = −p, τ, δn y δs (`corte_uniforme.py`). Mohr-Coulomb:
cierre 0.3 mm y 0.6 mm más; desliza desde 0.1742 mm con τ = 1.742 MPa; δn a 1 mm de −0.300, −0.154,
+0.0006 y +0.177 mm con ψ = 0, 10, 20 y 30°; vuelve a deslizar a 1.346 mm con τ = 5.206 MPa. Con
residual, τ cae a 1.092 MPa y llega a 3.276 MPa. Barton-Bandis: 3.024 y 7.675 MPa.

## Tolerancias, escritas antes de medir

**10⁻⁵ relativa** (de p en σn y τ; del salto en δn y δs): la ley es exacta en el retorno y el campo
es uniforme; queda la tolerancia del solver (10⁻⁷ del residuo) y el redondeo.

## Malla y resultado

`tests/_jointed.blocks`, T6, 2 × 2 por bloque. Estudio: T3 de 1 × 1 y 4 × 4, T6 de 2 × 2 y 5 × 5;
en los seis ensayos, las cuatro fases, todos los pares y las dos variantes, el error mayor es de
3.3·10⁻¹⁵. **Hallazgo** (regla 6): sin la corrección de la v0.0.57, el solver paraba con
`LineSearchError` en casi todas las mallas: tras la parte impuesta del escalón el residuo quedaba en
el redondeo (7·10⁻¹⁹) y la búsqueda lineal se hacía sobre ese ruido; ahora no se busca cuando el
residuo ya cumple la tolerancia (decisión de la propietaria del 2026-12-08).
