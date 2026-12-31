# Evaluación — Spec 053, la junta que se abre y se cierra

> **Evaluación del 2026-12-30**, la que llevó a la spec. Todo se calculó en una copia de la v0.0.189 fuera del
> repositorio, con leyes de prueba. Los guiones no están aquí: los casos se rehacen con el programa (T1, T2 y T9).
>
> **Decidido por la propietaria ese día**: abierta no resiste y recuerda su hueco (opciones B y C); la cohesión vuelve
> al cerrarse; en una spec propia, y no en la 042 como se recomendaba aquí. Después aprobó la spec entera. Lo medido
> desde entonces (la caída, la dinámica, el agua, el 037 y el 093), en `comprobaciones/medidas_t1.txt`.

## 1. En resumen

La ley de hoy tiene dos efectos cuando una junta de Mohr-Coulomb se abre:

1. **No recuerda cuánto se abrió.** Al invertirse el movimiento toma compresión en seguida, aunque quede hueco.
2. **Abierta conserva la cohesión.** Transmite hasta c sin que haya contacto.

El segundo pesa más, porque no necesita ningún ciclo: basta con que la junta se abra una vez. En un bloque que levanta
parte de su base, el factor de seguridad sale entre un 9 y un 34 % por encima de la cuenta a mano que solo admite
cohesión en la parte comprimida (§4).

**Ningún caso del banco cambia**, porque en ninguno queda una junta abierta. Por eso el banco no avisaba.

**Recomendación:** cambiar la ley para que una junta abierta no resista nada y recuerde su hueco (opciones B y C juntas),
dentro de la spec 042, que ya trata de juntas y sigue en borrador. La cohesión vuelve al cerrarse, salvo que la junta
tenga una residual que diga otra cosa.

## 2. Lo que ya estaba decidido

- **D4 de la spec 015** (elegida por la propietaria): «Abierta, sin tracción», sin factor de rigidez. No habla del corte ni de la
  cohesión de la junta abierta, ni de qué pasa al cerrarse.
- **El efecto 1 sí se le planteó.** Es la entrada **015-12** de `spec/pendientes.md`, «El huelgo (gap) de una junta
  abierta», que cerró sin hacer el 2026-12-17. El motivo escrito es que ninguna fuente leída daba una ley de huelgo.
  Ahora sí hay fuentes (§6), así que ese motivo ha caído.
- **El efecto 2 no consta en ningún sitio.** `docs/motor/juntas.md` explica el efecto 1 y no menciona la cohesión.
  Además, el diálogo de propiedades dice en inglés «an open joint carries no traction» (`gui/dialogs/joints.py:152`). Si
  se entiende como el vector de tensión completo, con c > 0 no es cierto. En español, «no transmite tracción», lo es solo con σt = 0.
- **Los enlaces de la spec 016 ya hacen lo contrario**: la punta de un pilote que se levanta recupera su apoyo cuando
  vuelve a su sitio (`engine/reference/link.py:22-25`; `docs/motor/interfaz.md:52`, «la holgura no es plasticidad»).
- **En SupraBlock e InfraBlock** la propietaria confirmó el 2026-12-25 que una junta abierta no resiste, ni por cohesión.

## 3. El ciclo, repetido

kn = ks = 10⁷ kPa/m, c = 10 kPa, φ = 30°, tracción 0, ψ = 0. Tensiones en kPa, desplazamientos impuestos en mm.

| ux | uz | Qué pasa | Compresión hoy | Compresión con hueco | Corte hoy, c sin residual | Corte hoy, residual c 0 y φ 30° | Corte hoy, Barton-Bandis | Corte si abierta no resiste y recuerda el hueco |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | −0.3 | se comprime | 3000 | 3000 | 0 | 0 | 0 | 0 |
| 0.1 | −0.3 | corte elástico | 3000 | 3000 | 1000 | 1000 | 1000 | 1000 |
| 0.25 | −0.3 | más corte | 3000 | 3000 | 1742.1 | 1732.1 | 2500 | 1742.1 |
| 0.25 | +0.1 | **se abre** | 0 | 0 | **10** | 0 | 0 | 0 |
| 0.5 | +0.1 | corta abierta | 0 | 0 | **10** | 0 | 0 | 0 |
| 0.5 | −0.1 | se cierra | **2000** | 1000 | 10 | 0 | 0 | 0 |
| 0.5 | −0.3 | se comprime | **4000** | 3000 | 10 | 0 | 0 | 0 |
| 0.55 | −0.3 | corta | 4000 | 3000 | 510 | 500 | 500 | 500 |
| 0.7 | −0.3 | corta | 4000 | 3000 | 2010 | 2000 | 2000 | 1742.1 |
| 0.7 | −0.6 | más compresión | **7000** | 6000 | 2010 | 2000 | 2000 | 1742.1 |

