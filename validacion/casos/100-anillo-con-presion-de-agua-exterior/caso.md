# 100 — Un anillo con presión de agua exterior

| Campo | Valor |
|---|---|
| Ficha de trabajo | ninguna: lo pide el pendiente 016-06 (spec 042, D17) |
| Fuente científica | Deducido: el equilibrio de un anillo delgado, N = p·r (el límite de pared delgada de Lamé; Jaeger, Cook y Zimmerman 2007, ecs. 8.78–8.81), y el terreno de Lamé con su borde exterior fijo |
| Tipo de referencia | analítica |
| Tipo de análisis | deformación plana; elástico; una fase; interfaz estructural con presión de agua |

## Qué comprueba

Que **el agua del terreno empuja el revestimiento a través de la interfaz** (spec 036, D2, en la interfaz estructural de la
016). El terreno está en equilibrio con su agua: presión de poro uniforme p y ninguna tensión efectiva. Por sí solo no se
mueve, así que lo que lleve el anillo es del agua.

## Geometría, materiales y fases

- Cuarto de corona, a = 2.5 m y b = 12.5 m, rodillos en los ejes y el borde exterior fijo.
- Terreno elástico, E = 6000 MPa, ν = 0.2, sin tensión efectiva. Revestimiento de 0.5 m, E = 20 000 MPa, ν = 0.2.
- p = 1 MPa en todo el terreno. Una fase, con el hueco vacío y el revestimiento puesto.
- **Tres interfaces**: una que no aguanta tracción (Mohr-Coulomb, kn = 10⁵ MPa/m) y dos elásticas, que sí la aguantan
  (kn = 10⁵ y 5·10³ MPa/m).

## Valor esperado y de dónde sale

**Sin tracción**: la interfaz se abre, el terreno no se mueve y el anillo lleva toda la presión, sin que importen ni el
terreno ni la interfaz: **N = −p·a = −2.5 MN/m**.

**Con tracción** la interfaz tira del terreno con q y el anillo lleva p − q. Los dos desplazamientos son compatibles:

- el anillo, hacia dentro: (p − q)·a² / (E′A), con E′ = E/(1 − ν²);
- el terreno, hacia dentro: q·C, con C la flexibilidad de su pared (Lamé, u = A·(r − b²/r), u(b) = 0):
  C = (b²/a − a) / (2G·(1/(1 − 2ν) + b²/a²));
- la interfaz se abre q/kn.

De ahí q = p·R/(R + C + 1/kn), con R = a²/(E′A), y N = −(p − q)·a: −1.08491 y −1.3 MN/m.

## Tolerancia, escrita antes de medir

**0.5 % de N en todo el anillo**. El revestimiento es un polígono inscrito: a mitad de cuerda su radio es menor que a, un
0.12 % con 8 lados en el cuarto, y N no puede ser mejor que eso.

## Malla y resultado

**T6, 16 lados en el cuarto y 32 capas.** Medido (2027-01-02), el mayor error de N en el anillo:

| Lados en el cuarto | sin tracción | kn = 10⁵ | kn = 5·10³ |
|---|---|---|---|
| 4 | 0.156 % | 0.004 % | 0.025 % |
| 8 | 0.040 % | 0.013 % | 0.017 % |
| **16** | 0.010 % | 0.004 % | 0.005 % |
| 32 | 0.0025 % | 0.001 % | 0.0013 % |

El error baja con el cuadrado del lado. Con la interfaz abierta, la pared del terreno se mueve menos de 10⁻¹⁶ m.
