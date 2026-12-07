# 018 — Talud de arcilla sin rozamiento sobre un cimiento (Griffiths y Lane, ejemplo 3)

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: el ejemplo 3 de Griffiths y Lane (1999), homogéneo |
| Fuente científica | Taylor (1937), *Journal of the Boston Society of Civil Engineers* 24, a través de Griffiths y Lane (1999), *Géotechnique* 49(3), 387–403: ejemplo 3, págs. 394–396, fig. 6 (geometría) y fig. 7 (FOS = 1.47); el mismo valor en la fig. 10 (ejemplo 4). Taylor no está en la biblioteca |
| Tipo de referencia | publicada |
| Tipo de análisis | deformación plana; Mohr-Coulomb con φ = ψ = 0 (Tresca); el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo.ogrfem2d` (spec 009, T14 y T21) |

> **Estado (2026-12-06): medido y en el banco** (spec 009, T21; `CHANGELOG_v0.0.30.md`), con
> la familia A, H/20 (18 426 T6). Se escribió antes de medir, con la malla a `null` (T0b); lo medido, en
> `esperado.json`.

## Por qué este caso

Es el SSR con peso sin el problema de la dilatancia: Tresca es asociado con ψ = 0 (D7). Y su
referencia es de Taylor, que con φ = 0 es un mecanismo circular cinemático.

## Geometría

La fig. 6 de Griffiths y Lane sin la capa débil (c_u2 = c_u1), con H = 10 m:

```
(0, 0) → (60, 0) → (60, 10) → (40, 10) → (20, 20) → (0, 20)
```

Coronación de 2H, talud 2:1 (2H en horizontal, H de alto, β = 26.57°), pie de 2H y un cimiento de H:
D = 2, el firme a 2H bajo la coronación.

## Material, peso y contornos

c_u = 0.25 γ H = 50 kPa (c_u1/(γH) = 0.25), φ = ψ = 0, γ = 20 kN/m³; E = 10⁵ kPa y ν = 0.3, los
«nominales» de Griffiths y Lane (pág. 390), que dicen que no mueven el factor (regla 12: se
muestran). El peso, **desde cero en la fase del SSR** (`body_force`), sin tensión inicial (D13;
Griffiths y Lane, pág. 390). Los dos lados, restringidos en x; la base, fija; la superficie, libre.
Griffiths y Lane no dicen los contornos del ejemplo 3: son los de su ejemplo 1 (pág. 391), con el lado
derecho como el izquierdo.

## El SSR y el cálculo

Búsqueda (D1) desde 1.0, paso 0.5, tolerancia 0.002. Los ajustes del cálculo, **los de defecto del
modelo** (20 escalones, tolerancia 10⁻⁷, 50 iteraciones, 4 particiones, búsqueda lineal): el resultado
que daría el programa sin tocarlos. En el SSR la rotura es la no convergencia (D3), así que forman
parte del criterio; su efecto se mide aparte, sin criterio.

## Valor esperado y tolerancia

**F = 1.47** (Taylor). El mayor F que converge y el menor que no, los dos, dentro del **3 %**; la
búsqueda para por `found`.

El 3 %: Taylor da 1.47 con dos decimales leídos de su ábaco (0.3 %); su círculo es un mecanismo
cinemático, así que el exacto queda por debajo; y el FE de desplazamientos con T6 sobrestima el
colapso (caso 013: +1.9 % con su malla). Griffiths y Lane dan su FOS con una resolución de 0.05 y el
primero que no converge; aquí, el mayor que converge y el intervalo (D1).

## La malla, y sus estudios

Uniforme (cota h en todo el dominio): el mecanismo de un talud no se sabe de antemano. Dos familias:
**A**, h = 2, 1 y 0.5 m (H/5, H/10, H/20); **B**, h = 1.4 y 0.7 m, intercaladas.

**Criterio**, escrito antes de medir: F tiene que bajar o estabilizarse al refinar en cada familia; la
malla del caso es la primera de A que cumple con el intervalo entero; la de B más cercana en tamaño no
puede separarse de ella más de la mitad de la tolerancia. Si no, es un hallazgo (regla 6) y no se
afloja la tolerancia.

**Dominio**: Taylor es para plataformas sin fin. Con la malla del caso se mide con coronación y pie de
4H: si F cambia más de un 0.5 %, el caso pasa a ese dominio y se anota.

**Sensibilidad**, sin criterio: F con 50 y 200 iteraciones y con 4 y 8 particiones.

## Dónde se correrá

En el banco: cada prueba carga el peso entero de miles de elementos.
