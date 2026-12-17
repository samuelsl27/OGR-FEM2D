# Spec 044 — Longitud de arco y la meseta de colapso

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. Es la séptima de las specs nuevas del plan de cierre
> (`spec/plan-de-cierre.md`, §1). Recoge 3 entradas de `spec/pendientes.md`:
> [007-01](../../pendientes.md#p-007-01), [007-04](../../pendientes.md#p-007-04) y
> [011-06](../../pendientes.md#p-011-06) (esta, añadida al aplicar el plan: «011-06 a la 044 con 007-04»).
>
> No le toca ningún REP de la reproducción de los ejemplos del programa de referencia.

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **No hay longitud de arco** en ninguna parte: `grep` de «arc length», `arc_length` y «Riks» en `ogr_fem2d/` no
  encuentra nada.
- **Cómo se resuelve una fase** (`engine/reference/solver.py`, `solve_stage`; `docs/motor/convergencia.md`):
  - Newton completo con la tangente consistente, del 0 al 1 de la carga de la fase, que va en totales (regla 10);
  - tres maneras de dar los escalones, una cada vez (007, D3): `steps` iguales, `factors` dados, o el tamaño
    automático de Crisfield (1991), ec. (9.40), en `automatic`;
  - un incremento que falla se parte en dos, hasta `max_cuts` en la fase (dSN §5.4.3);
  - la búsqueda lineal de Crisfield (1991), §9.2, puesta por defecto;
  - el camino regularizado de la 011 para ψ < φ, que relaja con la carga quieta;
  - **una fase que no converge** da `NotConvergedError` con `reached`, el factor convergido, que acota el colapso
    por debajo, y `smallest`, el menor incremento probado.
- **Los desplazamientos impuestos** de la fase se aplican en la misma proporción que la carga (`imposed`, en
  incrementos). El bucle está en Python para las dos variantes. Rust solo hace el trabajo de cada punto.
- **Los ajustes de la solución son del modelo, los mismos para todas sus fases** (007, parte B):
  - `SolverSettings` en `model/model.py`;
  - `set_solver` en `model/edit.py`, con `STEPPING = ("steps", "factors", "automatic")`;
  - `analysis_configure` en `api/ops/analysis.py`;
  - la ventana, en `gui/dialogs/solver_settings.py`.
- **Lo que guarda una fase**: sus incrementos (`Increment`: factores de inicio y fin, estado, motivo, iteraciones y
  búsquedas), sin campos por escalón (007, D11).
- **Los casos de la meseta van con el asiento impuesto, no con carga.** 008, 009, 013 y 014 son zapatas rígidas y
  lisas con un desplazamiento impuesto en y, una fase por asiento, en totales (sus `caso.md`). **Este es el hallazgo
  principal de la revisión**:
  - la longitud de arco sirve para pasar puntos límite con la carga como dato (Crisfield 1991, §9.3.1);
  - con el asiento como dato, la curva presión–asiento de estas zapatas no tiene punto límite: hace meseta;
  - lo que falla en la meseta es la convergencia del Newton. Lo midió la 011 (D26): son asociadas, la tangente no es
    singular (su menor valor singular es del 2.4 al 3.8 % del elástico), los incrementos toman de 14 a 33
    iteraciones y se acaban las particiones, por `LineSearchError`;
  - **no está claro que la longitud de arco lo arregle**. Se mide antes de decidir (D2).
- **Lo medido en la meseta** (`docs/motor/convergencia.md`, 011 G5), con los ajustes del programa:
  - el 014 con 0.125 m llega (+0.425 %);
  - el 009 llega hasta 48 δe de sus 64;
  - el 013 llega con 0.25 m y 8 particiones (+1.096 %), y no con 0.125 m;
  - el 008 y el 009 con h0 = 0.125 m (007-04), sin llegar.
- **La 038 cambiará la tangente del vértice** de Mohr-Coulomb (su D3, Clausen 2007, cap. 8). No toca a Tresca, que no
  tiene vértice: el 013 no se mueve por ella. Lo que cambie en el 009 y el 014 (φ = ψ = 20°) se mide aquí, después
  de la 038.

### Las fuentes

- **Crisfield (1991)**, `01_Plasticidad_y_elementos_finitos` (página = PDF − 15), cap. 9. **Leído aquí** lo que
  sigue:
  - §9.3, pág. 266: para qué sirve el método (pasar puntos límite) y su origen (Riks, Wempner);
  - §9.3.2, págs. 271–276: el control generalizado de desplazamientos, ecs. (9.15)–(9.21);
    - §9.3.2.1, la «esférica», ecs. (9.22)–(9.27);
    - §9.3.2.2, las linealizadas de Riks-Wempner y de Ramm, ecs. (9.29)–(9.30);
    - §9.3.2.3, el control del desplazamiento de una variable, ecs. (9.31)–(9.34);
  - §9.4, págs. 276–286: la «cilíndrica» (ψ = 0) con detalle, ecs. (9.35)–(9.39), y el predictor;
    - pág. 282: «the arc-length procedure will work with either applied load-control or displacement control», con
      Newton completo;
  - §9.5, págs. 286–289:
    - el tamaño automático extendido a la longitud de arco, ec. (9.41);
    - la partición (9.5.1);
    - el parámetro de rigidez actual y el cambio automático a la longitud de arco (9.5.2, ecs. 9.43–9.44);
    - **la carga no proporcional, ec. (9.45)**: una parte fija y otra que se escala, «the dead load … and then
      monotonically increase the live load»;
  - pág. 280: **la combinación de la búsqueda lineal con la longitud de arco se remite al vol. 2**, que no está.
- **de Souza Neto, Perić y Owen (2008)** (página = PDF − 25). **Leído aquí** lo que sigue:
  - §4.4, págs. 107–113: el método, ecs. (4.107)–(4.110), y la cilíndrica, ec. (4.110);
  - el esquema de Newton con longitud de arco, ecs. (4.111)–(4.119), y su Box 4.4 (pág. 109);
  - la elección de la raíz, ec. (4.118);
  - el signo del predictor, ecs. (4.120)–(4.123), con el criterio de la trayectoria secante (Feng et al. 1995, 1996),
    que es el que recomiendan si hay bifurcaciones (pág. 112);
  - §5.4.2, págs. 120–123: la longitud de arco en su programa, con la longitud inicial (5.4), el máximo (5.5) y el
    cambio de longitud que la 007 citaba como (5.3).
- **de Borst (1986)**, tesis, `02_Flujo_no_asociado`: su §5.2, «control indirecto de desplazamientos», está anotado en
  el índice de la bibliografía. **Por releer en T1.** Su §4.4.2 (la barra con ablandamiento, ec. 4.105), leída en la
  008, puede dar la curva cerrada de la validación del post-pico (D9). Por comprobar en T1.
- **Clausen (2007)**, cap. 8: la rigidez añadida del vértice. «Requires further work»; la usa la 038, no esta spec.
- **Una fuente posterior a Clausen sobre la meseta con flujo asociado** (011-06): **no hay ninguna en la
  bibliografía**. Sysala et al. (2021, 2023), en `07_Reduccion_de_resistencia`, tratan el factor de seguridad por
  optimización. Si dicen algo de la continuación hasta el colapso, por leer en T1.
- **No están**: Crisfield (1997), el vol. 2, con la búsqueda lineal combinada; Riks (1972, 1979); Wempner (1971);
  Ramm (1981); Batoz y Dhatt (1979). Ninguno hace falta para lo que se propone aquí.

### Decisiones

**Alcance**

- **D1. Las 3 entradas, en dos partes.**
  - **007-01, el método**: la longitud de arco como forma de resolver una fase estática.
  - **007-04 y 011-06, la meseta**: se mide si el método la resuelve (D2). Si no, quedan como hallazgo con su
    diagnóstico, y 011-06 sigue abierta («fallo conocido: no cerrar», dice el plan).
  - **Fuera**: el SSR (busca F por bisección, no por continuación); las fases dinámicas, de consolidación y térmicas
    (van en el tiempo); el camino regularizado (relaja con la carga quieta, D12).
- **D2. Antes de programar, un prototipo y la medida** (T1).
  - Con la referencia parcheada en memoria, sin tocar el motor, como hizo la 038.
  - La longitud de arco cilíndrica con el asiento impuesto como lo que se escala: el 013 con 0.125 m, y el 009 con
    0.125 m y sus 64 δe.
  - Y con presión: la zapata de Tresca con la presión del 016, sin reducir, llevada hasta el colapso, frente a
    (2 + π) c de Prandtl.
  - **Si la meseta llega con el prototipo**, el método va adelante con 007-04 dentro.
  - **Si no llega**, el método va adelante solo por 007-01 (la presión y el post-pico), y la meseta queda como
    hallazgo. Se para y se reporta antes de seguir (regla 6).

**El método**

- **D3. La longitud de arco cilíndrica** (ψ = 0), con el esquema del Box 4.4 de dSN.
  - Cada iteración resuelve dos sistemas con la misma tangente: δu* (4.114) y δū (4.115).
  - δλ sale de la cuadrática (4.116)–(4.117), con la raíz de (4.118).
  - El signo del predictor, por la trayectoria secante (4.123). dSN la recomienda frente al determinante, que falla
    con bifurcaciones, y en plasticidad perfecta las hay.
  - *Alternativa*: las linealizadas de Riks-Wempner o de Ramm (Crisfield §9.3.2.2). Son más sencillas, sin raíz que
    elegir, pero Crisfield (pág. 275) dice que la forma cuadrática «is more stable» y converge donde la linealizada
    se sale del camino.
- **D4. Qué se escala con λ**: todo lo que la fase cambia, como hoy los escalones.
  - Es decir, la carga de la fase (final menos inicial), los desplazamientos impuestos y la carga de la excavación.
  - Es la carga no proporcional de Crisfield (9.45), con la parte fija igual al estado al empezar la fase. Encaja con
    las fases en totales (regla 10).
  - Con desplazamientos impuestos, la restricción solo mide los grados de libertad libres. Crisfield lo admite
    (§9.4.2, con el «vector de carga efectivo» de su §2.2.5).
  - **Por comprobar en T1**: dSN no trata los desplazamientos impuestos en su §4.4.
- **D5. Qué es una fase con longitud de arco** (la objeción de la 007, D5: «cambia qué es una fase en totales»).
  - Una opción de la fase: «**hasta el colapso (longitud de arco)**».
  - La fase avanza en λ desde 0:
    - **si llega a λ = 1**, termina en 1. El último incremento se rehace con λ como dato hasta 1, para que los
      totales sean los de siempre;
    - **si λ llega a un máximo y baja** (el colapso, o el pico de un ablandamiento), la fase termina **en colapso**.
      Su resultado es el último estado convergido, con λ_max y la curva de λ. Las fases siguientes no se calculan.
  - Tras el pico sigue N incrementos, o hasta que λ baje de una fracción de λ_max. Las dos cosas, con valor por
    defecto de un estudio (D7).
  - **Regla 12**: λ_max, la longitud inicial, el máximo y la regla de parada van con el resultado.
  - *Alternativa (b)*: el cambio automático de Crisfield (§9.5.2): con carga, y a longitud de arco cuando cuesta.
    Cambia el significado de `reached` en todas las fases, sin que nadie lo pida.
  - *Alternativa (c)*: solo el control del desplazamiento de un nudo (Crisfield §9.3.2.3; de Borst 1986, §5.2), mejor
    para el ablandamiento localizado. Podría añadirse después como otra opción.
- **D6. Dónde se elige.**
  - La opción, **por fase**, en el diálogo de la fase. Los ajustes de hoy son del modelo, pero la longitud de arco
    solo tiene sentido en la fase que se lleva al colapso.
  - Los parámetros (el primer Δλ, del que sale la longitud inicial por (5.4); las iteraciones deseadas; el máximo de
    (5.5); los incrementos tras el pico), en «Ajustes del cálculo», con los demás.
  - *Alternativa*: un cuarto modo en `STEPPING`, para todas las fases del modelo.
- **D7. Los valores por defecto**, de un estudio con su protocolo escrito antes de medir, como 007 D1. Ninguna fuente
  da números por defecto: dSN los pide en el archivo de entrada.
- **D8. El tamaño de cada arco y la partición.**
  - La longitud cambia tras cada incremento con Crisfield (9.41), con n = 1/2, como el tamaño automático que ya
    existe (9.40), y con el máximo de dSN (5.5).
  - Un incremento que falla (iteraciones, un punto que no se puede actualizar, tangente singular, o una cuadrática sin
    raíces reales) parte la longitud en dos y vuelve al último estado convergido (dSN §5.4.3 y Fig. 5.3), con
    `max_cuts` como hoy.
- **D9. Sin búsqueda lineal en una fase con longitud de arco.** Crisfield deja la combinación para su vol. 2, que no
  está, y nada se inventa.
  - **Riesgo**: la búsqueda lineal hizo falta para que la zapata del 008 pasara su primera fase (007, T9). T1 lo
    mide.
  - *Alternativa*: conseguir Crisfield (1997) y combinar las dos.

**La validación**

- **D10. Tres referencias**:
  - **Prandtl**: la zapata de Tresca con la presión uniforme del 016, sin reducir, llevada hasta el colapso. λ_max
    por la presión, frente a (2 + π) c. La carga flexible y la zapata rígida y lisa tienen la misma carga límite (su
    `caso.md`). Es un caso nuevo (0NN), con su malla fijada por su estudio: el 016 no cambia (regla 9);
  - **la identidad del control**: en el post-pico de un ablandamiento homogéneo (la ley del 066), la longitud de arco
    con la tensión como dato tiene que dar la misma curva que la deformación impuesta, ya validada contra Vermeer y
    de Borst (1984);
  - **la barra de de Borst (1986, §4.4.2)**, si T1 encuentra en ella la curva cerrada con el retroceso
    (*snap-back*).
- **D11. La meseta** (007-04, 011-06): los casos 008, 009, 013 y 014 no cambian (regla 9).
  - Si D2 dice que la longitud de arco llega, se dice en `docs/motor/convergencia.md` como la manera de llegar, y
    007-04 se resuelve.
  - Si no, el diagnóstico va al mismo sitio, y 011-06 sigue abierta, esperando su fuente.

**Lo demás**

- **D12. Lo que se niega**: la longitud de arco en una fase dinámica, de consolidación, térmica o del SSR, y junto al
  camino regularizado. Cada negativa, con su motivo en la validación del modelo.
- **D13. Lo que se guarda**:
  - por incremento, λ y la norma del incremento de desplazamiento, en los `Increment` que ya existen;
  - por fase, λ_max y si terminó en colapso;
  - la curva λ–desplazamiento, con el desplazamiento de los puntos de historia, si los hay. **Por comprobar en T1**
    si el registro de historias de la 028 sirve en una fase estática.
- **D14. Lo que se ve**:
  - la opción en el diálogo de la fase y los parámetros en «Ajustes del cálculo», con su traducción (regla 2) y en
    su menú (regla 3);
  - λ_max y «terminó en colapso» en el resumen de la fase y en el informe;
  - lo mismo por `analysis_configure` y la operación de la fase, también desde la línea de órdenes y el servidor MCP.
- **D15. Rust no cambia**: el bucle global está en Python, y llevarlo a Rust se cerró (002-03).
- **D16. Versiones** (versión al abrirla):
  - una para el motor (D3–D9, D12), con sus tests;
  - otra para el modelo, la ventana y el resultado (D6, D13, D14);
  - otra para la validación, la meseta y el cierre (D10, D11).
- **D17. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D.

## Contexto y objetivo

Hoy una fase se resuelve con la carga como dato. Cuando la carga pasa del colapso, la fase no converge, y lo único
que se sabe es una cota por debajo (`reached`). Con un ablandamiento, el pico tampoco se puede pasar, porque la curva
baja. La longitud de arco deja que el factor de carga sea una incógnita: lleva la fase hasta el colapso, da la carga
límite y sigue por la rama que baja. Además, hay que saber si resuelve la meseta de las zapatas con mallas finas, el
fallo conocido que dejaron la 007 y la 011.

## Usuarios / actores

El ingeniero que quiere la carga de colapso de una cimentación o de una excavación cargada, o la curva completa de un
material que se ablanda. El investigador que compara con soluciones de análisis límite. El agente vía MCP.

## Historias de usuario

- H1: Como ingeniero quiero llevar una fase hasta el colapso y que el programa me dé la carga límite, no una cota.
- H2: Como investigador quiero seguir la curva después del pico de un ablandamiento.
- H3: Como ingeniero quiero ver con el resultado cómo se resolvió la fase y cuándo se paró.

## Requisitos funcionales (EARS)

- RF-1: CUANDO una fase estática tiene la opción «hasta el colapso», EL SISTEMA la resuelve con la longitud de arco
  cilíndrica (D3), escalando con λ todo lo que la fase cambia (D4).
- RF-2: CUANDO λ llega a 1, EL SISTEMA termina la fase en λ = 1, con los mismos totales que sin la opción (D5).
- RF-3: CUANDO λ pasa por un máximo, EL SISTEMA termina la fase en colapso, da λ_max y no calcula las fases
  siguientes (D5).
- RF-4: SI un incremento falla, ENTONCES EL SISTEMA parte la longitud en dos y repite desde el último estado
  convergido, hasta `max_cuts` (D8).
- RF-5: SI la opción se pide en una fase dinámica, de consolidación, térmica o del SSR, o con el camino regularizado,
  ENTONCES EL SISTEMA rechaza el modelo y dice por qué (D12).
- RF-6: EL SISTEMA guarda por incremento λ y la norma de su incremento de desplazamiento, y por fase λ_max (D13).
- RF-7: EL SISTEMA muestra junto al resultado λ_max, si terminó en colapso y los parámetros del método (D14, regla
  12).

## Validación numérica

- **Prandtl** (D10): la zapata en faja de Tresca con presión, λ_max frente a (2 + π) c (Prandtl 1921 y Hill 1950, por
  dSN §7.5.4 y §8.4.3, la fuente del 016). Analítica. La tolerancia, escrita antes de medir: el elemento finito
  sobrestima la carga límite (el 013, +1.884 % con h = 0.5 m).
- **La identidad del control** (D10): con la longitud de arco y con la deformación impuesta, la misma curva en el
  post-pico del 066 (Vermeer y de Borst 1984).
- **La barra de de Borst** (D10), si T1 la encuentra cerrada.
- **La meseta** (D11): con el asiento impuesto, la misma presión que el 013 y el 009 con las mallas que ya cumplen. Es
  la referencia de cada caso.
- **La regla 7**: un test enseña que con la opción una fase con la presión por encima del colapso termina en colapso
  con λ_max, y sin ella no converge.

## Requisitos no funcionales

- **El prototipo y el estudio de T1, con la máquina libre**: el 013 con 0.125 m y el 009 con 64 δe tardan minutos.
- Las dos variantes del motor dan los mismos λ (spec 001): el método está en el bucle de Python, que es común.
- Sin un solo sistema más por iteración que los dos de dSN (4.114)–(4.115), con la misma factorización.

## Casos límite

- La cuadrática sin raíces reales: el incremento falla y se parte (D8).
- Un λ que no sube nunca: la fase termina en colapso en el primer incremento, con λ_max casi nulo, y lo dice.
- Una fase con la opción y sin nada que cambie: no hay carga que escalar; se rechaza como hoy (`NoLoadError`).
- El paso por λ = 1 entre dos incrementos: el último se rehace con λ = 1 como dato (D5).
- Un modelo elástico con la opción: un incremento llega a 1, como hoy.

## Fuera de alcance

- El SSR con continuación: el factor se sigue buscando como hoy.
- La combinación con la búsqueda lineal (D9): espera Crisfield (1997).
- El control del desplazamiento de un nudo (D5, alternativa c).
- La regularización del ablandamiento (023-04, 024-04, esperan su fuente).
- Llevar el bucle a Rust (002-03, cerrada).

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El caso de Prandtl con presión dentro de tolerancia
- [ ] La identidad del post-pico en verde
- [ ] La meseta, resuelta o con su diagnóstico en `docs/motor/convergencia.md`
- [ ] Todo texto nuevo con traducción española
- [ ] Lo que queda fuera, anotado en `spec/pendientes.md`; las 3 entradas, marcadas
- [ ] Toda acción nueva en un menú
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D2: si la longitud de arco no resuelve la meseta, ¿sigue la spec solo por 007-01 (la presión y
  el post-pico), o se cierra 007-01 también?
- [NECESITA ACLARACIÓN] D5: ¿opción por fase (recomendado), o un modo más para todo el modelo?
- [NECESITA ACLARACIÓN] D9: sin búsqueda lineal en las fases con longitud de arco, por falta de fuente. ¿Se busca
  Crisfield (1997)?
