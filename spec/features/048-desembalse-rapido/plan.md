# Plan — Spec 048, desembalse rápido

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D12 de `spec.md` (sin el OK de la propietaria). El
> qué y el porqué, en la spec; aquí, el cómo. **Espera al punto 4 del pedido a OGR-Core** (018-09): lo que sigue
> supone una interfaz del núcleo que aún no existe, y se ajusta a la que llegue.
>
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones, numeradas al abrir la spec
> (A, v0.0.N; B, v0.0.N+1; spec D10), y las comparaciones de D8 con sus datos (EJ-UNS-01 y SLP-120, en la spec).
> El núcleo fijado hoy es `ogr-core` v0.2.36, y en él `TransientStage` sigue con un solo `bcs` por etapa.

## Formulación

### La condición con función del tiempo (D3)

Para una condición c de la fase k con valor v_k y función f (`TimeFunction`, tabla o armónica, spec 028):

    valor(t) = v_k · f(t),     t ∈ (t_{k−1}, t_k],  t absoluto desde el comienzo del transitorio

como el calor (`engine/reference/thermal._at`). Sin función, v_k, como hoy. Una altura total: la altura del
embalse en el paramento. Una infiltración: la intensidad de la lluvia (m/s, positiva hacia el terreno).

Lo que hace el núcleo con eso en cada paso es suyo: Euler implícito con la condición en t_{n+1}, el cambio a cara de
rezume de un nudo cuya altura impuesta baja de su cota (D2, si se acepta), y los pasos dentro de la etapa.

### La referencia de Duhamel (D7, por deducir en T1)

Columna saturada de altura H, lineal (k y Ss constantes, cv = k/Ss), con la altura de la cara superior h₀(t) y la
base impermeable. La respuesta a un escalón unidad de h₀ es la de Terzaghi (`terzaghi.excess` con el cambio de
variable de la cara). Para h₀(t) = h₀(0) − r t:

    h(z, t) = h₀(0) − r ∫₀ᵗ F(z, t − τ) dτ,    F la respuesta al escalón unidad

T1 escribe la serie cerrada que sale de integrar término a término y la comprueba con diferencias finitas finas,
como las de `019-…/comprobaciones/`.

### El balance de la lluvia (D7)

Agua que entra por un tramo de longitud L con intensidad q f(t) entre t_{k−1} y t_k: L q ∫ f(t) dt. Una tabla es
lineal entre puntos: la integral, por trapecios, exacta. Se compara con lo que entra por el tramo en el balance del
núcleo (`results/flow.Balance`).

## Módulos

| Parte | Archivos |
|---|---|
| A (v0.0.N) | `pyproject.toml` y el `.venv` (la fijación del núcleo, en su propio commit, antes); `model/model.py` (`FlowCondition.function`), `model/flow.py` (`stage_conditions`, `_transient_flows`: la condición con su función al núcleo), `model/ogr_file.py` (versión del archivo), `model/fingerprint.py`, `model/edit.py`, `api/ops/flow.py`, `mcp/`, `gui/dialogs/flow.py`, `gui/i18n/`, `model/report_messages.py`, `docs/motor/flujo.md` |
| B (v0.0.N+1) | `validacion/casos/` (SLP-120 caso 2, la columna de Duhamel), `spec/features/048-…/comprobaciones/`, `spec/pendientes.md` |

## El orden

1. La propietaria decide D2 (ampliar el punto 4) y envía el pedido. Se espera la etiqueta del núcleo.
2. Se fija la etiqueta en un commit propio, con la suite entera (AGENTS.md).
3. T1: Duhamel; el desembalse acoplado de D6 en la presa del 047; el coste de los 273 puntos de EJ-UNS-01.
4. Parte A; parte B.

## Riesgos

- **La interfaz del núcleo no es la supuesta** (por ejemplo, una condición por tramos en lugar de una función). El
  modelo se adapta a lo que dé; D3 cambia de forma, no de fondo.
- **La cara de rezume dentro de la fase** (D2): si el núcleo no la trata, el desembalse a una velocidad deja nudos
  con una altura impuesta por encima del agua. Se niega el caso y se dice, o se cierra como limitación.
- **SLP-120 casi repite el 047**: decidir al abrirla si es otro caso (D8).
- **El tiempo de cálculo** de un transitorio largo con una tabla de cientos de puntos: lo dice T1.
