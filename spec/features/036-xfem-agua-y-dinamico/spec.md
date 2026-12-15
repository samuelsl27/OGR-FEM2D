# Spec 036 — XFEM con agua, consolidación y dinámico

> **Borrador de alcance, sin aprobar.** Sale de la partición de la 031, decidida al abrirla el
> 2026-12-15 (031, D1). Solo el **qué** y el **porqué**, sin fórmulas ni decisiones tomadas. **Antes
> de abrirla hay que reevaluarla** como la 031 (contrastar con el código, mirar el núcleo, leer las
> fuentes, convertir las dudas en decisiones); después, plan y tareas con el OK de la propietaria.

## Depende de

- **Spec 031** (la junta XFEM del análisis tensional estático).
- **Specs 017 a 019** (flujo estacionario y transitorio, consolidación) y **028** (dinámico).
- La presión del agua dentro de una junta, que la 015 dejó para la fase 4 y que tampoco tiene la junta
  convencional.

## Contexto y objetivo

Los casos `VER-XFM-11` a `-15` combinan la junta XFEM con el flujo (11), el agua y el SSR (12), la
consolidación con drenes (13) y el dinámico (14, 15). La carpeta B se contradice: T13 dice que el
XFEM funciona con flujo y dinámico, y M04a §3.4 y M26 §2 que activarlo desactiva el dinámico. La
presión enriquecida y el flujo dentro de la junta piden fuentes que no están en la carpeta.

## Historias de usuario

- H1: Como ingeniero quiero un talud con juntas XFEM y agua, con su SSR.
- H2: Como ingeniero quiero la respuesta sísmica de un macizo con juntas XFEM.

## Dudas abiertas

- [NECESITA ACLARACIÓN] **1. La presión en la junta**: ¿continua, discontinua o con flujo propio?
  Fuentes por conseguir: Khoei, Vahab, Haghighat y Moallemi (2014); de Borst (2017), ya en la carpeta,
  clasifica las interfaces poromecánicas.
- [NECESITA ACLARACIÓN] **2. Los drenes** (`DREN`, XFM-13): ninguna spec los tiene; ¿aquí o en una
  del agua?
- [NECESITA ACLARACIÓN] **3. La masa del elemento cortado** en el dinámico: W01 ec. (5.23) la da;
  comprobar el paso crítico y la regla de integración.
- [NECESITA ACLARACIÓN] **4. Los casos**: los cinco comparan con la referencia con juntas
  convencionales y sin geometría completa: ¿qué valida?

## Fuera de alcance

- Lo que la 031 dejó fuera por otras razones: la axisimetría, los cuadriláteros, la propagación, el
  bulón que cruza una junta XFEM y el revestimiento cortado (XFM-16).
