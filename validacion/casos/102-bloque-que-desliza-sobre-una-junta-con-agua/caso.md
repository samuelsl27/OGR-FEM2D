# 102 — Un bloque que desliza sobre una junta con exceso de agua

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: lo pide el pendiente 036-08 (spec 042, D26) |
| Fuente científica | Deducido: τ = c + σ′n·tan φ con la tensión efectiva de Terzaghi; la tracción de la junta, t = t_d − p·n (de Borst 2017, ec. 31), con p la media de sus dos caras (pág. 13) |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; terreno elástico saturado; una junta Mohr-Coulomb; consolidación acoplada en cuatro fases |

## Qué comprueba

Que **la resistencia de una junta entre elementos acoplados depende de la tensión efectiva**: el agua que se lleva una carga
rápida no aumenta el rozamiento, y cuando el agua se va, sí. Hasta la v0.0.215 el programa se negaba a calcularlo.

## Geometría, materiales y fases

- Un cuadrado de 1 m de terreno elástico (E = 10 000 kPa, ν = 0.25), saturado, con el agua incompresible. Una junta
  horizontal a 0.4 m, conforme o XFEM: c = 5 kPa, φ = 30°, ψ = 0, kn = 10⁶ y ks = 10⁵ kPa/m.
- Al empezar, 100 kPa de compresión efectiva en todo el terreno. Ningún punto se mueve en x salvo lo que se impone.
- **1**: se cargan 200 kPa más arriba, de golpe. **2**: el bloque de encima se empuja 10 mm, sin tiempo. **3**: el agua sale
  por arriba y por abajo. **4**: se empuja otros 10 mm.

## Valor esperado y de dónde sale

- Sin tiempo, el agua se lleva los 200 kPa: p = 200, σ′n = 100 y **τ = 5 + 100·tan 30° = 62.735 kPa**.
- Cuando el agua se ha ido: p = 0, σ′n = 300 y **τ = 5 + 300·tan 30° = 178.205 kPa**.

Si la junta trabajara en tensiones totales, las dos mesetas serían la segunda.

## Tolerancia, escrita antes de medir

**10⁻⁶** en τ y en σ′n: el campo de tensiones es uniforme y los elementos lo representan; solo queda la convergencia del
cálculo.

## Malla y resultado

**T6, 5 × 5 cuadrados partidos en dos.** Medido (2027-01-02): las dos mesetas, dentro de la tolerancia, con la junta
conforme y con la XFEM, y también con 50 kPa más de agua de la fase.

Con dilatancia (ψ = 5°) y sin tiempo, la junta se abre al deslizar y toma el agua del terreno: el volumen del conjunto no
cambia (10⁻⁹ de lo que se abre) y la compresión efectiva de la junta sube.
