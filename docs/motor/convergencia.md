# Convergencia, colapso y escalones

> Spec 007, RF-1 a RF-7. Código: `ogr_fem2d/engine/reference/solver.py` (`solve_stage`) y
> `ogr_fem2d/engine/model.py` (`Stage`). Tests: `tests/test_solver_settings_v0016.py`,
> `tests/test_stage_loop_v0016.py`, `tests/test_steps_v0016.py`, `tests/test_line_search_v0016.py`,
> `tests/test_nonassociated_v0016.py`.
> El estudio que fija los valores por defecto: `validacion/casos/008-prandtl-zapata-tresca/`
> (`esperado.json`, «estudios») y `docs/changelog/CHANGELOG_v0.0.16.md`.

Cómo resuelve el motor una fase, qué significa que no converja y de dónde sale cada valor por
defecto. Todos estos ajustes **cambian el resultado** de un cálculo plástico y van con él
(regla 12). En un cálculo elástico no lo mueven: una iteración por incremento, con cualquier
tolerancia y cualquier número de escalones.

## Dónde se cambian y dónde se ven

Desde la v0.0.17 (spec 007, parte B) los ajustes son del modelo, los mismos para todas sus fases:

- **en el archivo**, la sección `solver` del `.ogrfem2d` (`docs/modelo/formato.md`);
- **en las operaciones**, `analysis_configure` (`docs/operaciones/catalogo.md`), también desde la
  línea de órdenes y el servidor MCP;
- **en la ventana**, Análisis → Ajustes del cálculo.

Y van con el resultado: en «Lo que decide el resultado» (el `.h5`, el informe y la interpretación),
cada uno con si es el valor por defecto del programa o lo dio el usuario, y la búsqueda lineal con
sus valores. Cómo se resolvió cada fase (sus incrementos, los partidos, los que convergieron por el
suelo de redondeo) y hasta dónde llegó la que no convergió están en el `.h5`
(`docs/resultados/formato.md`), en el informe y en la interpretación.

**En un modelo con todos los materiales elásticos cada fase se resuelve con un escalón**, diga lo
que diga el modelo: no mueve el número y ahorra 19 actualizaciones de cada punto por fase.

## Los valores por defecto

Los de `Stage` (`engine/model.py`). El modelo del programa los toma de ahí, salvo los escalones de
un modelo con todos sus materiales elásticos, que se traduce con **uno** (`model/translate.py`,
decisión de la propietaria del 2026-11-29): en elasticidad los escalones no mueven el número, y el
resultado lo dice.

| Ajuste | Valor | De dónde |
|---|---|---|
| Criterio de convergencia | ‖residuo‖ / ‖carga de la fase‖ ≤ tolerancia | de Souza Neto et al. (2008), ec. (4.77), con el denominador de abajo |
| `tolerance` | **1e-7** | el estudio: la mayor tolerancia que cumple su criterio es 1e-5, y el valor es esa dividida por 100 (spec 007, D1) |
| `steps` | **20** escalones iguales | el estudio y la decisión de la propietaria del 2026-11-29 (abajo, «Lo que el estudio no pudo cerrar») |
| `max_iterations` | **50** por incremento | enmienda de la propietaria del 2026-11-29: el criterio del estudio daba 25 |
| `max_cuts` | **4** particiones por fase | el estudio: la menor de 4, 8 y 16 con la que convergen sus cálculos |
| `line_search` | la búsqueda lineal de Crisfield (1991), §9.2, con β_ls = 0.8, amp = 5, η entre 0.01 y 25 y 6 búsquedas | los valores de los ejemplos del libro (§9.9); sin ella, la zapata del caso 008 no pasa de su primera fase |
| `regularized` | **encendido**: κ = **1.25** y **1000** incrementos de relajación (abajo, «El camino regularizado») | el estudio de la spec 011 (G3) y Griffiths y Lane (1999), pág. 391 |
| `factors`, `automatic` | ninguno | alternativas a `steps`, a elección de quien llama |

