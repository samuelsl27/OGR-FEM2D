# Plan — Spec 041, agua, consolidación y térmico

> **Borrador del 2026-12-17**, con las decisiones propuestas D1–D19 de `spec.md` (sin el OK de la propietaria). El
> qué y el porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos.
> **Completado con la reproducción terminada (2026-12-29, sin aprobar)**: las versiones v0.0.N… en el orden (el
> núcleo fijado es hoy la v0.2.36); lo nuevo de N5, N6 y N12 está en `spec.md` (D17, D19 y «Lo que bloquea al
> traductor en el agua»).

Z&T es Zienkiewicz y Taylor (2000), vol. 1; DA11, Dall'Amico, Endrizzi, Gruber y Rigon (2011). Convenio del motor:
tracción positiva, p positiva en compresión, σ = σ′ − p m (regla 10; 010, D1).

## Formulación

### El embalse exacto (D2)

En un lado de embalse, con N las funciones de forma del lado (2 o 3 nudos) y (x(s), y(s)) su geometría, s ∈ [0, 1]:

    t(s) = −γw max(0, y_w − y(s)) n(s)        (presión normal, empuja)
    f_a = ∫ N_a(s) t(s) |J(s)| ds  (× 2π x(s) en axisimetría)

como `loads.edge_forces` (la misma integral de Z&T que cita). y(s) es lineal en un lado recto y cuadrática en uno
curvo de T6: s₀, donde y(s₀) = y_w, es la raíz en [0, 1] (si no hay, el lado está entero mojado o entero seco).
Gauss-Legendre sobre el tramo mojado es exacto, porque el integrando es un polinomio a trozos con su salto en s₀.
El nivel y γw los da el modelo en el `EdgeLoad`: el motor no conoce superficies (regla 11).

### El agua de la grieta (D3)

`TensionCrackProperties(mode=USE_WATER_TABLE | USE_PIEZOMETRIC, piezo_id=…)` y `water_level_at(x, top, bottom,
water_table=…, piezos=…)`, del núcleo, con un objeto que lleve `.polyline` = los vértices de la superficie
nombrada. Antes, `model/cracks.py` comprueba que la superficie cubre la x de cada punto de la zona.

### mv de la elasticidad (D5)

    Eoed = E (1 − ν) / ((1 + ν)(1 − 2ν))      (terzaghi.oedometric, spec 019)
    Ss = γw (1/Eoed + n/Kw)                   (sin Kw: Ss = γw/Eoed)

En una dimensión, con la tensión total constante, la continuidad de Biot (Z&T 19.77, con 1/M = n/Kw) queda en
(mv + n/Kw) γw ∂h/∂t = k ∂²h/∂z², que es el transitorio de la 018 con ese Ss: por eso el desacoplado es exacto ahí.
Se calcula en `model/flow.core_properties`, el único sitio de Ss, con el material de la fase.

### El exceso inicial (D6)

Por deducir en T1. Lo que se sabe: en el instante no drenado con agua incompresible, Qᵀ Δu = 0. Un pₑ₀ sin la carga
que lo lleva deja f_int(σ′) − Q pₑ₀ ≠ f_ext y Δu no puede equilibrarlo sin cambiar el volumen. En Terzaghi, pₑ₀ = q
va con la carga q.

### U (D7)

    U(t) = 1 − ∫ pₑ(t) dV / ∫ pₑ(t₀) dV        (sobre los elementos acoplados de la fase)

pₑ lineal en las esquinas del T6/C3 (019, D3), integrada con la regla del elemento: exacta con lados rectos. La
referencia, Terzaghi: U = 1 − Σ (2/M²) e^(−M² Tv), M = π(2m + 1)/2 (`terzaghi.degree`).

### S ∂pₛ/∂t (D8)

Con p = pₛ + pₑ en la continuidad, S ṗ = S ṗₛ + S ṗₑ. Hoy solo se lleva el segundo. En un paso de tₙ a tₙ₊₁ de una
fase de duración T, con pₛ lineal en la fase:

    filas de p:  −[Qᵀ Δu + S Δpₑ + S Δpₛ + Δt H (pₑ,ₙ + θ Δpₑ)] = 0,    Δpₛ = (pₛ,ₖ − pₛ,ₖ₋₁) Δt / T

