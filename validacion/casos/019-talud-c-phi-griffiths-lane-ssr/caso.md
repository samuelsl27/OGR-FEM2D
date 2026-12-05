# 019 — Talud con cohesión y rozamiento sin cimiento (Griffiths y Lane, ejemplo 1)

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: el ejemplo 1 de Griffiths y Lane (1999) |
| Fuente científica | Bishop y Morgenstern (1960), *Géotechnique* 10(4), a través de Griffiths y Lane (1999), *Géotechnique* 49(3), 387–403: ejemplo 1, págs. 391–392, fig. 1 (geometría) y fig. 2 (FOS = 1.380). Bishop y Morgenstern no están en la biblioteca |
| Tipo de referencia | publicada (equilibrio límite) |
| Tipo de análisis | deformación plana; Mohr-Coulomb **asociado**, φ = ψ = 20°; el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo.ogrfem2d` (por hacer, spec 009, T14) |

> **Estado (2026-12-05): escrito antes de medir, con la malla a `null`; en `PENDING`.** Spec 009, T0b.

## Por qué este caso

El SSR con c, φ y peso frente a un valor publicado con todos sus datos. Griffiths y Lane lo resuelven
con ψ = 0; aquí va **asociado** (D7), porque con ψ < φ el factor no es único (Sysala et al. 2021,
tabla 1). Lo de ψ = 0 se mide aparte y no es criterio.

## Geometría

La fig. 1 de Griffiths y Lane, con H = 10 m:

```
(0, 0) → (32, 0) → (12, 10) → (0, 10)
```

Coronación de 1.2H, talud 2:1 (2H en horizontal, β = 26.57°) y el pie en la base: D = 1, sin cimiento.

## Material, peso y contornos

c = 0.05 γ H = 10 kPa, φ = ψ = 20°, γ = 20 kN/m³; E = 10⁵ kPa y ν = 0.3 (los nominales, pág. 390). El
peso, desde cero en la fase del SSR, sin tensión inicial (D13). **El lado izquierdo, restringido en x;
la base, fija** (pág. 391); la coronación y el talud, libres.

## El SSR y el cálculo

Como el caso 018: búsqueda con tolerancia 0.002 y los ajustes del cálculo de defecto del modelo.

## Valor esperado y tolerancia

**F = 1.380** (Bishop y Morgenstern). El mayor que converge y el menor que no, los dos, dentro del
**3 %**; la búsqueda para por `found`.

El 3 %: la referencia es de equilibrio límite, no una cota, y el SSR asociado y Bishop no tienen por
qué coincidir. Griffiths y Lane dan, con ψ = 0, 1.35 convergido (−2.2 %) y 1.40 sin converger
(+1.4 %); el 3 % cubre la diferencia de método y el error de malla (caso 014: +1.2 %).

## La malla, y sus estudios

Las dos familias uniformes del caso 018 (A: h = 2, 1 y 0.5 m; B: 1.4 y 0.7 m) con su criterio, y la
sensibilidad a iteraciones y particiones, sin criterio.

**ψ = 0**, sin criterio (D7): con la malla del caso y la siguiente de A, se anota F, la razón de parar
y si cambia con la malla. Con eso se decide el orden de la spec 011.

## Dónde se correrá

En el banco, cuando tenga su malla.