Ninguna fuente da una tolerancia ni un número de escalones por defecto: de Souza Neto et al. (2008)
piden «a sufficiently small specified tolerance» y dan los factores de carga como dato (§5.4.1);
Crisfield (1991), §2.4, da una tolerancia típica de 0.001 a 0.01 para estructuras; Clausen (2007),
«usually around 1e-3». Por eso salen de un estudio con su protocolo escrito antes de medir.

## El criterio de convergencia

En cada iteración de un incremento, el residuo r = f_ext − f_int sobre los grados de libertad libres
se divide por la norma de **la carga de la fase**, ‖f_final − f_inicial‖ (más, si hay
desplazamientos impuestos, el desequilibrio que causan con la rigidez elástica). La ec. (4.77) de
de Souza Neto et al. (2008, pág. 98) divide por ‖f_ext‖, que al final de una excavación es cero.

No hay criterio de energía ni de desplazamiento (spec 007, D1): Crisfield (1991), §9.5.4,
desaconseja el de desplazamiento solo, y de los de energía dice que «should be used with great
caution».

**El suelo de redondeo.** Un residuo por debajo de 1e-12 de la mayor fuerza en juego también se da
por convergido: es redondeo. El incremento queda marcado `floor`, y el resultado lo dice (D12).

Ese suelo mira las cargas, y con una estructura muy rígida sobre un terreno muy blando no basta (spec 038, D27).
En una viga con E = 2·10⁵ sobre un terreno con E = 10⁻⁵, las fuerzas que se cancelan en un nudo son 10¹⁰ veces la
carga. Su redondeo queda en 2·10⁻⁶ de la carga, y con la tolerancia por defecto el cálculo agotaba las iteraciones
sin converger, con la solución correcta desde la primera. Por eso una iteración en la que nada plastifica también
converge cuando su residuo es menor que 10⁻¹⁵ · ‖ |K| |u| ‖: es lo que se pierde al sumar esas fuerzas en doble
precisión. Medido en cuatro modelos, el residuo de una iteración lineal está entre 0,5 y 1,1·10⁻¹⁶ de esa norma.
También se marca `floor`. Solo se mira si no se cumple la tolerancia, así que ningún otro número cambia. Las fases
dinámicas y las acopladas con el agua no lo usan.

**En una prueba del SSR** (spec 009, D4), la carga de la fase se mide desde las tensiones devueltas
a la superficie reducida. Si la fase no trae carga propia, es solo ese desequilibrio. Medido en la
T5 (`reduccion.md`): no cambia el factor ni ninguna decisión. Lo que cuesta es la prueba con F = 1,
que persigue hasta el suelo de redondeo el resto de la fase anterior.

## Qué significa que una fase no converja

La carga de colapso es «the load above which equilibrium iterations can no longer converge for a
sufficiently small load increment» (de Souza Neto et al. 2008, §7.5.3, pág. 251). En el motor:

- un incremento **falla** si no alcanza la tolerancia en `max_iterations`, si un punto no se puede
  actualizar, si la tangente es singular o si la búsqueda lineal fracasa;
- un incremento que falla **se parte en dos** y se reintenta desde el último estado convergido
  (§5.4.3 y fig. 5.2), hasta `max_cuts` particiones en toda la fase;
- agotadas las particiones, **la fase no converge**. El error lleva `reached`, el factor de carga
  de la fase convergido hasta entonces, que acota la carga de colapso por debajo, y `smallest`, el
  incremento más pequeño que se probó: el «suficientemente pequeño» de la definición.

No se da ningún resultado de una fase que no converge.

**Lo que `reached` no es.** Es una cota con los ajustes dados, no la carga de colapso. Con el
asiento impuesto más allá del colapso (la meseta), los incrementos toman muchas iteraciones, y una
fase puede agotar las particiones sin que falte equilibrio: con más iteraciones o más particiones
llega más lejos (changelog v0.0.16, «Los tres casos de RF-8»).

## Los escalones

Tres maneras, una cada vez:

- **`steps` escalones iguales** (de Souza Neto et al. 2008, Box 4.1). La de por defecto.
- **`factors`**, la lista de factores de carga del final de cada incremento: creciente, en (0, 1] y
  terminada en 1 (§5.4.1).
- **`automatic`**, el tamaño automático de Crisfield (1991), §9.5, ec. (9.40), pág. 287:
  Δλ_nuevo = Δλ_anterior (I_d / I_anterior)^(1/2), con las iteraciones deseadas I_d, el primer
  incremento, un máximo y, si se quiere, un mínimo.

**El automático necesita su mínimo.** Con I_d = 3 el incremento solo crece si el anterior tomó 2
iteraciones o menos. Con Newton completo y esta tolerancia, un incremento plástico casi nunca baja
de 3, así que el tamaño encoge hasta 1e-4 o 1e-5 de la fase y el cálculo no termina. Con un mínimo
termina, y entonces es el mínimo el que manda en las fases plásticas.

## La búsqueda lineal

Sobre la dirección de Newton completo, con la pendiente s(η) = δp · g(η): se acepta η cuando
|s(η) / s(0)| < β_ls; si no, se interpola o se extrapola dentro de sus cotas (Crisfield 1991, §9.2,
subrutinas SEARCH y LSLOOP). Si la dirección va cuesta arriba se toma η = 1. Si se agotan las
búsquedas o se llega dos veces seguidas a una cota, el incremento falla y se parte. En una fase
elástica no busca nunca.

## El camino regularizado (spec 011, desde la v0.0.37)

Una fase que no converge, agotadas sus particiones, y que tiene algún material de Mohr-Coulomb (sin
caída frágil) o de Drucker-Prager con ψ < φ, se resuelve otra vez desde su inicio. El modelo no
puede tener leyes frágiles. Son tres pasos (`solver.solve_stage`, sus notas):

1. **cargar** con un término viscoso en el retorno de esos materiales, η̄ = κ · 4 h_c, con h_c =
   E (sin φ − sin ψ)² / (16 (1 − ν²)) de Vermeer y de Borst (1984), ec. (8.7). En el plano
   principal η̄ ≡ 4h, así que con κ ≥ 1 cada incremento es elíptico allí;
2. **relajar**: incrementos con la carga quieta, por Newton sin búsqueda lineal, que con la carga
   quieta no tiene pendiente de partida que medir;
3. **cerrar**: cada punto proyectado con las leyes sin viscosidad, y el residuo del estado
   proyectado dentro de la tolerancia de la fase.

El resultado es un estado en equilibrio y admisible para el modelo sin viscosidad. Donde un punto
cambió de región al relajar, no es el del retorno de un paso sin viscosidad (spec 011, E4).

**Los valores por defecto**, del estudio con su protocolo escrito antes de medir
(`CHANGELOG_v0.0.37.md`, G1 y G3):

| Ajuste | Valor | De dónde |
|---|---|---|
| κ | **1.25** | El de menos iteraciones de 1.25, 2 y 5, todos en tolerancia. Es también el de menor desvío frente al retorno sin viscosidad; ese desvío tiende a cero con η̄ → 0 (de Souza Neto 2008, Remark 11.4) |
| Incrementos de relajación | **1000** | El tope de iteraciones de Griffiths y Lane (1999), pág. 391. Cerca del colapso el algoritmo «has to work harder» (su tabla 2), y un tope corto daría factores bajos. Lejos del colapso bastan menos (39 y 87 en el anillo y en el 002 finos) |
| Tolerancia de sobretensión | **ninguna** | Medido: con 1e-4, 1e-5 y 1e-6, lo mismo bit a bit (regla 7). Lo que cierra es el residuo del estado proyectado; la sobretensión solo se dice |

**Una fase por encima del colapso no converge por este camino**: la sobretensión se queda constante
y se agotan los incrementos de relajación. Se ha medido en la zapata con ψ = 0 a 1.10 N_c c y en el
modelo del 017 con ψ = 0 por encima de su factor asociado (Radenkovic; Yu 2006, §4.5.5). El error es
el del camino normal, con su `regularized` diciendo por qué no relajó.