Por comprobar en T1 sobre Z&T (19.77) y (19.79). Cómo entra hoy el cambio de pₛ en las filas de u (como carga de la
fase), en `engine/analysis.py`.

### La temperatura lineal en un tramo (D9)

Con L la longitud de la cadena del tramo y ℓ(n) la longitud recorrida hasta el nudo n (sus nudos de esquina y
medios, sobre los segmentos):

    T_n = T_a + (T_b − T_a) ℓ(n)/L,   multiplicada por f(t) si la hay

Un campo lineal es solución exacta de la conducción estacionaria homogénea, y el elemento lo contiene: la prueba de
la parcela.

### El agua que se hiela desde el flujo y la retención (D10)

- θ «del flujo»: `results/flow.as_stored` → `water_content` por triángulo del flujo. Cada punto del calor toma el
  del subtriángulo que lo contiene (la regla de `model/flow`, D1 de la 017).
- La curva «desde la retención» (DA11, ecs. 17 y 19; por releer en T1):

      T* = T_m + g T_m ψ_w0 / L_f
      ψ(T) = ψ_w0 + L_f (T − T*) / (g T*)      para T < T*
      θ_w(T) = θ_vG(ψ(T)),  f(T) = θ_w(T) / θ

  con θ_vG la retención de van Genuchten del material (018, D3) y T en kelvin. La pendiente que pide la entalpía
  (033), df/dT = θ_vG′(ψ) (L_f/(g T*)) / θ, analítica.

## Módulos

| Parte | Archivos |
|---|---|
| A | `engine/model.py` (`EdgeLoad`), `engine/reference/loads.py`, `engine/analysis.py` (`_cut_edge_forces`), `model/water.py` (`_ponded`), `model/cracks.py`, `model/model.py` (`CRACK_WATERS`, `TensionCrack`), `model/import_slip2d.py`, `gui/dialogs/flow.py`, `gui/dialogs/thermal.py`, `api/ops/flow.py`, `model/report_messages.py`, `gui/i18n/` |
| B | `model/model.py` (`Hydraulic`, `Stage`), `model/flow.py` (`core_properties`), `engine/reference/coupling.py`, `engine/analysis.py`, `model/translate.py`, `results/` (U), `gui/interpret/`, `report/`, `docs/motor/consolidacion.md`, `docs/motor/flujo.md` |
| C | `model/model.py` (`ThermalCondition`, `FreezingWater`), `model/thermal.py` (`stage_conditions`, `engine_water`), `engine/reference/freezing.py`, `results/calculate.py`, `gui/dialogs/thermal.py`, `docs/motor/termico.md` |
| D | `validacion/casos/` (CON-07, nuevo; 048), `tests/`, `spec/pendientes.md` |
| Todas | `model/ogr_file.py` (versión 35), `model/fingerprint.py`, `model/edit.py`, `api/ops/`, `mcp/` |

## El orden

1. T1, sin tocar nada: las medidas y las lecturas de abajo.
2. A (v0.0.N): primero REP-29 (no mueve números), después D3 y D2 (el que mueve casos, al final de la parte).
3. B (v0.0.N+1): D5 y CON-07; D7 (U); D8; D6 solo si T1 dio una definición.
4. C (v0.0.N+2): D9; D10.
5. D (v0.0.N+3): los casos, el cierre en `pendientes.md`.
6. E (v0.0.N+4), si entra: D17, D18 (los dos tocan `model/flow.py`) y D19.

## Riesgos

- **D2 mueve los casos 023 y 047** (y quizá otros con embalse). Si el 023 sale de su 5.5 %, se para y se reporta:
  cambiar la integración no es cambiar la malla, pero cambia el número del caso.
- **D5 con n/Kw**: hoy un transitorio con Kw dado no lo suma; un modelo con mv de la elasticidad y Kw dará un Ss
  mayor que uno con mv dado. Solo afecta a la opción nueva.
- **D6 puede no tener una definición en equilibrio**: entonces se cierra.
- **D8 cambia los casos con Kw finito y pₛ que cambia** en una consolidación. T1 busca con `grep` si hay alguno
  (los 048 a 051 son incompresibles).
- **D10**: las unidades de DA11 (ψ en m o en mm, T en K) y el signo de ψ. Un error ahí no lo ve ninguna
  identidad interna: T1 relee el §2.
- **El archivo 35** coincide con otras specs abiertas a la vez. La versión del archivo se fija al abrirla.
