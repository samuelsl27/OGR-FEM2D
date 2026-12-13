# OGR FEM2D v0.0.98

**Spec 023, parte A (T1 a T3): Cam-Clay modificado en el motor.** Abierta por la propietaria el
2026-12-13; la spec revisada (D1–D22), el plan y las tareas, y el caso 065 escrito antes de medir,
en su commit (T0, T0b). Sin tocar `rust/`: la ley es de la referencia en Python y la variante de
Rust, ante una fila de tipo 7, integra la fase con ella (D1), como la curva potencial, la
anisótropa y Duncan-Chang.

## Lo nuevo

- **La ley** (D2, D5, D7–D11): `engine/reference/cam_clay.py`, `ModifiedCamClay(m, lam, kappa, n,
  p_ref, shear, constant_nu, ocr, preconsolidation)`, la de Potts y Zdravković (1999) escrita en q:
  f = q²/M² + p′(p′ − pc), asociada; la línea virgen v + λ ln p′ = N (N a p′ = p_ref); K = v p′/κ;
  G constante o ν constante. **El retorno implícito de Borja en su forma de elasticidad variable**
  (la fuente, ap. IX.2.4 y IX.3): el flujo al final del escalón, la elástica volumétrica y el
  endurecimiento integrados exactos con v congelado en el escalón; con ν constante, el G secante
  α Δp′/Δεv^e. Newton local en (Δεv^p, Δγ) con su jacobiano, y la tangente consistente por la
  función implícita. Los invariantes, en compresión positiva dentro de la ley (D8).
- **El estado** (n_state 4): pc, v, εv^p y la marca de la superficie agrandada. Se fija en el
  primer escalón del punto desde su tensión (pc0 = OCR p′0 o el pc0 dado; agrandada hasta la
  tensión, y marcada, si queda fuera; v0 en la línea de hinchamiento por pc0); al final de cada
  escalón, v = vn exp(−Δεv). p′0 ≤ 0 y v ≤ 1, rechazados con el punto (D11).
- **El modo** `DRY` (8, en `laws.py`): plastifica del lado seco, donde ablanda (D12).
- **El motor**: el tipo 7 en la tabla y en `PYTHON_ONLY`; `stress_dependent` (la primera
  corrección con la tangente de la variante, D10); `VALIDATED` con T6 y Q8 en los dos análisis
  (D16); la regla `cam_clay` (D14): ni infinitos, ni acoplamiento al agua, ni valores por punto; el
  SSR la rechaza (D13).
- **El banco**: la probeta calcula cada tramo desde el final del anterior (la reanudación de
  `analysis`, la de `stage_from`: los mismos números) y no todas las fases otra vez en cada tramo.
  Con los 30 tramos de un ensayo de la ficha el coste era cuadrático.

## Lo encontrado

- **La tabla 13.1 del manual del programa de referencia lleva λ y κ cambiados** (la duda 9 de S06,
  regla 6): sus columnas analíticas son la solución cerrada de Potts y Zdravković (ap. VII.2), fila a
  fila con v del principio de cada una, con λ = 0.066 y κ = 0.0077 (los de su tabla 9.3, con los
  mismos v1 = 1.788, M = 1.2 y G/p0′ = 100) y N a 1 kPa: las cinco tablas a 0.26–0.43 % en εa y
  0.06–0.6 % en εv; con los impresos, a un 25–34 % (`comprobaciones/tabla_del_manual.txt`). El
  «v0 ≈ 1.684» de la reproducción P14 era el efecto de los valores cambiados.
- **En la fuente, la (IX.83) lleva κ/λ por κ/v** (la VII.16 lo trae bien): una errata, sin uso.
- **El retorno es de primer orden en el triaxial drenado** (lo advierte la fuente, figs. IX.10 y
  IX.11): con un escalón por fila de la fuente, un 18 % en εa en control de carga cerca del estado
  crítico (`comprobaciones/error_a_priori.txt`).
- **El banco con T3 y Q4** no corre la ley: no están validados con ella (D16).
- **La solución de la §9.7.2 de la fuente** (q = 390.1 kPa, εv = 5.18 % a εa = 20 %) sale de
  nuestra referencia a −0.6 % en los dos con v actualizado (a −0.2 % y −2.7 % con v constante): la
  fuente no dice cómo actualiza v (`comprobaciones/potts_972.txt`).

## Comprobado

- `tests/test_cam_clay_engine_v0098.py` (20): la línea virgen (pendiente λ, segundo orden en el
  escalón) y la de hinchamiento (κ, elástica); el signo; el no drenado sobre la trayectoria de la
  fuente (VII.30) a 1e-9 con 1 y 10 escalones y su estado crítico; las fracciones parciales contra
  la cuadratura; la referencia convergida; la ley convergiendo a ella con orden uno en control de
  carga y de desplazamiento; el pico y el lado seco (`DRY`); el estado crítico (q/p′ → M sin cambio
  de volumen); la tangente contra diferencias en las ramas elástica, húmeda y seca, con G y con ν;
  el estado inicial (OCR, pc0, la superficie agrandada); lo rechazado; kPa y MPa; el punto y la
  probeta con T6 y Q8 en los dos análisis a 1e-8; Rust delega; las reglas; la regla 7 con cada
  parámetro y cada opción. **Mutaciones, 12 de 12.**