**Cuesta** de 3.8 a 5 veces un cálculo que converge sin él. Con el anillo de 21 m en 16 × 48 y ψ =
0, el camino normal se para en 0.9625, y el regularizado llega con un error de u_r(a) de 0.199 % en
el peor nudo.

**En el SSR** (desde la v0.0.39, D21) cada prueba toma los ajustes de su fase, así que una prueba
que no converge con ψ < φ se intenta otra vez por este camino. Lo medido, en `reduccion.md`.

## El vértice de Mohr-Coulomb (spec 038, v0.0.184)

Un suelo sin cohesión con una superficie libre tiene puntos que se descargan del todo: su retorno acaba en el
vértice del cono, p = c cot φ. Hasta la v0.0.183 eso paraba el cálculo de dos maneras, y las dos eran del
método, no del terreno:

- **Con ψ = 0 el retorno se rechazaba**, porque la fuente dice que no tiene sentido (de Souza Neto et al. 2008,
  pág. 300): su α = cos φ / sin ψ, ec. (8.84), no está acotado. Pero α solo entra en el endurecimiento. Con c
  constante, la (8.83) la cumple p = c cot φ con cualquier ψ, y es el retorno de Clausen (2007, §5.1.3). Desde la
  v0.0.184 el punto vuelve al vértice con cualquier dilatancia. **Aumenta de volumen lo que necesita aunque ψ = 0**,
  y el resultado dice cuántos puntos acabaron así en cada fase (regla 12). Con φ = 0 no hay vértice.
- **Con ψ > 0 el punto no tenía rigidez** (Remark 8.3), y con varios juntos la matriz era singular o la búsqueda
  lineal se agotaba. Desde la v0.0.184 la iteración toma allí D_Koiter/α (Clausen 2007, ecs. 8.5, 8.6 y 8.8): la
  elástica sin la dirección de la deformación plástica del escalón, dividida por α.

**α = 1500** (`mohr_coulomb.APEX_ALPHA`) es un medio de la iteración, no un ajuste: cambia por dónde van las
iteraciones, nunca la tensión ni el residuo, así que no cambia la solución (`tests/test_apex_v0184.py`). Clausen da 15 000
como óptimo de su ejemplo en deformación plana (pág. 98), 1500 y 1000 en los de axisimetría (tabla 8.1 y §8.4), y
avisa de que depende de la malla y de los incrementos (pág. 102). Medido aquí
(`spec/completed/038-robustez-del-motor/comprobaciones/medidas_t1.txt`), con 1500 converge todo lo que converge con
15 000, en las mismas iteraciones o menos, y algún modelo más.

**Lo que sigue sin converger**, y no es del vértice: un suelo con c = 0 y ψ = 0 cerca de su colapso (el flujo no
asociado, abajo), los puntos en el vértice del corte a tracción o de Drucker-Prager, que siguen sin rigidez, y el
vértice con el término viscoso, que se rechaza.

## Lo que el estudio no pudo cerrar

- **Ningún número de escalones cumple su criterio en el caso 002 con ψ = 0.** El criterio compara
  con 40 escalones iguales y pide menos de 0.5 % en el peor nudo del hueco. Con el flujo no
  asociado, ese nudo se mueve hasta un 1 % sin orden entre 5 y 100 escalones, y los 40 escalones de
  la referencia son los que más se apartan (0.92 %) del límite de escalones finos. La media de
  u_r(a) sí converge (−0.15 % con 5 escalones, −0.02 % con 320). Se eligen 20 iguales, el único
  candidato que lleva la zapata del caso 008 al colapso, y el 1.0 % queda como hallazgo.
- **El caso 002 con ψ = 0 en la malla de 16 × 64 y el anillo de 21 m en la de 16 × 48 no convergían**
  por el camino normal: se paran entre 0.86 y 0.96 de la excavación (RF-8). Desde la v0.0.37
  convergen por el camino regularizado (arriba).

