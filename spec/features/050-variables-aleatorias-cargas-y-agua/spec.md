# Spec 050 — Cargas y nivel de agua como variables aleatorias

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. Es la spec 050 del plan de cierre
> (`spec/plan-de-cierre.md`, §1). Recoge 1 entrada de `spec/pendientes.md`:
> - [027-02](../../pendientes.md#p-027-02), las variables aleatorias que la spec 027 no admite. El plan de
>   cierre recomienda **cargas y nivel de agua, con un caso Monte Carlo propio; los campos aleatorios, solo con
>   fuente**.
>
> Ningún REP de la reproducción de los ejemplos del programa de referencia es de esta spec.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: solo lo caducado (las versiones, el núcleo
> y «Lo que hay hoy», a revisar al abrir). La reproducción terminada no trae dato nuevo para esta spec.
>
> **Las decisiones de fondo**, para revisar primero: **D2** (el nivel de agua como un desplazamiento vertical
> de media 0, como el núcleo), **D3** (también la altura de una condición de flujo), **D4** (las cargas y los
> flujos necesitan un id) y **D8** (el caso, con tres identidades lineales).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

*Completado con la reproducción terminada (2026-12-29, sin aprobar).* Este apartado es de la v0.0.178, con el
núcleo v0.2.26. Desde la v0.0.181, FEM2D y OGR Slip2D fijan los dos `ogr-core` **v0.2.36**; entre medias solo han
entrado la v0.0.180 (Acerca de, instaladores, READMEs y cabeceras) y la v0.0.181 (el núcleo). Lo que se dice del
núcleo queda **a revisar al abrir**; los cuatro `VariableKind` de abajo siguen en
`ogr_core/statistics/random_variables.py` de la v0.2.36 instalada (leído el 2026-12-29). El resto se vuelve a
mirar entonces.

- **La spec 027** (`spec/completed/027-probabilistico/`), cerrada con su ampliación (D1–D38):
  - `model/statistics.py` (518 líneas): las variables (`offered`, `variable_problems`, `with_values`), el plan
    de muestras (`plan`): las estimas puntuales de Rosenblueth (1975), Monte Carlo y el hipercubo latino del
    núcleo, y la sensibilidad.
  - `model/model.py`: `RandomVariable` (objeto, id, parámetro, distribución, desviación, **mínimo y máximo
    relativos: distancias bajo y sobre la media**, correlación con otro parámetro del mismo objeto) y
    `VARIABLE_TARGETS = (material, joint, field)`. **La media es el valor del modelo** (027, D4).
  - `with_values` construye el modelo de cada muestra con `dataclasses.replace` sobre materiales,
    propiedades de junta y la tensión de campo.
  - La ventana (`gui/dialogs/statistics.py`), la API (`api/ops/statistics.py`) y el informe.
  - Fuera, por la 027 (D24 y D38): soportes, cargas, agua y geometría; los campos aleatorios.
- **Las cargas** (`model/model.py`): `DistributedLoad` (de `start_value` a `end_value`, con su orientación) y
  `PointLoad` (`magnitude`), cada una con su factor por fase; el total de la fase es factor × valor (004, D10).
  **No tienen id**: solo un `name`, que puede ir vacío (hallazgo, D4).
- **El agua**:
  - `WaterSurface` (nivel freático o piezométrica), **con id**, y la superficie de cada material en cada fase;
  - `FlowCondition` (el flujo por elementos finitos de la 017), con sus valores por fase, **sin id**;
  - la rejilla de presiones (`WaterSettings.grid`).
- **El núcleo ya lo hace en equilibrio límite**: `ogr_core.statistics.random_variables` tiene `VariableKind`
  `DISTRIBUTED_LOAD` (magnitud 1 y 2), `LINE_LOAD` (magnitud), `SEISMIC` (kh, kv) y **`WATER_TABLE`, «a
  vertical offset applied to the water table»**. Y su `Distribution.lacks_positive_mean` rechaza una
  distribución solo positiva con media 0: «a water-table offset has a mean of 0 by design». FEM2D no usa ese
  `RandomVariable` (027, D3: es el del `Project` de equilibrio límite), pero el convenio conviene que sea el
  mismo.

### Las fuentes

- **Ninguna nueva**. Lo probabilístico es lo de la 027 (Rosenblueth 1975; el muestreo del núcleo). El caso (D8)
  se apoya en soluciones cerradas que ya validan casos de la suite:
  - **Michell** (1902), en Timoshenko y Goodier (1951), §34, ec. (f), págs. 92–95: la faja cargada del caso
    004, cuyas tensiones son lineales en la presión q;
  - **la tensión efectiva** de una columna con peso y nivel freático, σ′_v = σ_v − u con u = γ_w (h − y): lineal
    en h mientras el nivel no cruce los puntos que se miran;
  - **la presa del caso 038** (flujo confinado; la transformación conforme de su `caso.md`): con la ecuación de
    Laplace lineal, las alturas y el caudal son lineales en la diferencia de altura.
- **Los campos aleatorios** no tienen fuente en la bibliografía (`Bibliografia/11_Probabilidad/` solo tiene
  Rosenblueth 1975). **No está**: por conseguir, si se quisieran (D7).

### Decisiones

**Alcance**

- **D1. Cargas y nivel de agua**, como recomienda el plan de cierre. Del resto de 027-02 (soportes, geometría,
  campos), ver D7.

**Las variables nuevas**

- **D2. El nivel de agua: un desplazamiento vertical Δh de una superficie de agua**, `target = water`, su id y
  el parámetro `offset`.
  - **Media 0**, como el núcleo: la variable dice cuánto sube o baja la superficie entera, en metros (las
    unidades de longitud del proyecto). La desviación y los límites, en metros.
  - Una distribución solo positiva (lognormal, gamma, exponencial) se niega con media 0, con las palabras del
    núcleo.
  - Afecta a todo lo que lee esa superficie: la presión, el peso saturado, el agua embalsada y la tensión de
    campo de la superficie real (010, D6), en todas las fases.
  - Regla 12: el resultado dice que la media es la superficie del modelo, con Δh = 0.
- **D3. La altura de una condición de flujo de altura total** (`TOTAL_HEAD`, 017, D5): el mismo desplazamiento
  vertical `offset`, sumado a su valor en todas las fases. Las de altura de presión, presión nula, caudal e
  infiltración no se ofrecen.
  - Es el nivel de un embalse en un modelo con flujo por elementos finitos, el uso típico.
  - *Alternativa*: solo las superficies de D2, y el flujo fuera.
- **D4. Las cargas: su valor**, `target = load`, con los parámetros:
  - de una repartida, `start_value` y `end_value` (los dos extremos; correlacionables entre sí, 027, D9 y D27);
  - de una puntual, `magnitude`.
  - La media es el valor del modelo (027, D4); el factor de cada fase multiplica el valor de la muestra.
  - **Hace falta un id**: las cargas y las condiciones de flujo pasan a tener un `id` propio, como las
    superficies de agua; el archivo del modelo sube de versión y da uno a cada una al leer las de antes.
  - *Alternativa*: identificarlas por su posición en la lista. Se rompe al borrar una carga.
- **D5. El sismo** (kh y kv de una fase), que el núcleo sí admite: **fuera** de esta spec, porque es un valor
  de fase y no de un objeto, y ningún caso lo pide.
  - *Alternativa*: `target = stage`, con kh y kv. Es pequeño si la propietaria lo quiere.
- **D6. Lo demás de la 027 no cambia**: los métodos, los límites (10 variables en las estimas puntuales), las
  reglas de las muestras inválidas, el SSR de cada muestra, la estadística de los soportes, guardar las
  muestras.

**Lo que queda de 027-02**

- **D7. Soportes, geometría y campos aleatorios**: al cerrar esta spec, 027-02 se marca resuelto en lo que
  hace, y lo demás:
  - **soportes y geometría, cerrados sin hacer** («sin caso»);
  - **los campos aleatorios, a una entrada nueva que espera fuente** (por conseguir; ninguna en la carpeta).
  - *Alternativa*: dejar 027-02 abierta con lo que falte.

**Lo que se ve y el caso**

- **D8. El caso propio** (número al abrirla), escrito antes de medir, con Monte Carlo o el hipercubo latino y
  las estimas puntuales, con el método de la 069 (B): **la solución cerrada evaluada en las mismas muestras**,
  sin depender del azar.
  - **(A) la carga**: el modelo y la malla del caso 004 con q aleatoria; σ_1 en los puntos de su comparación,
    lineal en q (Michell), con la tolerancia del 004 en su malla (regla 9).
  - **(B) el nivel freático**: una columna elástica con peso y un nivel horizontal con Δh aleatorio; σ′_v y u en
    puntos por debajo del nivel más bajo de las muestras, lineales en h.
  - **(C) la altura de un flujo** (si D3): el modelo y la malla del caso 038 con la altura de aguas arriba
    aleatoria; la altura total en sus líneas 1-1 y 2-2 y el caudal Q/k, lineales en la diferencia de altura,
    con las tolerancias del 038.
  - **(D) identidad**: con las estimas puntuales y una salida lineal, la media es la del cálculo base, a 10⁻⁹
    (027, D22 (C)).
  - La probabilidad de rotura con agua o cargas aleatorias **no tiene solución cerrada**: se mide como ejemplo,
    no como validación.
- **D9. La ventana, la API y el informe**: los objetos «Carga», «Superficie de agua» y «Condición de flujo» en
  el diálogo de variables de la 027, con sus parámetros y la media; las mismas en la API y el MCP; el informe
  dice la variable con el nombre o el id de su objeto. Reglas 2, 3 y 12.
- **D10. Versiones**: una para el modelo y el motor de las muestras (D2–D4, con el archivo), otra para la
  ventana y la API (D9) y otra para el caso y el cierre (D8, D7).
  - *Completado con la reproducción terminada (2026-12-29, sin aprobar).* Regla nueva: **las versiones se numeran
    al abrir la spec, a partir de la que tenga `main` ese día** (hoy, v0.0.182): el modelo y las muestras la
    v0.0.N, la ventana y la API la v0.0.N+1, el caso y el cierre la v0.0.N+2.
- **D11. Lo que no se toca**: OGR-Core (el muestreo y las distribuciones siguen siendo suyos, sin cambios),
  OGR-GUI y OGR Slip2D.

## Contexto y objetivo

La spec 027 deja hacer incierta la resistencia, la rigidez y la tensión de campo, pero no lo que más pesa en
muchos taludes y presas: el nivel del agua y las cargas. En equilibrio límite, OGR Slip2D ya lo hace con el
núcleo. Aquí se añaden esas variables al análisis probabilístico de elementos finitos, con el mismo convenio,
y un caso propio que las valida con soluciones cerradas.

## Usuarios / actores

El ingeniero de presas, taludes y cimentaciones que estima la probabilidad de rotura o la dispersión de un
asiento; el agente vía MCP.

## Historias de usuario

- H1: Como ingeniero quiero que el nivel freático de un talud sea incierto, ±1 m, y ver la dispersión del
  factor del SSR.
- H2: Como ingeniero quiero que el nivel del embalse de una presa calculada con flujo sea una variable.
- H3: Como ingeniero quiero que la carga de una zapata sea una variable aleatoria.

## Requisitos funcionales (EARS)

- RF-1: EL SISTEMA ofrece como variable el desplazamiento vertical de una superficie de agua (D2) y, si D3, el
  de una condición de flujo de altura total, con media 0.
- RF-2: EL SISTEMA ofrece como variable el valor de una carga repartida (sus dos extremos) o puntual (D4), con
  la media del modelo.
- RF-3: CUANDO se calcula una muestra, EL SISTEMA aplica Δh a la superficie entera en todas las fases y el
  valor de la carga en todas las fases por su factor.
- RF-4: SI una variable de desplazamiento tiene una distribución solo positiva, ENTONCES EL SISTEMA la niega y
  dice por qué.
- RF-5: CUANDO se abre un modelo de una versión anterior, EL SISTEMA da un id a cada carga y a cada condición de
  flujo (D4).

## Validación numérica

- **El caso de D8**: (A) Michell, (B) la tensión efectiva de la columna, (C) la presa del 038, cada una
  evaluada en las mismas muestras, con las tolerancias de los casos 004 y 038 en sus mallas; (D) la identidad
  de las estimas puntuales a 10⁻⁹. Escrito antes de medir (regla 1).
- **Regla 7**: un test enseña que la desviación de Δh y la de una carga mueven la desviación de una salida.
- La probabilidad de rotura (SSR) con estas variables, sin referencia: se dice.

## Requisitos no funcionales

- Las muestras siguen en el pool de procesos de la 027 y dan los mismos bits con cualquier reparto.
- El archivo del modelo lee las versiones de antes.

## Casos límite

- Δh que deja la superficie por debajo de todo el modelo o la sube por encima del terreno: el modelo de la
  muestra lo resuelve con sus reglas (agua embalsada, sin agua); una muestra que el modelo no admite sale de la
  estadística con su porqué (027, D6).
- Una carga de valor 0 en el modelo: media 0; la desviación, en sus unidades.
- Una carga cuya muestra cambia de signo: se admite (el modelo lo admite); se dice en el histograma.
- Una superficie que ningún material usa en ninguna fase: no se ofrece.
- Una condición de flujo que no es de altura total: no se ofrece.

## Fuera de alcance

- El sismo como variable (D5), los soportes y la geometría (D7).
- Los campos aleatorios (D7): esperan fuente.
- Las cargas dinámicas y las condiciones térmicas.
- Cambiar el muestreo del núcleo.

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] El caso nuevo dentro de tolerancia
- [ ] Todo texto nuevo con traducción española; toda acción nueva en un menú
- [ ] 027-02 marcada en `spec/pendientes.md`, y la entrada nueva de los campos aleatorios (D7)
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D3: ¿también la altura de una condición de flujo?
- [NECESITA ACLARACIÓN] D5: ¿el sismo de una fase como variable?
- [NECESITA ACLARACIÓN] D7: ¿cerrar soportes y geometría, y llevar los campos a una entrada que espera fuente?
