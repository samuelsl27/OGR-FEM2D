# OGR FEM2D v0.0.62

**Spec 016, parte E: los casos 034 a 037 y el cierre.** En `main`; no toca `rust/`. **Cerrada el
2026-12-08 por la propietaria**, que aprobó D2–D4, D6, D8–D11, D13, D14 y D16–D18.

## Los casos

| Caso | Ficha | Malla (estudio) | Resultado |
|---|---|---|---|
| 034 | VER-STR-01, contorno a 3a e infinito | graduada, 64 nudos en el hueco y ventana de 0.2 m (64/0.2, 128/0.1, 256/0.05) | Hidrostático: u_r 0.023 %, σθ 0.37 % (tol. 0.5 %). K = 0.5: u_r 0.047 %, σθ 0.70 % (tol. 4 %). Fijo a 3a: u_r −22 % y −29 % |
| 035 | VER-STR-07, contorno a 5a e infinito | cuarto de corona 16 × 16 (8, 16, 32) | N a 0.38 % adherido y a 0.18 % con deslizamiento total (Schwartz y Einstein 1980, 2.3a) (tol. 2.25 %). Fijo a 5a: 8.2 % y 6.0 % |
| 036 | VER-STR-31, pilote | ventana de 0.5 m (0.5, 0.25, 0.125: la misma meseta) | La meseta entre +0.5 % y +1 % de Q_s = 271.4 kN y de Q_s + Q_b = 493.4 kN (tol. 3 % y 2 %; la referencia, +3.3 % y +1 %) |
| STR-21 | VER-STR-21, identidad (D16) | la del caso 029, 8 anillos hasta 6 m | El contorno a 6 m e infinito frente al de 50 m fijo: T en cabeza −0.10 % y +0.21 %, u_r(a) +0.25 % y +0.23 % (anclados y adheridos; tol. 1 %, fijada después de medir: identidad). Fijo a 6 m, u_r(a) −12 % y −10 % |
| 037 | VER-SLP-24, comparación en los círculos A y B (decisión de la propietaria) | — | OGR Slip2D, Spencer: A 1.231, B 1.222 (Bishop 1.233 y 1.223; sin el geosintético 1.176 y 1.167); Slide2 1.23 y 1.22, Borges y Cardoso 1.25 y 1.19. La búsqueda, 0.875 en la cara. El SSR, sin medir: hallazgo |

## Lo que se encontró (regla 6)

- **El pilote (caso 036)**: con la junta del fuste escalada entera por perímetro/(2S), la componente
  normal también lo estaba; el terreno que converge sobre la línea del pilote se equilibraba con una
  tensión normal ~9 veces la del terreno (−724 kPa a 4.4 m frente a γz = 88) y el pilote aguantaba 3
  veces la carga de Coulomb. **Decisión de la propietaria del 2026-12-08**: la escala solo en el corte
  (su rigidez y su resistencia); la normal entera, como un muro en deformación plana. Con ella, la
  meseta a +0.5–1 %. En `engine/reference/joint.py` (`SystemJoint.scale`) y en D7.
- **El SSR del caso 037 no se puede medir tal como se escribió** (la propietaria decidió comparar los
  círculos A y B y dejarlo como hallazgo):
  1. el relleno superior (c′ = 0, φ′ = 35°) tiene la cara a 39° (1.23H:1V): rompe con
     F ≈ tan 35°/tan 39° = 0.86 (OGR Slip2D, 0.875 en la cara, que el refuerzo no cruza); el 1.15 de la
     referencia es un mecanismo profundo y la ficha no dice cómo evita la cara;
  2. **corregido al cerrar**: en elementos finitos la fase del peso con F = 1 no converge, pero **no por la
     cara**, como se dijo primero: con c′ = 0 tampoco converge con φ′ = 45° en los rellenos (la cara
     estable), y con c′ = 1 kPa converge con los φ′ de la ficha (malla uniforme de 2 m, que no forma el
     mecanismo superficial). La causa, el relleno sin cohesión en la superficie libre: con tensión nula,
     en el vértice del cono de Mohr-Coulomb, sin rigidez;
  3. con el geosintético (y c′ = 1 kPa en los rellenos), la tangente es singular en el paso 5 con sus
     juntas de c = 0 sin tracción; con juntas elásticas, o con c = 10 kPa y 10 kPa de tracción, converge.
  2 y 3 son del motor y de la entrada de las juntas: no se corrigen aquí (regla 6), para una spec
  posterior. El caso sigue sin malla (`PENDING`, con ese motivo).
- **Las cotas de las tolerancias de 034 y 035 eran holgadas**: la parte (a/r)³ del campo que el
  elemento 1/r no lleva, tomada sin atenuar desde el contorno, daba 4 % y 2.25 %; lo medido, 0.70 % y
  0.38 %.

## El cierre

- Las fichas VER-STR-01, -07, -21, -31 y VER-SLP-24 con su «Seguimiento»; S06, duda 13.
- Los RF, uno a uno, en `spec/completed/016-.../tasks.md` (T19).
- La regla 7: A, 15 de 15; B, 4 de 4; C, 5 de 5; la escala del fuste: con la normal escalada otra vez
  (la mutación), fallan su test del motor y el caso 036.
- La regla 12: el polo y los tramos infinitos, la entrada de las juntas de una interfaz, S, el
  perímetro y el factor de cada pilote, J y la resistencia de cada geosintético, junto al resultado.
- El caso 037, en los círculos A y B; su SSR, un hallazgo (arriba).

## Tests

- `tests/test_cases_034_037_v0062.py` (7): 034 con su malla y su contraste fijo, 035 adherido y con
  deslizamiento, 036 con y sin punta, la identidad de STR-21; y del 037 (2), que el archivo de OGR
  Slip2D es el modelo del caso, que A y B cortan el geosintético y que la cara no se sostiene.
- `tests/test_interface_engine_v0058.py`: la escala multiplica el corte y no la normal.