- Barton-Bandis: JRC 10, JCS 100 MPa, φr 30°. Con su residual da los mismos valores hoy.
- Con residual de c = 5 kPa y φ = 20°, la junta abierta transmite 5 kPa: el efecto 2 depende de la cohesión vigente.
- **Los dos motores coinciden.** La ley de las juntas solo existe en Python (D13 de la spec 015), y las dos variantes usan
  la misma. En un modelo de dos bloques la diferencia entre ellas es 0, y con el punto suelto, menos de 10⁻¹² kPa.
- **El programa de referencia hace lo mismo que FEM2D**: en su versión 3D, este ciclo dio los mismos valores.
  Cambiar la ley nos separaría de él en los modelos donde algo se abra. No se ha probado en su versión 2D.

Las dos correcciones van unidas. Si solo se quita la cohesión, los 10 kPa reaparecen en el quinto paso, al deslizar sin
abrirse más: sin guardar el hueco, la ley no sabe que sigue abierta.

## 4. Cuánto importa: un bloque con solución a mano

Bloque casi rígido de 4 m de base y 2 m de alto sobre una junta, con N = 400 kN/m y un empuje H en la cara de arriba;
kn = ks = 10⁶ kPa/m.

**Factor de seguridad con c = 50 kPa y φ = 30°** (reducción de resistencia, tolerancia 0.01, 41 nudos en la junta):

| H (kN/m) | Base comprimida (m) | FEM2D hoy | A mano, c en toda la base | Abierta no resiste | A mano, c solo en lo comprimido | Exceso de hoy sobre la última cuenta |
|---:|---:|---:|---:|---:|---:|---:|
| 120 | 4.00 | 3.588 | 3.591 | 3.588 | 3.591 | 0 |
| 180 | 3.30 | 2.389 | 2.394 | 2.214 | 2.200 | +9 % |
| 240 | 2.40 | 1.794 | 1.796 | 1.469 | 1.462 | +23 % |
| 280 | 1.80 | 1.535 | 1.539 | 1.144 | 1.146 | +34 % |

A mano: F = (c·L + N·tan φ)/H, con e = 2H/N y L = 3(2 − e) cuando e pasa de B/6 (en metros, con B = 4). Es la ecuación 5-3 del manual
EM 1110-2-2100, que además prohíbe contar la cohesión donde la base no está comprimida (§6). Con malla el doble de fina
y H = 240 salen 1.794 y 1.4625.

Hoy se puede evitar poniendo una residual con c = 0, pero se paga: la residual también se activa al deslizar, y con
H = 240 el factor baja a 1.031.

**Tensiones al empujar y soltar** (c = 200 kPa, H = ±240 kN/m). Compresión en kPa, borde izquierdo / centro / derecho:

| Fase | Hoy | Con hueco | Solución de contacto sin tracción |
|---|---|---|---|
| Peso | 100 / 100 / 100 | igual | 100 uniforme |
| Empuje | 0 / 56 / 334 | igual | máxima 333 |
| Se quita el empuje | **180 / 56 / 153** | 100 / 100 / 100 | 100 uniforme |
| Empuje contrario | **369** / 50 / 0 | 334 / 56 / 0 | máxima 333 |
| Se quita | **189 / 50 / 180** | 100 / 100 / 100 | 100 uniforme |

Hoy el bloque se queda inclinado al soltarlo, con el 35 % del giro que tuvo. Mientras la carga solo crece, el efecto 1
no se nota.

**Con resistencia a tracción mayor que 0** (añadido el 2026-12-30, tras la decisión). Hoy la junta abierta sigue tirando
con σt. Si al abrirse su tracción cae a 0, en el mismo bloque con H = 240 kN/m:

