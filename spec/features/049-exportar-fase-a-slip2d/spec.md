# Spec 049 — Exportar una fase al `.ogr` de OGR Slip2D

> **Borrador del 2026-12-17**, preparado en la sesión del plan de cierre para la sesión que la resuelva; sus
> decisiones van para el OK de la propietaria al abrirla. **Completado con la reproducción terminada (2026-12-29, sin
> aprobar)**, con el §4 de `spec/analisis-reproduccion-2026-12-29.md` (lo caducado): el núcleo que fijan los dos
> programas, la v0.0.181, D12, D13 y el riesgo del plan. La reproducción terminada no le añade nada más. Es la
> spec 049 del plan de cierre (`spec/plan-de-cierre.md`, §1). Recoge 2 entradas de `spec/pendientes.md`:
> - [004-01](../../pendientes.md#p-004-01), exportar una fase del modelo al `.ogr` de equilibrio límite;
> - [004-05](../../pendientes.md#p-004-05), lo que la apertura de un `.ogr` de OGR Slip2D no trae.
>
> Ningún REP de la reproducción de los ejemplos del programa de referencia es de esta spec. **El formato `.ogr`
> es de OGR Slip2D** (del `Project` de OGR-Core) y aquí no se toca: lo que haga falta de allí va como pedido
> (`spec/pedidos/nota-ogr-slip2d-2026-12-17.md`, que ya anuncia esta spec en su punto 1).
>
> **Las decisiones de fondo**, para revisar primero: **D2** (escribir con el `Project` del núcleo fijado),
> **D4** (las excavaciones y los huecos), **D5** (qué resistencia va con cada ley), **D7** (el agua de una fase
> con flujo por elementos finitos, como rejilla de presiones) y **D10** (qué se trae aún al abrir: solo los
> soportes).

## Revisión del 2026-12-17

### Lo que hay hoy en el código (v0.0.178)

- **Abrir un `.ogr`**: `model/import_slip2d.py` (701 líneas), `open_slip2d(path)`. Lee con `Project.load` del
  núcleo fijado (`ogr-core` v0.2.36 desde la v0.0.181; en la v0.0.178, la v0.2.26) y devuelve el modelo y un
  `Report` con lo que vino (`brought`), lo que no (`not_brought`) y lo que se puso por defecto. Menú «File >
  Import OGR Slip2D Model…» (`gui/menus.py`) y la operación `project_open` (`api/ops/project.py`).
- **Exportar no existe**: ni función, ni menú, ni operación. El menú «File» tiene «Export Image» y nada más.
- **El núcleo sabe escribir un `.ogr`**: `ogr_core.project.Project` tiene `to_dict()` y `save(path)`, con
  `FILE_FORMAT_VERSION = "0.1"`. OGR Slip2D y FEM2D fijan los dos el núcleo en `v0.2.36` (FEM2D desde su
  v0.0.181; mirado el 2026-12-29 en los dos `pyproject.toml`), y esa versión escribe `"0.1"` (mirado en el núcleo
  instalado en el `.venv`).
- **Lo que el `Project` del núcleo no tiene** (ADR-0004): E y ν, contornos de excavación o de fase, arcos en los
  segmentos, fases. Tiene contornos `EXTERNAL`, `MATERIAL`, `WATER_TABLE`, `PIEZOMETRIC`, `DRAWDOWN` y
  `TENSION_CRACK`; materiales con su modelo de resistencia (`materials/builtin_models.py`: Mohr-Coulomb,
  no drenado, «Infinite Strength», «No Strength (water)», Hoek-Brown generalizado y clásico, curva potencial,
  Barton-Bandis y otros); cargas repartidas y lineales; soportes; sismo; rejillas de presión (`TOTAL_HEAD`,
  `PRESSURE_HEAD` y **`PORE_PRESSURE`**, `hydraulic/water_pressure_grid.py`).
- **004-05 ya está hecho en buena parte** (hallazgo): la spec 020 (D20) trae al abrir el sismo, las grietas de
  tracción y la curva potencial (con c = 0 y sin ondulación), y los no drenados como Mohr-Coulomb con φ = 0.
  Lo que sigue sin venir, según el propio módulo: **los soportes**, las búsquedas y los métodos, la
  estadística, el agua por elementos finitos de Slip2D, el desembalse, el exceso de presión, la succión de una
  rejilla, φ_b, el exceso del sismo y los acelerogramas, y la curva potencial con c o con ondulación.
- **Lo que tiene un equivalente aquí para los soportes** (spec 014 y 016): los bulones de `BOLT_KINDS`
  (`END_ANCHORED`, `FULLY_BONDED`, `INTERFACE`, `TIEBACK`) y el geosintético como interfaz estructural
  (`GEOSYNTHETIC`, 016, D5).

*Completado con la reproducción terminada (2026-12-29, sin aprobar)*: este apartado es de la v0.0.178. Entre
medias solo han entrado la v0.0.180 (sin institución en «Acerca de», los instaladores, los READMEs y las cabeceras)
y la v0.0.181 (núcleo v0.2.36). La v0.0.181 toca la apertura: un `.ogr` con el contorno exterior cruzado o que se
toca, del que no sale un terreno único, se rechaza con el mensaje de este programa, y con la v0.2.26 daba un error
interno (`docs/changelog/CHANGELOG_v0.0.181.md`; test `TestAnExternalThatFoldsBack`). **A revisar al abrir**: lo
que se dice arriba del `Project` del núcleo (lo que tiene y lo que no) y de lo que la apertura no trae se leyó con
la v0.2.26. Según el changelog de la v0.0.181, lo que traen las versiones 0.2.27 a 0.2.36 es casi todo de los
métodos de equilibrio límite de OGR Slip2D, y ninguna pide nada a este programa; no se ha mirado si el `Project`
ganó algo que la exportación o la apertura deban tratar.

### Las fuentes

- **No hay cálculo**: es una conversión. Lo que hace el programa de referencia al exportar está en el análisis
  de interfaz, fuera del repositorio (`Doc_Guia/Analisis_interfaz_funcionamiento/`, la ficha M02 del menú File,
  la misma que cita el ADR-0004), §6.2 (exporta la fase elegida; las excavaciones subterráneas como contorno relleno con un material por
  defecto; los bulones como soporte; los revestimientos se ignoran; juntas e interfaces como contornos de
  material; una ley sin equivalente, como Mohr-Coulomb por defecto) y §5.2 (lo inverso).
- **Para comprobar el resultado en Slip2D** (D11): Griffiths y Lane (1999), ya en la bibliografía, dan para su
  ejemplo 1 (el caso 019) el factor de Bishop y Morgenstern, **1.380** (pág. 392).

### Decisiones

**Alcance**

- **D1. Las 2 entradas**: exportar una fase (004-01) y, al abrir, traer los soportes (lo que queda de 004-05).
  Las búsquedas, los métodos y la estadística no tienen sentido aquí y se cierran como hoy (el informe lo dice).

**Cómo se escribe**

- **D2. Con el `Project` del núcleo fijado**, construido en memoria y guardado con `Project.save`. Nada del
  formato se escribe a mano. Si el `Project` no puede guardar algo, no se exporta y se dice.
- **D3. La fase la elige el usuario**; por defecto, la que se ve. Del modelo se toma lo que vale **al final de
  esa fase**: los materiales de `Assignment.material_in(k)`, las excavaciones de `excavated[k]`, las cargas por
  su factor de esa fase (total = factor × valor, regla 10), kh y kv de la fase, el agua de cada material en esa
  fase.
- **D4. Las excavaciones**:
  - una región excavada que toca el contorno exterior **cambia el contorno exterior**: el nuevo es el borde de
    la unión de las regiones que quedan;
  - una que no lo toca (un túnel) se queda como región con un material **«No Strength (water)» y peso 0**, el
    que el núcleo describe para un hueco («Used for water bodies or open voids»);
  - los arcos se discretizan en cuerdas con la tolerancia del mallador, y se dice.
- **D5. La resistencia de cada ley** (el informe dice cada una):
  - Mohr-Coulomb, Hoek-Brown y la curva potencial: la suya;
  - Drucker-Prager: el Mohr-Coulomb de su c y su φ;
  - el endurecimiento y ablandamiento, y Hardening Soil: el Mohr-Coulomb de su c y su φ límite (los de la
    rotura);
  - Mohr-Coulomb con valores residuales: la de pico;
  - elástica, anisótropa, Duncan-Chang y Cam-Clay: **sin equivalente**: un Mohr-Coulomb con c y φ que el
    usuario tiene que dar, y el informe lo pide. *Alternativa*: «Infinite Strength», que no deja pasar una
    superficie por ese material.
  - La roca diaclasada: la de su matriz; sus familias no van (Slip2D tiene sus modelos anisótropos, pero la
    correspondencia no es directa) y se dice.
  - E, ν y los parámetros que el equilibrio límite no usa no van.
- **D6. Lo demás**:
  - las cargas repartidas y puntuales de la fase, con el convenio de la normal de Slip2D (el inverso de la
    apertura, 004, D6);
  - el sismo de la fase: kh con el sentido de la rotura que dé su signo, y kv con el signo cambiado (el inverso
    de 020, D20);
  - las grietas de tracción, como `TENSION_CRACK`;
  - los bulones como soportes (`END_ANCHORED` → anclado en el extremo; `FULLY_BONDED`, `INTERFACE` y `TIEBACK`
    → los de Slip2D con adherencia; capacidad la suya, residual 0), y el geosintético como soporte geosintético;
  - **no van**, y se dice: los revestimientos, las juntas, las interfaces, los pilotes, los contornos
    infinitos, las condiciones de contorno, la malla y los resultados del cálculo, salvo el agua de D7.
- **D7. El agua de la fase**:
  - si el agua de los materiales es una superficie (nivel freático o piezométrica), la superficie;
  - **si viene de un flujo por elementos finitos o lleva exceso de presión** (consolidación), una **rejilla de
    presiones `PORE_PRESSURE`** con la presión de los nudos de esa fase, del archivo de resultados (hace falta
    el modelo calculado). Cada material con agua la toma de la rejilla.
  - El número de puntos de la rejilla, limitado (el interpolador TPS del núcleo resuelve un sistema denso con
    todos): por defecto los nudos de esquina, uno de cada N, con N tal que no pasen de un máximo (T1 lo mide).
  - *Alternativa*: solo superficies; una fase con flujo no se exporta.

**Lo que se trae al abrir (004-05)**

- **D8. Los soportes de Slip2D al abrir**: los que tienen equivalente, como bulones (anclado en el extremo,
  con adherencia y los tirantes) y como geosintético, con los valores por defecto que hagan falta (la rigidez,
  E), dichos en el informe (regla 12). Los demás (micropilote, el definido por el usuario y los que el núcleo
  tenga sin equivalente), no vienen y se dicen.
  - *Alternativa*: no traer soportes y cerrar 004-05. Un bulón traído así pide datos que Slip2D no tiene.
- **D9. La curva potencial con c o con ondulación** (020, D20) sigue sin venir. Se cierra en 004-05.

**La interfaz, la comprobación y el pedido**

- **D10. Lo que se ve**: «File > Export > OGR Slip2D Model…» con la fase, y un informe como el de la apertura
  (lo que fue, lo que no, lo que se puso); la operación de la API y del MCP con el mismo informe. Reglas 2, 3 y
  12.
- **D11. La comprobación**:
  - **ida y vuelta** (test): exportar el caso 019 y abrirlo con `open_slip2d` da la misma geometría (las
    regiones con su área), los mismos materiales en lo que el equilibrio límite usa, el agua y las cargas;
  - **con OGR Slip2D** (a mano o con su MCP, fuera de la suite): el caso 019 exportado, con Bishop, frente al
    1.380 de Griffiths y Lane (1999, pág. 392). Es una comparación externa de que lo exportado es el modelo.
- **D12. El pedido a OGR Slip2D**, para añadir a la nota (sin enviar nada sin el OK de la propietaria):
  - que confirme que abre un `.ogr` escrito con el núcleo que fija FEM2D y qué hace con lo que no conoce.
    *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: hoy los dos programas fijan la v0.2.36
    (antes decía v0.2.26 aquí y v0.2.30 en Slip2D); si al abrir la spec fijan versiones distintas, el pedido dice
    cuáles;
  - si quiere una marca de origen («exportado de OGR FEM2D, fase …») en un campo que ya tenga el `Project`.
- **D13. Versiones**: una para exportar (D2–D7, D10, D11) y otra para los soportes al abrir (D8, D9).
  *Completado con la reproducción terminada (2026-12-29, sin aprobar)*: las versiones se numeran al abrir la spec,
  a partir de la que tenga `main` ese día: v0.0.N para exportar y v0.0.N+1 para los soportes (`main` está en la
  v0.0.182 el 2026-12-29).
- **D14. Lo que no se toca**: OGR-Core, OGR-GUI y OGR Slip2D.

## Contexto y objetivo

Lo natural en la suite es analizar un talud por elementos finitos y comprobarlo por equilibrio límite, o al
revés. FEM2D ya abre el modelo de OGR Slip2D; falta el camino de vuelta: llevar una fase concreta (con sus
excavaciones, sus cargas y su agua, también la de un flujo calculado) a un `.ogr` que Slip2D abra y en el que
solo haya que definir la búsqueda.

## Usuarios / actores

El ingeniero que compara el factor de seguridad del SSR con el de equilibrio límite; el agente vía MCP, que
encadena los dos programas.

## Historias de usuario

- H1: Como ingeniero quiero exportar la fase final de una excavación a Slip2D y buscar allí la superficie
  crítica.
- H2: Como ingeniero quiero llevar las presiones de un flujo calculado aquí a Slip2D como una rejilla.
- H3: Como ingeniero quiero saber qué no se ha exportado y qué tengo que completar.
- H4: Como ingeniero quiero que los bulones de un `.ogr` vengan al abrirlo.

## Requisitos funcionales (EARS)

- RF-1: CUANDO el usuario exporta una fase, EL SISTEMA escribe un `.ogr` con el `Project` del núcleo (D2), con
  lo que vale al final de esa fase (D3).
- RF-2: EL SISTEMA convierte las excavaciones de la fase en el contorno exterior o en regiones sin resistencia
  (D4).
- RF-3: EL SISTEMA da a cada material la resistencia de D5, y SI una ley no tiene equivalente, ENTONCES lo dice
  y pide su c y su φ.
- RF-4: CUANDO el agua de la fase viene de un flujo o lleva exceso de presión, EL SISTEMA la escribe como
  rejilla de presiones (D7); SI el modelo no está calculado, ENTONCES lo dice y no exporta esa agua.
- RF-5: EL SISTEMA da un informe de lo exportado, lo que no y lo que se puso (D10, regla 12).
- RF-6: CUANDO se abre un `.ogr` con soportes, EL SISTEMA trae los que tienen equivalente (D8) y dice los
  demás.

## Validación numérica

- **No hay cálculo propio**: la conversión se comprueba con la ida y vuelta (D11), que es una identidad.
- **Externa**: el caso 019 exportado y calculado en OGR Slip2D por Bishop, frente a Griffiths y Lane (1999),
  1.380. Fuera de la suite, porque Slip2D no es una dependencia de este programa.
- La rejilla (D7): en una fase hidrostática, la presión interpolada en Slip2D (o por el núcleo, aquí) igual a
  γ_w (h − y) en puntos de prueba (el TPS reproduce un plano exacto, según su módulo).

## Requisitos no funcionales

- Exportar no cambia el modelo ni sus resultados.
- La rejilla, de un tamaño que el núcleo interpole en segundos (T1 lo mide).

## Casos límite

- Una fase con todo excavado o sin contorno exterior que quede: no se exporta, y se dice.
- Una excavación que parte el terreno en dos trozos: se exporta el mayor y se dice (o no se exporta; T1).
- Un modelo axisimétrico: no se exporta (el equilibrio límite es plano).
- Unidades imperiales: las del `Project` del núcleo (se guarda en kPa).
- Un modelo sin calcular con agua de flujo (RF-4).
- Un material sin región en la fase: no va.

## Fuera de alcance

- Que Slip2D abra un `.ogrfem2d` (004-02, cerrado aquí y entregado a su sesión).
- Exportar la malla, las tensiones o los resultados (salvo la rejilla de D7).
- Las búsquedas, los métodos y la estadística de Slip2D al abrir.
- Cambiar el formato `.ogr` o el núcleo.

## Criterios de finalización

- [ ] Todos los RF con su test en verde
- [ ] La ida y vuelta del caso 019; la comprobación en Slip2D anotada en el changelog
- [ ] Todo texto nuevo con traducción española; la acción en el menú «File»
- [ ] El pedido de D12, añadido a la nota de Slip2D (sin enviar)
- [ ] Las 2 entradas, marcadas en `spec/pendientes.md`; lo que quede, anotado
- [ ] Al cerrarla la propietaria, la carpeta pasa a `spec/completed/` con las rutas que la citan

## Dudas abiertas

- [NECESITA ACLARACIÓN] D5: una ley sin resistencia de equilibrio límite, ¿Mohr-Coulomb que el usuario completa,
  o «Infinite Strength»?
- [NECESITA ACLARACIÓN] D7: ¿la rejilla de presiones del flujo, o solo las superficies?
- [NECESITA ACLARACIÓN] D8: ¿traer los soportes al abrir, o cerrar 004-05?
