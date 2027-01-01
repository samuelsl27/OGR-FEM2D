# Spec 053 — La junta que se abre y se cierra

> **Cerrada por la propietaria el 2027-01-01** («Sí, ciérrala»), con la CI en verde en Linux, Windows y macOS
> (corrida 53135477939, commit `3ee3177`).
>
> **Aprobada por la propietaria el 2026-12-30**, con D1 a D16 como se recomendaban. Ese día decidió primero que una
> junta abierta no resista y recuerde su hueco, que la cohesión vuelva al cerrarse y hacerlo en una spec propia;
> después aprobó el resto. **Programada el 2026-12-31 (v0.0.196)**, con los PR 8 y 9 ya fusionados (D15); lo que se
> midió, en `tasks.md` y en `CHANGELOG_v0.0.196.md`.
>
> Recoge [015-12](../../pendientes.md#p-015-12), «El huelgo (gap) de una junta abierta», cerrada sin hacer el
> 2026-12-17 porque ninguna fuente leída daba una ley de huelgo. Ya las hay (abajo, «Las fuentes»).
>
> La evaluación de la que sale, con las opciones que se descartaron, está en `evaluacion.md`.

## Revisión del 2026-12-30

### Lo que hay hoy en el código (v0.0.190)

- **La ley** es `update_point`, en `engine/reference/joint.py`. Mohr-Coulomb es la plasticidad de Lourenço (1996),
  §4.2, con las resistencias fijas (h = 0). Las dos variantes del motor usan esta misma (015, D13).
- **Al abrirse, no guarda el hueco.** La abertura es deformación plástica. Si el movimiento se invierte, la junta toma
  compresión en seguida, aunque las caras sigan separadas. Lo dicen el módulo y `docs/motor/juntas.md`.
- **Abierta, sigue resistiendo.** El punto acaba en σn = σt y |τ| ≤ c − σt tan φ. Con σt = 0 transmite hasta c sin
  contacto; con σt > 0, además, sigue tirando con σt. `docs/motor/juntas.md` no lo dice.
- **El estado de un par** tiene siete casillas: σn, τ, marca, δn, δs, deslizamiento plástico y modo. Las siete se
  guardan en `states`, en el `.h5` (`results/store.py`, `_write_joints`).
- **El informe** pone, junto al resultado, «juntas: abiertas a tracción», «sin tracción y sin rigidez normal». No habla
  del corte. El diálogo de las propiedades dice en inglés que «an open joint carries no traction».
- **Los enlaces de la 016 ya recuerdan su holgura** (`docs/motor/interfaz.md`: «la holgura no es plasticidad»).

### Lo medido

En un prototipo fuera del repositorio, con la v0.0.189. Las tablas enteras, en `evaluacion.md`.

- **El factor de seguridad sale alto.** Un bloque de 4 m de base, con c = 50 kPa y φ = 30°, que levanta parte de la
  base: el SSR da hoy entre un 9 y un 34 % más que la cuenta a mano que solo admite cohesión en la parte comprimida.
  Con la ley nueva queda a menos del 1 %.
- **Al descargar, la junta queda mal.** El bloque empujado y soltado conserva el 35 % del giro, y su base queda a
  180 / 56 / 153 kPa en vez de a 100.
- **Con σt = 50 kPa pasa lo mismo**: hoy F = 1.787; a mano, 1.524; con la ley nueva, 1.534.
- **Ningún caso del banco abre una junta** en un estado convergido, y por eso no avisaba. Sin medir: el 037 (su SSR,
  [016-02](../../pendientes.md#p-016-02)). El 093 con la ley nueva se midió en T1: pasa igual.
- **Dos tests de la ley en un punto cambian** (D13). La evaluación decía que ninguno; se comprobó después.
- **El programa de referencia hace lo mismo que FEM2D hoy**: el ciclo da los mismos valores en su versión 3D. En su
  versión 2D no se ha probado. Donde algo se abra, la ley nueva se separará de él.

### Lo medido en T1

El 2026-12-30, con el prototipo y sin tocar el código. Los números enteros, en `comprobaciones/medidas_t1.txt`; las
cuentas a mano, en `comprobaciones/bloque_a_mano.py`. **No cambia ninguna decisión.**

- **La caída no depende del camino** (D6). Tres mallas, 5, 10 y 40 pasos y el empuje hasta cerca del vuelco: entre
  números de pasos, la tensión de un par cambia como mucho 4·10⁻⁶ kPa. Con la malla fina el bloque desliza a 303.45
  kN/m; a mano, a 303.39.
- **En dinámica, el hueco hace falta.** Un bloque lanzado hacia arriba sube 12.69 mm y vuelve a tocar a los 102.0 ms,
  como en el tiro vertical (101.94). **Con la ley de hoy se queda colgado en el aire**, porque la junta toma compresión
  en cuanto empieza a bajar.
- **Con agua en la junta** el bloque cuadra con la cuenta en efectivas, y al soltarlo vuelve a 70 kPa; hoy queda en
  174.5 en el borde.
- **El 093 pasa igual**, sin que se abra ningún par.
- **El 037 no mejora ni empeora.** Su test solo comprueba geometría. En las reproducciones, las dos leyes se paran en el
  mismo punto, y no es porque se abra la junta. Su SSR sigue sin medir (016-02 y 038-02).

### Las fuentes

- **Cerfontaine y otros (2015)**, §3.1, ecs. 2, 5 y 6 (págs. 9 y 10 del manuscrito aceptado): contacto con función de
  hueco y penalización; mientras hay hueco no hay presión, y sin contacto tampoco corte (pág. 11, fig. 7). Es la ley que
  pedía 015-12. **Su criterio no tiene cohesión** (ec. 10, ‖τ‖ − μ p): no dice qué pasa con ella.
- **Wells (2001)**, tesis, págs. 18–20: guarda el mayor salto, descarga hacia el origen y recupera toda la rigidez al
  cerrarse. Ya está en la bibliografía (`12_XFEM_y_discontinuidades`).
- **Lourenço (1996)**, tesis, §4.2.4, págs. 56–58, ecs. 4.27–4.32: la tracción y la cohesión se pierden juntas, porque
  vienen de la misma adherencia. La 015 dejó las resistencias fijas; la cohesión de la junta abierta sale de esa
  simplificación, no de la fuente. Él avisa de que el acoplamiento es un razonamiento físico, sin ensayos que lo
  prueben.
- **USACE, EM 1110-2-2100 (2005)**, §5-2.c y ec. 5-3, pág. 5-2: en una base que se levanta, la cohesión solo cuenta en
  la longitud comprimida.
- **FERC, guía de presas de gravedad**, cap. 3, §3-4.3.4, pág. 3-18: donde la tensión normal es nula y se duda de la
  cohesión, rebajar ahí la rigidez a corte o usar elementos de hueco y rozamiento.
- Lo citado de Cerfontaine, el USACE y la FERC se comprobó en su página en T1. Los tres documentos
  están ya en la bibliografía de FEM2D (`08_Juntas_e_interfaces`).
- **Sin leer**: Goodman, Taylor y Brekke (1968); Day y Potts (1994); Oliveira y Lourenço (2004).
- **Ninguna fuente leída zanja si la cohesión vuelve al cerrarse.** Es decisión de la propietaria (D5).

### Decisiones

**La ley**

- **D1. Abierta, no resiste nada** *(decidido, 2026-12-30)*. σn = 0, τ = 0 y ninguna rigidez, mientras quede hueco.
- **D2. Recuerda el hueco** *(decidido, 2026-12-30)*. El estado de un par gana una casilla, el hueco g ≥ 0, una
  longitud. La compresión vuelve cuando las caras se tocan, y no antes.
- **D3. Es el comportamiento de la ley** *(aprobado, 2026-12-30)*, sin casilla para elegir la antigua. Dos leyes
  obligarían a probar y explicar las dos, y quien no conociera la casilla podría quedarse con la insegura.
  *Alternativa*: una opción en la propiedad de la junta, con la ley nueva por defecto, para repetir resultados
  anteriores.
- **D4. Con σt > 0, al llegar a σt la junta se abre y su tracción cae a 0** *(aprobado, 2026-12-30)*. Hoy sigue tirando
  con σt aunque se separe. **Cambia una parte de la D4 de la 015**, elegida por la propietaria («el corte a tracción es
  perfectamente plástico»). No estaba en la evaluación. Con σt = 0, el valor por defecto, no cambia nada.
  - *Alternativa*: dejar σt como está y quitar solo el corte. La junta abierta seguiría tirando con σt.
- **D5. Al tocarse, la resistencia vuelve** *(decidido, 2026-12-30)*: c, φ y también σt, para que la regla sea una
  sola. Con residual, el par ya marcado sigue con (c_r, φ_r, σt_r): quien quiera que la cohesión se
  pierda pone una residual con c = 0, como hoy.
  - *Alternativa para σt*: que no vuelva. Necesita otra marca en el estado.
- **D6. La caída va dentro de la ley, en el mismo escalón.** No se marca el par ni se repite el escalón, como sí se
  hace con la residual (015, D7). **Confirmada en T1**: con
  tres mallas y la carga hasta cerca del vuelco, el resultado no depende de los pasos.
  - *Alternativa descartada*: marcar y repetir, como la 008 (D5 bis). Solo hacía falta si dependía del camino.
- **D7. En el escalón en que se cierra, cuenta todo su deslizamiento.** La ley integra el escalón entero de una vez
  (retorno hacia atrás), como en el resto del motor. Si en un mismo escalón la junta desliza abierta y luego se cierra,
  parte de ese deslizamiento da corte. Con más pasos el efecto baja. Se dice en la documentación.
- **D8. Lo que no cambia**: la junta elástica, la que aún no desliza («desliza desde la fase») y la que tiene kn = 0,
  que no tiene contacto que perder. En Barton-Bandis solo entra el hueco, porque abierta ya no resistía.

**El alcance**

- **D9. A quién llega**: a todo lo que usa esta ley. Las juntas y las redes, las interfaces de los revestimientos, el
  fuste de los pilotes, las caras de los geosintéticos y las juntas XFEM.
- **D10. El SSR no cambia de reglas** (015, D11). Cada ensayo parte del hueco que haya al empezar la fase.

**Lo que se guarda y lo que se ve**

- **D11. `states` pasa de siete a ocho columnas**; la versión del formato no cambia, como en otras ampliaciones. Un
  `.h5` anterior se lee con hueco 0. `values`, lo que se consulta y se dibuja, queda igual.
  - Los resultados anteriores siguen siendo «válidos», porque el modelo no cambia. El programa ya dice qué versión los
    escribió (`results/calculate.py`, `other_version`). El changelog dirá que se recalculen los que tengan juntas
    abiertas.
- **D12. Los textos.** «Sin tracción y sin rigidez normal» pasa a decir que abierta no lleva tracción ni corte y que
  recuerda su hueco, con su fuente. La frase del diálogo pasa a ser cierta y se queda. `docs/motor/juntas.md`,
  `docs/motor/interfaz.md` y `docs/resultados/formato.md`, al día; la ayuda, donde lo mencione. Todo, en los dos
  idiomas.

**La validación y el orden**

- **D13. Dos tests cambian** *(aprobado, 2026-12-30)*, los dos de `tests/test_joints_engine_v0053.py`:
  - `test_mohr_coulomb_is_that_of_lourenco` exige que el punto abierto quede en σt con hasta c − σt tan φ. Pasará a
    exigir tracción nula; el retorno de Coulomb y los puntos cerrados, como están.
  - `test_every_setting_moves_the_number` deja de ver σt_r, porque su camino abre la junta. Gana un paso con un par
    marcado y una tracción menor que σt_r, donde ese ajuste sí mueve el número.
- **D14. Cuatro casos nuevos** (abajo, «Validación numérica»), porque ninguno de los de hoy abre una junta.
- **D15. El orden**: después de los PR 8 y 9, que tocan las juntas XFEM y el SSR con juntas. No depende de la 042. La
  [045](../../features/045-leyes-de-python-a-rust/spec.md) lleva a Rust la ley del plano de la roca diaclasada, no la de estas
  juntas (su D7): no se cruzan.
- **D16. Lo que no se toca**: OGR-Core, OGR-GUI, OGR Slip2D y el crate de Rust.

## Contexto y objetivo

Una junta entre un muro y su cimiento, o entre un revestimiento y el terreno, se abre cuando la carga la descomprime.
Lo abierto no puede resistir, y si la carga se invierte no vuelve a trabajar hasta que las caras se tocan. Hoy FEM2D
le deja la cohesión y olvida el hueco. El error va del lado inseguro: el factor de seguridad sale alto, y nada lo avisa.

## Usuarios / actores

- El ingeniero que calcula muros, presas pequeñas, pantallas, revestimientos o bloques sobre juntas.
- Quien compara con cuentas a mano de vuelco y deslizamiento.
- El agente que usa el programa por su API.

## Historias de usuario

- H1: Como ingeniero quiero que la parte de la base que se levanta no resista, para que el factor de seguridad no
  salga alto.
- H2: Como ingeniero quiero descargar y volver a cargar una junta abierta, para seguir las fases de una obra.
- H3: Como lector del informe quiero saber qué hace una junta abierta, para juzgar el resultado.

## Requisitos funcionales (EARS)

- RF-1: MIENTRAS un par tiene hueco, EL SISTEMA le da σn = 0, τ = 0 y rigidez nula (D1).
- RF-2: CUANDO un par llega a su resistencia a tracción, EL SISTEMA lo abre y su tracción y su corte caen a 0 (D4).
- RF-3: CUANDO el movimiento de un par abierto se invierte, EL SISTEMA no le da compresión hasta que el hueco se
  cierra (D2).
- RF-4: CUANDO el hueco se cierra, EL SISTEMA le devuelve la resistencia de pico, o la residual si está marcado (D5).
- RF-5: EL SISTEMA pasa el hueco de una fase a la siguiente y a los ensayos del SSR (D10).
- RF-6: EL SISTEMA guarda el hueco en `states`. SI el archivo es anterior, ENTONCES lo lee con hueco 0 (D11).
- RF-7: EL SISTEMA dice junto al resultado qué hace una junta abierta (D12, regla 12).
- RF-8: SI la junta es elástica, no desliza todavía o tiene kn = 0, ENTONCES EL SISTEMA da los números de hoy (D8).

## Validación numérica

La geometría de los tres últimos: un bloque casi rígido de 4 m de base y 2 m de alto sobre una junta horizontal, con
N = 400 kN/m y un empuje H en la cara de arriba; kn = ks = 10⁶ kPa/m, T6, 41 nudos en la junta.

- **El ciclo, en un punto** (regla 8) y en un modelo de dos bloques: comprimir, cortar, abrir, cortar abierta, cerrar,
  comprimir y cortar. Los valores salen a mano de la ley (`evaluacion.md`, §3). La tracción nula con hueco, de
  Cerfontaine y otros (2015).
- **Empujar y soltar** (H = ±240 kN/m, c = 200 kPa): contacto sin tracción de un bloque rígido. Base uniforme a
  100 kPa al soltar; 333 kPa de compresión máxima al empujar.
- **El factor de seguridad del bloque** (c = 50 kPa, φ = 30°), con H = 120, 180, 240 y 280 kN/m:
  F = (c L + N tan φ)/H, con L la longitud comprimida (EM 1110-2-2100, ec. 5-3). A mano: 3.591, 2.200, 1.462 y 1.146.
- **El bloque con σt > 0** (H = 240 kN/m): la punta de la grieta está a σt y más allá no hay tracción, así que L − σt
  L²/(2N) = 3 (B/2 − e), con e el brazo de la resultante. Deducción propia, comprobada por otro camino en T1
  (`comprobaciones/bloque_a_mano.py`). Con σt = 20 y 50 kPa, L = 2.564 y 2.940 m y la compresión máxima es 332.0 y
  322.1 kPa. El prototipo da 332.3 y 321.6, con la grieta acabando entre los dos nudos que le tocan.

**Las tolerancias se escriben en T2, antes de medir con el programa.** Se propone sacarlas de la malla: la longitud
abierta no se conoce mejor que la separación entre nudos (0.1 m), y F, además, mejor que la tolerancia de su búsqueda.

**El banco no debe cambiar.** Se corre entero, con el 037 y el 093.

## Requisitos no funcionales

- El tiempo de los casos con juntas que no se abren, el de hoy.
- Con juntas que se abren, medido y escrito en el changelog. En el bloque del SSR el prototipo tardó entre 14 y 19 s,
  y la ley de hoy, 19 s; con la malla fina, una primera versión tardó 65 s frente a 18 s, con otros cálculos a la vez.

## Casos límite

- Una junta abierta de lado a lado: la pieza queda suelta o la tangente singular. El programa ya lo dice; ahora
  llegará antes, porque la cohesión no la sujeta.
- c = 0 y σt = 0: la tracción abierta ya era nula. Solo cambia el hueco.
- Una junta que entra en un terreno a tracción: se abre en el primer escalón, y su hueco es el de esa tracción, σn/kn.
- Un escalón que abre y cierra, o que cierra y desliza (D7).
- Un par en la punta cerrada de una junta: no tiene salto y nunca se abre.
- Una junta que sale de la fase y vuelve entra con hueco 0, como hoy entra con saltos nulos (015, D5 y D7).
- Una fase dinámica: el par que se cierra choca contra su rigidez kn y rebota sin perder energía. Medido en T1.
- Agua en la junta (036, D2): la ley va en efectivas y la presión empuja las caras, abierta o cerrada. Medido en T1 con
  presión uniforme.

## Fuera de alcance

- **Las juntas ubicuas de la roca diaclasada** (025). Su ley, `jointed_rock.py`, también conserva c al abrirse y no
  recuerda el hueco. Es otra ley, repartida en el volumen. Se propone como entrada nueva de `pendientes.md`.
- **La cohesión que se degrada poco a poco** (el ablandamiento de Lourenço).
- **La dilatancia de una junta que desliza abierta**: sin contacto no dilata.
- **El agua que corre por la junta abierta**, y su conductividad según la abertura.
- **El choque con amortiguamiento** al cerrarse en dinámica.

## Criterios de finalización

- [x] Todos los RF con su test en verde
- [x] Los cuatro casos nuevos dentro de sus tolerancias
- [x] El banco entero, sin cambios
- [x] Todo texto nuevo o cambiado con traducción española
- [x] La documentación del motor dice qué hace la junta abierta, con su fuente
- [x] 015-12 marcada en `spec/pendientes.md`, y lo que queda fuera, anotado allí
- [x] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

Ninguna. Las tres que había las resolvió la propietaria el 2026-12-30, como se recomendaban: con σt > 0 la tracción cae
a 0 al abrirse y vuelve al cerrarse (D4 y D5, que cambian parte de la D4 de la 015); sin opción para la ley antigua
(D3); y el OK para cambiar los dos tests de D13.