- **La meseta de colapso con flujo asociado** (spec 011, G5): las zapatas en faja con mallas finas
  agotan las iteraciones o las particiones en la meseta, por `LineSearchError`.
  - Con los ajustes del programa, la c–φ del 014 con 0.125 m llega al final (+0.425 %), y la del
    009 llega hasta 48 δe.
  - La de Tresca del 013 llega con 0.25 m y 8 particiones (+1.096 %), y no con 0.125 m.
  - El camino regularizado no es para el flujo asociado (RF-12), y no hay remedio con fuente:
    hallazgo.

- **El retorno al vértice con viscosidad, o a más superficies que sin ella, se rechaza** (spec 011,
  D16: no tiene fuente), y con él el camino. En el talud de Tschuchnigg (φ = 45°, c = 6 kPa, ψ = 0)
  las pruebas del SSR con h = 1 y 0.5 m se paran ahí, cerca de la coronación, y su factor sigue
  dependiendo de la malla (`reduccion.md`; v0.0.39, I2).

- **Una prueba que no relaja en sus 1000 incrementos no está siempre en colapso.** En el 019 con ψ
  = 0 y H/20, la prueba de 1.3613 acaba con la sobretensión aún bajando (2.26e-5, 2.10e-5 y
  1.96e-5 en las tres últimas), no quieta como en la zapata por encima del colapso. El extremo
  superior del intervalo puede ser el del tope de relajaciones; por eso el tope se dice junto al
  resultado (regla 12). Con H/40 pasa lo mismo en 1.35156, también con la rigidez del vértice: la
  sobretensión acaba en 8.2e-4, aún bajando. En 1.35938 acaba en 1.8e-3 y subiendo (spec 038, D16).

## Por qué: el flujo no asociado

**Con ψ < φ y sin endurecimiento, el problema está mal planteado.** No es un defecto del motor ni
se arregla con sus ajustes.

- **El material.** Una banda de corte, una discontinuidad estacionaria, es posible cuando el módulo
  de endurecimiento no pasa del crítico, h_c = E (sin φ − sin ψ)² / (16 (1 − ν²)) (Vermeer y de
  Borst 1984, ec. 8.7, de Mandel). La plasticidad perfecta tiene h = 0, por debajo de h_c siempre
  que ψ < φ: las ecuaciones dejan de ser elípticas, con bandas posibles entre 45° + ψ/2 y
  45° + φ/2 (ec. 8.9). `tests/test_nonassociated_v0016.py` comprueba las dos ecuaciones con la
  tangente consistente del motor. Con ψ = φ, h_c = 0 y no pasa.
- **La estructura.** En la malla fina, los estados convergidos pasan a ser equilibrios inestables
  hacia el 90 % de la excavación (valores propios de K_e⁻¹ K_T con parte real negativa); en la
  gruesa se quedan en el lado estable. Los modos disponibles son de longitud de onda tan corta como
  deje la malla (de Borst 1988, pág. 102): por eso refinar empeora.
- **El incremento.** Donde se para, hay que decidir qué puntos plásticos siguen cargando y cuáles
  descargan (de Borst 1988, pág. 103), y Newton recorre las combinaciones en círculo. Ese problema
  es el mismo a cualquier escala del incremento: **partir no ayuda**. Con pocos escalones grandes
  puede saltar por encima; con muchos pequeños, no.

**Lo que significa para quien calcula.** Con ψ muy por debajo de φ, el resultado depende de los
escalones y de la malla más de lo que sugiere la tolerancia (hasta un 1 % en el caso 002), y una
malla más fina puede no converger. Ninguna fuente da un método que lo evite sin cambiar el modelo.
Lo medido, las fuentes y un remedio que converge fuera del motor (un término viscoso en el retorno
y relajación a carga constante), en el changelog de la v0.0.16, «RF-8 — Por qué no converge con
ψ = 0». Ese remedio está en el alcance de la spec 011.
