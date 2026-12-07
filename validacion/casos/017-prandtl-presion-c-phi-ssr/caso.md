# 017 — Reducción de resistencia bajo la presión de Prandtl, con cohesión y rozamiento

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: la zapata de de Souza Neto, Perić y Owen (2008), §8.4.3, con presión (como el caso 014) |
| Fuente científica | Prandtl (1921), a través de Davis y Selvadurai (2002), *Plasticity and Geomechanics*, ecs. (5.32)–(5.35), págs. 134–135 (la N_c del caso 014); la reducción, Griffiths y Lane (1999), *Géotechnique* 49(3), ecs. (4) y (5), pág. 390 |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado, φ = ψ = 20°; una fase con la presión; SSR en esa fase |
| Modelo | `modelo_a.ogrfem2d` y `modelo_b.ogrfem2d` (spec 009, T14 y T20) |

> **Estado (2026-12-06): medido y en el banco** (spec 009, T20; `CHANGELOG_v0.0.30.md`), con
> la familia A, h = 0.5 m (811 T6). Se escribió antes de medir, con la malla a `null` (T0b); lo medido, en
> `esperado.json`.

## Por qué este caso

Con φ > 0 la carga límite **no** es lineal en la resistencia: N_c depende de φ. Con c/F y
φ_F = arctan(tan φ / F), F resuelve

> (c / F) · N_c(φ_F) = q,  N_c(φ) = (N_q − 1) cot φ,  N_q = N e^(π tan φ),  N = (1 + sin φ)/(1 − sin φ).

No es una fórmula nueva: es la N_c de Prandtl (la del caso 014) con la resistencia reducida de
Griffiths y Lane. **Reducir solo c daría F = q_lim / q** (1.5 en la variante a, un 23 % más): el caso
distingue que se reducen c y tan φ a la vez (regla 7).

## Geometría, material y condiciones

Las del caso 014: el medio modelo de 30 × 30 m con b = 3 m; E = 10 000 MPa, ν = 0.48, c = 0.49 MPa,
φ = ψ = 20°; sin peso; los contornos del caso 014. **Asociado**: con ψ < φ el factor no es único ni
independiente de la malla (spec 009, D7; Sysala et al. 2021, tabla 1); la dilatancia se reduce como φ
(D6), así que cada prueba sigue asociada.

## La carga

Una presión uniforme q sobre el tramo (3, 0) → (0, 0), en una fase; el SSR en esa fase. Con
q_lim = N_c(20°) c = 14.8347 · 0.49 = 7.2690 MPa:

| Variante | q | F esperado | Con solo c |
|---|---|---|---|
| a | q_lim / 1.5 = 4.8460 MPa | **1.2195** | 1.5 |
| b | q_lim / 1.25 = 5.8152 MPa | **1.1122** | 1.25 |

F, de la ecuación de arriba por bisección y comprobada aparte (1.219548 y 1.112243).

## El SSR y el cálculo

Búsqueda (D1) desde 1.0, paso 0.5, tolerancia 0.002, F entre 0.01 y 100, 40 pruebas como mucho. Los
ajustes del cálculo, los del caso 014.

## Valor esperado, comparaciones y tolerancia

**F**, en cada variante: el mayor que converge y el menor que no, los dos, dentro del **2 %** (la
tolerancia del caso 014); la búsqueda para por `found`. El FE sobrestima q_lim (caso 014: +1.182 % con
su malla y la zapata rígida), y eso da un F algo por encima.

## La malla, y su estudio

Las dos familias del caso 016 sobre la geometría del 014 (A, la del 014: h = 0.5, 0.25 y 0.125 m; B,
crecimiento 1.5: h = 0.5 y 0.25 m), con el mismo criterio: el error de F baja al refinar; la malla
del caso es la primera de A que cumple con el intervalo entero en las dos variantes; la de B con el
mismo h, a menos de la mitad de la tolerancia. Si no, es un hallazgo y no se afloja la tolerancia.

## Dónde se correrá

En el banco: el caso 014 ya tarda 8 minutos.
