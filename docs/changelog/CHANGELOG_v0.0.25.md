# OGR FEM2D v0.0.25

**Spec 008, T21: las zapatas desde el modelo, con la malla general (casos 013, 014 y 015).** En
`main`, con el «T21, adelante» de la propietaria del 2026-12-04.

## Por qué son casos nuevos

El plan pedía los casos 008 a 010 «desde el modelo, como los 005 a 007». El modelo guarda la malla
que le da el mallador general, y las zapatas de los casos 008 a 010 se midieron con una malla
estructurada que el mallador general no hace. Cambiar la malla de un caso es cambiar el caso (regla 9;
spec 004, D4), así que son tres casos nuevos, hermanos de aquellos:

| Caso | Hermano | Problema | Valor esperado | Tolerancia |
|---|---|---|---|---|
| 013 | 008 | Zapata en faja, Tresca | (2 + π) c | 2 % |
| 014 | 009 | Zapata en faja, φ = ψ = 20° | N_c c, N_c = 14.83 | 2 % |
| 015 | 010 | Zapata circular, axisimetría, φ = ψ = 20° | 20.1 c | 3 % |

## Escritos antes de medir (2026-12-05)

Cada caso tiene su `caso.md` y su `esperado.json` **antes de la primera medida**, en un commit propio:
la fuente, el valor esperado, la tolerancia, las dos comparaciones (la carga de la última fase y la
meseta), el dominio, el material, los factores de asiento y los ajustes del cálculo son los de su caso
hermano. La malla está a `null`, y los tres casos, en `PENDING`.

- **El modelo** (`tests/_cases_model.py`, `model_footing`): medio dominio con un vértice en el borde
  de la zapata; la superficie libre, los lados sujetos en x (el eje, en axisimetría, libre: lo sujeta
  el motor), el fondo con el defecto del contorno externo. La zapata, **un desplazamiento impuesto en
  y sobre su tramo, libre en x** (lisa), una fase por asiento en totales. El asiento de la fase k es
  f_k δ, con δ el asiento elástico del caso hermano con tres cifras (0.0191, 0.00402 y 0.00307 m): una
  escala, no una comparación. Los ajustes del cálculo, los de los estudios del caso 008, guardados en
  el modelo.
- **La malla**: el reparto de tamaños de la malla hermana, dicho con las ventanas del mallador
  general. Tres ventanas anidadas desde el eje y la superficie, con cota h hasta 1.5 m del borde de la
  zapata, 2 h hasta 6 m (4.5 m de profundidad) y 4 h hasta 15 m (9 m de profundidad), y 8 h después;
  la zapata, en piezas de h. Contada solo la geometría: 811, 2940 y 11488 elementos con h = 0.5, 0.25
  y 0.125 m (la hermana, 532, 1924 y 7696).
- **El estudio**: la familia h = 0.5, 0.25 y 0.125 m. El error de P_lim tiene que bajar al refinar, y
  la malla del caso es la primera que cumple la tolerancia y la meseta. Si ninguna cumple, o el error
  no baja, o no hay meseta, es un hallazgo y no se afloja la tolerancia.

`tests/test_cases_013_015_v0025.py` (5 tests), sin resolver nada: cada caso es el problema de su
hermano; el modelo es el caso; llega al motor como la zapata rígida y lisa (el asiento de la fase, en
totales y en y, en todos los nudos del tramo; libres en x menos la esquina del eje de simetría; el
lado y el fondo, sujetos); la presión es la suma de las reacciones entre el área; y un caso sin malla
no se construye. Mutaciones del constructor del modelo, 10 de 10 cazadas: la zapata rugosa; la
superficie sin liberar; el asiento hacia arriba; la segunda ventana con h; la presión de la circular
entre a; la presión con el otro signo; la cohesión en MPa; el eje sujeto en el modelo; los ajustes del
programa en lugar de los del caso; una fase menos.

## Lo que dio el estudio de malla (2026-12-05)

Las nueve corridas, por el modelo: construir el modelo del caso con su h, mallarlo con el mallador
general, traducirlo a la entrada del motor y resolverlo con Rust
(`comprobaciones/estudio_zapatas_modelo.py`; las salidas, en `comprobaciones/estudios_2026-12-05/`).

| h (elementos) | 013, Tresca (2 %) | 014, c–φ (2 %) | 015, circular (3 %) |
|---|---|---|---|
| 0.5 m (811) | **+1.884 %** | +2.279 % | +7.377 % |
| 0.25 m (2940) | no llega: no converge en 24 δ (1.0109 P_lim en 16 δ) | **+1.182 %** | +3.247 % |
| 0.125 m (11488) | no llega: no converge en 6 δ (1.0045 P_lim en 4 δ) | no llega: no converge en 6 δ (1.0042 P_lim en 4 δ) | **+1.287 %** |

En negrita, la malla de cada caso: la primera que cumple su tolerancia y la meseta, como estaba
escrito. Las mesetas, entre 0.000 % y 0.065 %. Donde las mallas convergen el error baja siempre al
refinar (en 4 δ: 1.81, 1.05 y 0.45 % en el 013; 2.23, 1.17 y 0.42 % en el 014).

**Lo que se encontró:**

- **La malla general da menos error que la estructurada de los casos hermanos con el mismo tamaño**:
  +1.88 % frente a +2.71 % (008, h = 0.5); +1.18 % frente a +1.47 % (009, h = 0.25); +1.29 % frente a
  +2.07 % (010, h = 0.125). Tiene una vez y media sus elementos, y los tiene iguales alrededor del
  borde de la zapata.
