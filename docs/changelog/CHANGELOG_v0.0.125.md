# OGR FEM2D v0.0.125

**Spec 028, parte B (T6 a T8): los contornos de las fases dinámicas.** En el mismo commit que la parte
A.

## Lo nuevo

- **El contorno absorbente** (D12): `AbsorbingSide`, con la impedancia del elemento de cada lado
  (ρc_L normal y ρc_T tangencial, integradas con las funciones del lado) o la de un medio de detrás
  (c_L, c_T y su peso). Las leyes que dependen de la tensión dan sus velocidades con su tangente al
  principio de la fase.
- **La base flexible** (D14): `WaveInput`, la onda que sube por un lado absorbente, dada por su
  velocidad o su aceleración, **de afloramiento o incidente**.
- **El campo libre** (D15): `FreeField`, la columna de cada lateral vertical, elástica, resuelta un
  paso por delante del modelo con su mismo esquema, su masa y su amortiguamiento; con la base fija,
  movida o sobre un medio absorbente.
- **Los laterales atados** (D16): `Stage.tied`. Sus ecuaciones se suman; los nudos se mueven igual
  desde donde cada uno estaba.
- **Los muelles, los amortiguadores y las masas** (D13): `NodeElement`. El muelle parte sin fuerza.

## Lo encontrado

- **La documentación de la base flexible no dice qué movimiento pide** (T10, ecs. 2.25–2.26): F = ρVv
  vale si v es el de afloramiento; con la onda incidente hace falta el doble, porque la superficie
  libre dobla la onda (JCZ, pág. 326). Aquí se dice cuál es.
- **El contorno entre dos materiales no necesita promediar**, como hace el programa de referencia: cada
  lado de un elemento es de un solo material.
- **El campo libre lleva su parte del amortiguamiento βK**: sin ella la tensión que el lateral recibe
  no es la de los elementos de al lado, y el estrato deja de ser la columna.
- **Con cuadriláteros el campo libre es exacto** (10⁻¹³ frente al modelo atado); con T6, 8·10⁻⁴, y con
  T3, 1.5·10⁻³: en un triángulo del borde el campo del lateral no es el de la columna.

## Comprobado

- `tests/test_dynamic_boundaries_v0125.py` (19): un pulso P y otro S que salen y no vuelven (0.13 % y
  0.12 % de lo que salió); **con otro medio detrás, (Z₁ − Z₂)/(Z₁ + Z₂)** (JCZ, ec. 11.19) a menos de 0.008; el lado
  inclinado; **el estrato sobre la roca**, con la amplificación armónica deducida, a tres frecuencias
  (2 %); el afloramiento y la onda que sube; la velocidad y la aceleración; **el campo libre igual a los
  laterales atados** en las dos direcciones, con masa concentrada, con amortiguamiento, con dos
  terrenos y con la base movida; con los laterales fijos, no; las reacciones de la fase estática y las
  del estado inicial; cada regla; la regla 7.
- Mutaciones, 8 de 8.