| σt (kPa) | Contacto a mano (m) | Contacto hoy (m) | Contacto con la caída (m) | F a mano | F hoy | F con la caída |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 2.400 | 2.4 a 2.5 | 2.4 a 2.5 | 1.462 | 1.794 | 1.469 |
| 20 | 2.564 | 3.0 a 3.1 | 2.5 a 2.6 | 1.484 | sin medir | 1.497 |
| 50 | 2.940 | 3.6 a 3.7 | 2.9 a 3.0 | 1.524 | 1.787 | 1.534 |

El contacto se da entre dos nudos vecinos. Con la caída sale igual con 5, 10 y 40 pasos. A mano:
L − σt·L²/(2N) = 3·(B/2 − e), con σt/F en el factor de seguridad.

## 5. Casos y ejemplos afectados

| Dónde | ¿Se abre alguna junta? | Cambio |
|---|---|---|
| Banco: 031, 032, 036, 082, 083, 092 y 093 (b, c), con ley plástica | No, en ningún estado convergido | Ninguno. Con la ley nueva pasan todos igual; el 093 (b, c) se repitió después, en T1 |
| Banco: 030, 033, 035, 081, 094 y 093 (a) | Juntas elásticas | No les afecta |
| Banco: 090 | Junta térmica, sin mecánica | No le afecta |
| Banco: 037 | Su test solo comprueba geometría. Su SSR no está medido (016-02) | Ninguno en el banco. En las reproducciones, medidas en T1, las dos leyes se paran en el mismo punto (038-02) |
| Los demás casos y los tres tutoriales | No tienen juntas | Ninguno |
| Pruebas de juntas, interfaces, XFEM, agua y calor, en modelos | No | Ninguno |
| Pruebas de la ley en un punto (`test_joints_engine_v0053`) | Sí | **Dos de 15 cambian**: una exige la tracción de Lourenço en el punto abierto; la otra deja de ver la tracción residual. *Corregido el 2026-12-30: antes decía que ninguna* |
| Ejemplo del corte directo con dilatancia 10°, fuera del repositorio | **Sí, un par del extremo, y se cierra** | Ese par: 6000 → 3025 kPa. La media de σn, −1.4 %; el corte final, +0.15 % |
| Su variante con el desplazamiento solo arriba | Sí, 4 de 12 pares | Tensiones casi iguales; sin cohesión en lo abierto, el corte medio baja de 50 a 47 kPa |
| Muros por niveles y terraplenes reforzados, fuera del repositorio | **No se sabe**: no hay tensiones guardadas en lo que se pudo mirar | Sin medir |

Donde más debería notarse, y no está medido: bases de muros y presas que se levantan, pantallas y revestimientos que se
separan del terreno, fases con descarga y recarga, y cálculos dinámicos. Los revestimientos y los pilotes usan la misma
ley, así que el cambio también los alcanza.

## 6. Qué dicen las fuentes

**A favor de la ley de hoy**
- **Lourenço (1996), §4.2, ecs. 4.5-4.6**: la abertura es plástica, o sea permanente. De ahí sale el efecto 1. Pero la
  misma tesis (§4.2.4, págs. 56-58, ecs. 4.27-4.32) hace que tracción y cohesión se pierdan juntas, porque las dos vienen
  de la misma adherencia; su superficie residual pasa por el origen. FEM2D dejó las resistencias fijas (h = 0): **el
  efecto 2 viene de esa simplificación, no de la fuente**. Lourenço avisa de que el acoplamiento es un razonamiento
  físico, sin ensayos mixtos que lo prueben.

**A favor de recordar el hueco**
- **Cerfontaine y otros (2015)**, ecs. 2, 5 y 6: ley de contacto con función de hueco (no hay presión mientras haya
  hueco), con penalización, y corte nulo donde se pierde el contacto. **Es la ley publicada que pedía 015-12.**
- **Wells (2001)**, tesis, págs. 18-20, ya en la bibliografía de FEM2D: guarda el mayor salto, descarga hacia el origen y
  recupera toda la rigidez al cerrarse.
- **Day y Potts (1994)**, DOI 10.1002/nag.1610181003: según el extracto de un buscador, registra la abertura y devuelve la
  ley al cerrarse. El artículo no se ha podido leer.

