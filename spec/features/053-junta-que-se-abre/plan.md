# Plan — Spec 053, la junta que se abre y se cierra

> **Aprobado con la spec el 2026-12-30.** T1 no ha cambiado ninguna decisión. Antes de programar se vuelve a leer contra
> el `main` que dejen los PR 8 y 9 (D15).

## Enfoque

El cambio cabe en `update_point`: antes del retorno de hoy se suma el hueco al salto, y después, si el punto acaba
abierto, su tracción se anula y el hueco se guarda. Los retornos de Lourenço y de Barton-Bandis no se tocan. Lo demás
es llevar la casilla nueva por el estado, el archivo de resultados y los textos.

## Archivos que se tocan

| Archivo | Qué cambia | RF |
|---|---|---|
| `ogr_fem2d/engine/reference/joint.py` | `STATE` de 7 a 8; `update_point`; las notas del módulo y sus fuentes | RF-1 a RF-4, RF-8 |
| `ogr_fem2d/results/store.py` | `_write_joints`, ocho columnas; `_read_joints`, las siete de antes con hueco 0 | RF-6 |
| `ogr_fem2d/model/report_messages.py` y `gui/i18n/es_report.py` | el valor y el porqué de «juntas: abiertas a tracción» | RF-7 |
| `docs/motor/juntas.md`, `docs/motor/interfaz.md`, `docs/resultados/formato.md` | la junta abierta, el estado y su columna | RF-7 |
| `tests/test_joints_engine_v0053.py` | los dos tests de D13 | RF-2 |
| `tests/test_joint_gap_v0NNN.py` | nuevo | todos |
| `validacion/casos/` | los casos nuevos, con los números libres al hacerlos | — |

`joint_initial_states` y `segment_initial_states` usan ya `jt.STATE`: ganan la casilla sin tocarlas.

## Formulación

Convenio del motor: tracción positiva (regla 10); δn positivo al abrirse. Estado al empezar el escalón: σ₀, τ₀ y
g₀ ≥ 0. Si g₀ > 0, σ₀ = τ₀ = 0. Incremento del salto: Δδn, Δδs.

    σ_tr = σ₀ + kn (g₀ + Δδn)
    τ_tr = τ₀ + ks Δδs

1. **Abierta al empezar** (g₀ > 0) y σ_tr > 0: sigue abierta. σt no cuenta, porque no hay nada unido.
2. **Si no**, el retorno de hoy con σ_tr y τ_tr (Lourenço 1996, ecs. 4.6, 4.15 y 4.33; o Barton-Bandis). Si acaba en
   el corte a tracción o en la esquina, se abre.
3. **Abierta al acabar**: σn = 0, τ = 0, tangente nula, g = σ_tr/kn y modo «abierta». El deslizamiento del escalón,
   |τ_tr|/ks, se suma al plástico, como hoy en la esquina.
4. **Cerrada al acabar**: g = 0 y el resultado del retorno.

La condición de contacto (g > 0 sin presión; presión solo con las caras juntas, con penalización kn) es la de
Cerfontaine y otros (2015), ecs. 2, 5 y 6. Que g sea σ_tr/kn cuando la junta estaba comprimida o a tracción es la
penalización misma: al quedar sin tracción, las caras recuperan lo que el muelle había cedido. Las tres ecuaciones,
comprobadas en su página en T1.

**La marca de la residual** no cambia: un par sin marcar que se abre llega a su pico, se marca y el escalón se repite.

**La tangente** de un par abierto es nula. En el paso de cerrado a abierto la tracción salta (de σt a 0, y el corte de
hasta c a 0): no hay derivada, y ahí Newton puede necesitar más iteraciones o partir el escalón.

## Decisiones de diseño

- **El hueco, en una casilla propia.** No se puede sacar de δn, que mezcla el muelle, la dilatancia y la tracción con
  la que entró la junta.
- **Al final del estado**, para que las siete casillas de hoy conserven su sitio.
- **Quitar solo la cohesión no basta.** Sin guardar el hueco, la junta que desliza abierta recupera los c de corte en
  el escalón siguiente, porque la ley no sabe que sigue abierta (`evaluacion.md`, §3).
- **Dentro de la ley y no con marca** (D6). Es más simple, y en lo medido da lo mismo con 5, 10 y 40 pasos. La 008 vio
  que una caída instantánea dentro de las iteraciones podía depender del camino, en puntos que comparten la carga. Por
  eso T1 lo midió con tres mallas: no depende.

## Estrategia de pruebas

- **Punto**: el ciclo de `evaluacion.md`, §3, con Mohr-Coulomb con y sin residual y con Barton-Bandis; σt > 0; kn = 0;
  la elástica, igual que antes; la tangente contra diferencias finitas dentro de cada modo.
- **Elemento y variantes**: Rust igual que la referencia en el ciclo de dos bloques; un tramo XFEM igual que la junta
  conforme.
- **Fases**: el hueco pasa de una a otra; la junta que sale y vuelve entra con 0.
- **Dinámica y agua**: el bloque que sale hacia arriba y vuelve a caer, contra el tiro vertical, y el bloque con presión
  de agua uniforme, contra la cuenta en efectivas. Los dos salen de T1 y tienen solución a mano.
- **Archivo**: lo que se lee (`Results.outcome`) es lo que dio el motor, con el hueco. Un `.h5` de siete columnas se
  abre.
- **Mutaciones**: quitar la suma del hueco, dejar c en lo abierto y contar σt con la junta ya abierta tienen que hacer
  fallar algún test cada una.
- **Casos**: los cuatro de la spec. **El banco**, antes y después.

## Riesgos

| Riesgo | Cómo se ve |
|---|---|
| La caída depende del camino con otras mallas o cerca del vuelco | T1: no pasa |
| Modelos que hoy convergen dejan de hacerlo, porque la cohesión sujetaba una pieza ya suelta | El banco y los ejemplos con juntas. Es un resultado más real, pero hay que decirlo en el changelog |
| La tangente singular del 037 con c = 0 ([038-02](../../pendientes.md#p-038-02)) empeora | T1: no empeora; las dos leyes se paran en el mismo punto |
| Un resultado anterior, calculado con la ley de hoy, se toma por bueno | D11: el programa dice qué versión lo escribió; el changelog pide recalcular |
| Los resultados se separan del programa de referencia donde algo se abre | Los casos de tipo `comparacion` con juntas, revisados uno a uno |