- **En las zapatas en faja las mallas finas no llegan a la última fase**: con la curva ya en su
  meseta, un incremento no converge (013 con 0.25 m en 24 δ y con 0.125 m en 6 δ; 014 con 0.125 m en
  6 δ). Les pasaba igual a las mallas de 0.125 m de los casos 008 y 009: es la robustez del solver
  sobre la meseta de colapso, hallazgo conocido que está en la spec 011. La circular llega con las
  tres.
- **El caso 013 cumple con poco margen**: +1.884 % frente al 2 %. Su malla es la de 0.5 m porque es la
  primera que cumple y la única de su familia que llega a 32 δ; la de 0.25 m daría +1.09 % si llegara.
  Queda dicho en el caso: un cambio del motor que mueva esa carga una décima lo sacaría de la
  tolerancia.

## Los modelos y el banco

Cada caso tiene ya su `modelo.ogrfem2d`, con su malla: es el que sale de construirlo con
`tests/_cases_model.py` y mallarlo, y el que el programa escribe al leerlo y volverlo a guardar. Se
abren desde Ayuda › Casos de validación, como los de los casos 005 a 007.

Los tres se miden **en el banco** (`validacion/banco.py`, `run_model_footing`), que abre el modelo, lo
traduce y lo resuelve. **El banco con los tres, desde sus archivos: 3 de 3 cumplen**, con los números
del estudio (+1.884 %, +1.182 % y +1.287 %), en un minuto, ocho minutos y cincuenta y dos
(`comprobaciones/estudios_2026-12-05/banco_013_015.txt`). `PENDING` vuelve a estar vacío. En la suite queda lo barato (`tests/test_cases_013_015_v0025.py`, 12 tests): el archivo
es el que se construye y el que el programa escribe; el banco los corre con su función; en una malla
gruesa el banco dice que no cumplen, y una curva que se queda corta no cumple nada; y Rust da lo de la
referencia. Mutaciones de esta parte, 4 de 4 cazadas: el corredor de un caso, el de los casos sin
modelo; una curva corta dada por entera; la malla de un caso, otra de su familia; un valor de su
archivo, cambiado.

## El cierre de las tareas de la spec 008

Con la T21 están hechas todas las tareas, y los criterios de finalización de `spec.md`, marcados. El
barrido de las reglas 7 y 12 está en el changelog v0.0.22; el repaso de los requisitos uno a uno, en
el v0.0.23 (de él salieron el informe y el fallo de la interpretación con Hoek-Brown). La hoja de ruta
y el plan de desarrollo dicen lo que salió distinto de lo previsto. **Queda que la propietaria cierre
la spec.**

Lo que la spec deja para otras: la robustez del solver sobre la meseta de colapso con mallas finas y
con flujo no asociado (spec 011); el coste por iteración de Rust, de un 5 a un 8 % por encima del de
antes de la spec, aceptado; y dos tests de la interfaz que alguna vez fallan por tiempo en la CI
(`test_an_edit_while_calculating` y el primer dibujo del caso 005), dichos y sin tocar.

## El cierre: la spec 008, cerrada (2026-12-05)

Subida a petición de la propietaria, con la v0.0.24 (`fe26f10`, `b5656a6` y `9bd87f6`). La CI de
`9bd87f6` (run 47494514842), en verde en las tres plataformas.

**La propietaria da la spec por cerrada.** Lo que se decidió con ella durante la spec y no estaba
en D1–D16:

- la caída frágil la decide el solver y no la ley (D5 bis), y los huecos frágiles se validan con
  la simetría axial impuesta (casos 011 y 012, enmendados después de medir);
- la malla de 128 elementos de esos dos casos: la primera que cumple caigan donde caigan sus
  bordes, y no la primera que cumple de una familia anidada;
- Hoek-Brown en axisimetría, abierto a un modelo (D12 enmendada);
- los casos que tardan (009 y 010, y con ellos los 013 a 015), medidos en el banco y no en la
  suite;
- las zapatas desde el modelo, como tres casos nuevos (013 a 015) y no como los 008 a 010 con
  otra malla;
- el coste de la llamada por iteración de Rust, aceptado de un 5 a un 8 % por encima del de antes
  de la spec.

Lo que la spec deja abierto, y dónde queda:

- **La convergencia sobre la meseta de colapso con flujo asociado.** Las zapatas en faja con
  mallas finas no llegan a su última fase (casos 008 y 009 con 0.125 m; 013 con 0.25 y 0.125 m;
  014 con 0.125 m). Los changelog y las tareas de esta spec lo daban por «de la spec 011», y **el
  borrador de la 011 no lo tenía**: su ampliación es la robustez con flujo no asociado (ψ < φ), y
  su RF-12 deja el flujo asociado como está. Ahora está en su lista de lo que hay que reevaluar
  antes de abrirla, como algo por decidir.
- **El resultado frágil depende de la malla**, y un material con valores residuales no tiene
  solución única: al borrador de la spec 009, que reduce la resistencia de esas leyes, en la misma
  lista.
- **Cuántos incrementos repitió la caída frágil** no sale junto al resultado (changelog v0.0.22):
  anotado, sin hacer.
- **El caso 013 cumple con poco margen** (+1.884 % de un 2 %): su malla es la única de su familia
  que llega a la última fase.
- **Dos tests de la interfaz que alguna vez fallan por tiempo en la CI**
  (`test_an_edit_while_calculating` y el primer dibujo del caso 005): dichos y sin tocar. No han
  fallado en las cuatro corridas de la CI del 4 y el 5 de diciembre.