**A favor de que abierta no resista**
- **EM 1110-2-2100 del USACE (2005), §5-2.c, pág. 5-2**: la cohesión solo cuenta en la longitud de base comprimida.
  <https://damtoolbox.org/images/8/85/EM_1110-2-2100.pdf>
- **Guía de presas de gravedad de la FERC, cap. 3, §3-4.3.4, pág. 3-18**: si se duda de la cohesión donde la tensión
  normal es nula, propone rebajar ahí la rigidez a corte o usar elementos de hueco y rozamiento.
  <https://www.ferc.gov/sites/default/files/2020-04/chap3.pdf>
- **La documentación de otro programa comercial** reúne las dos cosas: la fuerza normal sale de la penetración
  total, el corte es nulo sin compresión efectiva, y c y φ vuelven a valer con el contacto. Es lo que se recomienda aquí.

**Lo que no hay.** Goodman, Taylor y Brekke (1968) sigue sin conseguirse. De Oliveira y Lourenço (2004), que amplía a
ciclos el modelo de Lourenço, solo se ha leído el resumen: la descarga del PDF está bloqueada. Ninguna fuente leída zanja si
la cohesión vuelve al cerrarse: Lourenço apunta a que se pierde, y los programas consultados ofrecen las dos cosas.

## 7. Opciones

| Opción | Ventajas | Inconvenientes | Casos del banco que cambian |
|---|---|---|---|
| **A. Dejarla y decirlo mejor**: documentación, texto del diálogo y un aviso con el resultado cuando haya juntas abiertas con cohesión | Barata. Sigue igual que el programa de referencia | El factor sigue saliendo alto, del lado inseguro. Queda distinta de SupraBlock, InfraBlock y los enlaces de la spec 016 | Ninguno |
| **B. Guardar la abertura** | Corrige el ciclo; tiene fuente publicada | Una casilla más en el estado de la junta y en el archivo de resultados. Sola no arregla el factor de seguridad | Ninguno |
| **C. Quitar el corte al abrirse** | Corrige el factor; coincide con el criterio de la propietaria de 2026-12-25 y con el USACE | **Necesita B para funcionar.** Una junta abierta de lado a lado queda sin ninguna rigidez, y puede costar más converger | Ninguno |
| **D. Ofrecerlo como opción** de la propiedad | Permite repetir resultados antiguos y comparar con el programa de referencia | Dos leyes que probar, documentar y explicar. Quien no conozca la casilla puede quedarse con la insegura | Ninguno, según el valor por defecto |

## 8. Recomendación

**B y C juntas, como comportamiento de la ley y sin casilla para elegir.** El exceso va del lado inseguro, tiene
comprobación a mano y ya hay fuentes publicadas.

- **Al cerrarse, la cohesión vuelve.** Quien quiera que se pierda ya tiene la residual con c = 0. La diferencia puede ser
  grande si c lo es, así que es una decisión de la propietaria y conviene que quede escrita.
- **D, solo si hace falta reproducir resultados anteriores.** En ese caso, con la ley nueva por defecto.
- **Lo de A se hace también**: la documentación tiene que contar qué hace la junta abierta con el corte.
- **Dónde:** en la spec 042, recogiendo 015-12, porque una spec cerrada no se reabre. No antes de que termine el PR 8, que
  toca las juntas XFEM y usa la misma ley.

**Qué habría que tocar:** la ley y el estado (`engine/reference/joint.py`), las siete columnas que se guardan
(`results/store.py:409-410`), el SSR, los textos en los dos idiomas y `docs/motor/juntas.md` e `interfaz.md`. En Rust,
nada mientras la ley siga en Python.

**Casos nuevos que harían falta**, porque el banco no lo cubre: el bloque que se empuja y se suelta, contra la solución de
contacto; su factor de seguridad, contra la ecuación del USACE; y el ciclo del §3, a mano.

**Por comprobar al hacerlo:** convergencia y tiempo (todos los ejemplos convergieron, pero con la malla fina la búsqueda
del factor tardó 65 s frente a 18 s, con otros cálculos a la vez), dinámica, agua en la junta, XFEM, y los muros y
terraplenes del §5. No se ha pasado la suite completa con la ley nueva.
