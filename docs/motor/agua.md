# El agua en el motor: tensiones efectivas y presión intersticial

Cómo trabaja el motor con la presión intersticial (spec 010, D1 y D5). El código está en
`ogr_fem2d/engine/analysis.py` (`stage_load`, `pore_force`, `with_pressure`), `engine/model.py`
(`Stage.pore_pressures`, `Stage.unit_weights`) y `engine/reference/loads.py` (`body_forces_at`).
**El motor recibe presiones por punto, no líneas de agua** (regla 11): las calcula el preproceso
(spec 010, parte B).

## El convenio

Tracción positiva dentro del motor (regla 10). La presión intersticial p es **positiva en
compresión**, la u de la geotecnia y del núcleo. Con m = (1, 1, 1, 0) para (σxx, σyy, σzz, τxy):

    σ = σ′ − p m

Es Zienkiewicz y Taylor (2000), vol. 1, §4.4.3, ec. (4.44), pág. 103: σ′ = σ + m p, con tracción
positiva. Davis y Selvadurai (2002), §1.10, ecs. (1.24)–(1.25), págs. 20–21, dan el principio de
Terzaghi (1925) con compresión positiva: σ′ = σ − u I. La presión es isótropa: lleva también la
componente fuera del plano, que en axisimetría es la circunferencial.

**Las leyes solo ven σ′.** Las tensiones que el motor guarda, devuelve y pasa de fase en fase son
las efectivas. Sin agua, son las totales de siempre.

## El equilibrio

El equilibrio es de las totales, f_int(σ) = f_ext. Con σ = σ′ − p m queda:

    f_int(σ′) = f_ext + f_int(p m)

f_int(s) = Σ Bᵀ s w es la fuerza interna de un campo de tensiones (`solver.internal_forces`), así
que **f_int(p m) es ∫ Bᵀ m p dV**: la fuerza de la presión de Zienkiewicz y Taylor, ec. (4.46),
pág. 106. Por eso no hace falta ninguna integral nueva:

- **la integral es la misma rutina** de fuerzas internas aplicada a la tensión (p, p, p, 0), con su
  término N/r en axisimetría;
- **se calcula una vez por fase, en Python y con la referencia** (`pore_force`), sobre los elementos
  activos, también con el motor de Rust. Entra en la carga total de la fase (`stage_load`), así
  que es el mismo número en las dos variantes;
- **un cambio de p entre fases es carga de esa fase** (cargas en totales, spec 001, D2). Dos fases
  con los mismos datos y la misma p no se resuelven otra vez (`same_data`, que mira también el agua);
- **las reacciones son las de las totales**: R = f_int(σ′) − f_ext − f_int(p m) = f_int(σ) − f_ext.

Con p uniforme, f_int(p m) es la presión sobre el contorno, ∮ N p n ds (teorema de la divergencia).
En un T6 de lados rectos B es lineal, y la regla de tres puntos lo integra exacto con p lineal. Lo
comprueba `tests/test_water_engine_v0031.py`.

**Las juntas** (spec 036, D2): f_int(p m) deja en las caras de una junta ∮ N p n ds; la junta lleva la
presión del terreno, ∫B_dᵀ(t_d − p n) dΓ (de Borst 2017, ec. 48), y su término de p entra en la carga
igual (`joint_water_force`), con la regla de Newton-Cotes de la junta: con p uniforme se anulan. **Los
elementos cortados por juntas XFEM**: sus puntos, en su sitio (`model_points`). Ver `juntas.md` y
`xfem.md`.

## El estado inicial: efectivas, sin sumar nada

**Las tensiones iniciales que recibe el motor son efectivas**, como todas las suyas, y el motor no les
suma nada (decisión de la propietaria del 2026-12-06, en la T3).

- **Con el peso desde cero** (sin tensión inicial), el esqueleto empieza sin tensión y la primera fase
  carga a la vez el peso total y la fuerza de la presión. El esqueleto lleva así el peso sumergido
  (Zienkiewicz y Taylor 2000, ecs. 4.45–4.46). En una columna elástica y con el nivel en la
  superficie, σ′h = ν/(1 − ν) σ′v, el K0 en efectivas de Davis y Selvadurai (2002), ec. (2.29),
  pág. 38: es la identidad 1 (`tests/test_water_identities_v0031.py`).
- **Con un campo**, el usuario lo da en totales, y el preproceso lo convierte, en un solo sitio:
  σ′₀ = σ₀ + p₁ m, con p₁ la presión de la primera fase, solo en los materiales que empiezan con
  campo (spec 010, parte B). La primera fase ve entonces el desequilibrio de las totales,
  f_ext − f_int(σ₀), igual que sin agua: un campo con agua da los mismos desplazamientos que sin ella,
  con las efectivas desplazadas en p. El campo gravitatorio con la superficie real (`TI-GRAV`, D6) se
  define directamente en efectivas.

**Lo que se encontró** (regla 6, reportado antes de corregir): el plan decía que el motor sumaba
p₁ m a toda tensión inicial. Con el peso desde cero, el esqueleto empezaba entonces traccionado a p.
En la columna (γ = 20, γw = 10, ν = 0.3) la base daba σ′h = +14.3 kPa, en tracción, en lugar de
K σ′v = −42.9. Es lo que hacen Griffiths y Lane (1999, pág. 397), que restan p de las totales del peso
total. No es el K0 en efectivas. En el SSR asociado el factor no debería depender de ello (pág. 390),
pero las tensiones elásticas y el SSR no asociado sí dependen.

## El peso de cada punto

Una fase puede dar un peso específico por punto de integración (`unit_weights`): el saturado bajo un
nivel freático y el natural encima (spec 010, D5). El nivel puede cortar un elemento y cambiar de una
fase a otra. La fuerza de masa se integra con la regla del elemento, como siempre (Zienkiewicz y
Taylor 2000, ec. 2.13b), con el peso de cada punto (`body_forces_at`). Si todos los puntos llevan el
peso del material, salen los mismos números que con el peso del material, bit a bit. El peso es
total (Griffiths y Lane 1999, pág. 397).

## El agua libre sobre un contorno (spec 041, D2)

Un nivel freático por encima del terreno carga el contorno con p = γw·máx(0, nivel(x) − y). El lado lleva el agua con
él (`EdgeLoad.water`: γw y la superficie libre), y el motor la integra exacta: parte el lado donde la superficie lo
corta o cambia de pendiente (`loads.water_breaks`) y pone diez puntos de Gauss en cada tramo (`stretch_forces`).
En un lado que el agua moja hasta una profundidad d, la resultante es ½ γw d² y pasa a d/3 del fondo. Hasta la v0.0.208
la presión se interpolaba entre los nudos del lado, y un lado con el punto medio seco no cargaba nada. Un lado cortado
por una junta XFEM carga cada parte con su tramo. Un lado mojado entero da los mismos bits que antes.

## Lo que no cambia

Sin agua (`pore_pressures` y `unit_weights` a `None`), todo es como antes, bit a bit. Con p = 0
explícito y el peso del material en cada punto, también (`TestNothingChanges`). El SSR no cambia: la
presión forma parte de la fase, y cada prueba la resuelve desde el estado de la anterior con su carga
(spec 009, D4). **Las presiones quedan fijas en todas las pruebas** (spec 010, RF-3 y D13). El
motor no toca `rust/`.
