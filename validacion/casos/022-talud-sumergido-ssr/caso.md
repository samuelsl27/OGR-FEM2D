# 022 — Talud sumergido (Duncan, Wright y Brandon 2014), por reducción de resistencia

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-35` |
| Fuente científica | Duncan, J. M., Wright, S. G. y Brandon, T. L. (2014), *Soil Strength and Slope Stability*, 2.ª ed., Wiley: fig. 6.28 y tabla 6.4, págs. 109–110 (en la 1.ª ed., de 2005, la fig. 6.27, que cita la ficha) |
| Tipo de referencia | **publicada** (equilibrio límite: Spencer) |
| Tipo de análisis | deformación plana; Mohr-Coulomb asociado; tensiones efectivas con presión hidrostática y agua embalsada; el peso desde cero en una fase; SSR en esa fase |
| Modelo | `modelo_a.ogrfem2d` y `modelo_b.ogrfem2d` (spec 010, T14) |

> **Estado (2026-12-06): medido y en el banco** (spec 010, T14). Se escribió antes de medir, con la
> malla a `null` (T0b); lo medido, abajo y en `esperado.json`.

## Por qué este caso

Es el talud sumergido de la spec 010 (D15) con un factor publicado y todos los datos. Duncan, Wright y
Brandon lo calculan con Spencer con 30 y con 60 ft de agua sobre la coronación, y dan **1.60 en los
dos**. Así, el caso valida a la vez tres cosas:

- la presión intersticial;
- el agua embalsada como carga;
- que la altura del agua sobre el talud no cambia el factor (Griffiths y Lane 1999, pág. 399;
  identidad 3 de la spec, D16).

## Geometría, material y agua

De la fig. 6.28: talud 2.5:1 de H = 30 ft, c′ = 100 psf, φ′ = 20°, γ = 128 pcf. Variante **a**, el
agua 30 ft sobre la coronación; variante **b**, 60 ft. El libro usa γw = 62.4 pcf en sus ejemplos
(pág. 155).

En SI, con conversión exacta (1 ft = 0.3048 m; 1 lbf = 4.4482216152605 N):

- H = 9.144 m;
- c′ = 4.788026 kPa, γ = 20.107195 kN/m³ y γw = 9.802258 kN/m³;
- el nivel del agua, a 22.86 m (a) o a 32.004 m (b).

c′/(γ′H) = 100/(65.6 · 30) = 0.0508. F no depende de las unidades.

```
(0, 0) → (42.672, 0) → (42.672, 13.716) → (32.004, 13.716) → (9.144, 4.572) → (0, 4.572)
```

La fig. 6.28 **no dibuja cimiento** ni la longitud de las plataformas. Las de aquí son las de la ficha
(el modelo del programa de referencia): 15 ft de cimiento bajo el pie, 30 ft de plataforma en el pie y
35 ft en la coronación. El estudio del dominio mide un cimiento más hondo.

- Un solo material, Mohr-Coulomb **asociado** (ψ = φ = 20°; spec 009, D7), con γ = 128 pcf como γ
  total en todo el terreno, todo bajo el agua (sin γsat aparte).
- E = 10⁵ kPa y ν = 0.3 (los nominales de Griffiths y Lane, pág. 390).
- La presión, la de un nivel freático horizontal a la cota del agua, en todo el ancho: u = γw (nivel
  − y), Hu = 1.
- El agua embalsada, γw (nivel − y) normal a todo el contorno superior (spec 010, D4).
- Los lados, restringidos en x; la base, fija; la superficie, libre, con el embalse.
- El peso, desde cero en la fase del SSR, con la presión en la misma fase (como el 021).

## El SSR y el cálculo

Como el caso 021: los ajustes del cálculo de defecto; la búsqueda con tolerancia 0.002, f entre 0.01
y 100, 40 pruebas; el material marcado; sin áreas.

## Valor esperado y tolerancia

**1.60**, Spencer, el publicado en las dos variantes. El mayor F que converge y el menor que no, los
dos, dentro del **3 %**, como en los casos 018 y 019 (equilibrio límite publicado con todos los
datos). La búsqueda para por `found`. **Las dos variantes, con el mismo intervalo**: es la identidad 3
de la spec. Si difieren, es un hallazgo (regla 6).

**OGR Slip2D en el mismo modelo**, con Spencer: se anota, sin criterio.

## La malla, y sus estudios

Uniforme, con H = 9.144 m:

- **A**, h = 1.8288, 0.9144 y 0.4572 m (H/5, H/10, H/20);
- **B**, h = 1.28016 y 0.64008 m (0.14H y 0.07H, como la B del 021).

**La malla del caso es la más fina de A**, como decidió la propietaria para los taludes de la 009,
si cumple. El criterio y la sensibilidad (iteraciones y particiones), los del caso 021.

**El dominio**: con la malla del caso, el cimiento de 30 ft en lugar de 15. Si F cambia más de un
0.5 %, el caso pasa al cimiento hondo y se anota.

## Dónde se corre

En el banco (`validacion/banco.py`, `run_ssr_case`), con su malla.

## Lo medido (2026-12-06)

- **La malla**: las dos variantes dan **el mismo intervalo en cada malla**, que es la identidad 3.
  F baja al refinar en las dos familias, y todas cumplen el 3 % y paran por `found`. La del caso,
  A con h = 0.4572 m (9700 T6), da [1.59375, 1.5957], con errores de −0.39 % y −0.27 %. La B de
  0.64008 m se separa de ella un 0.25 %.
- **El dominio**: con el cimiento de 30 ft, el mismo intervalo. Se queda el de la ficha.
- **La sensibilidad**: con 200 iteraciones y con 8 particiones, el mismo intervalo.
- **OGR Slip2D** 0.1.547, en el mismo modelo y con búsqueda circular: Spencer da 1.5989 (a) y
  1.5970 (b); Bishop, 1.6022 en las dos. Spencer cambia un 0.12 % entre las variantes en el mismo
  círculo. Se anota, sin criterio.
- Por qué las dos variantes coinciden bit a bit en el intervalo: con p lineal y el T6, la fuerza
  de la presión y la del embalse se integran exactas, y el problema en efectivas es el mismo
  salvo redondeo. Así lo dicen Griffiths y Lane (pág. 399) y la tabla 6.4 del libro.
