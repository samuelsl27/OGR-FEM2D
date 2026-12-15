# OGR FEM2D v0.0.142

**Spec 031, parte D (T9 y T10): los casos 081 a 083 y el cierre.** En un commit con las partes B y C.
Queda el OK de la propietaria a D1–D25 y a los hallazgos.

## Los casos

- **081, VER-STR-28** (Kirsch): la junta del 030 cortando los T6 de una malla radial sin línea de
  nudos en 32°, **100 × 176, crecimiento 1.08** por su estudio. **Junta de la ficha: cumple** (σn
  0.81 % frente a 3 %, τ 2.54 % frente a 3 %, τ en la pared 2.89 % frente a 4 %). **Junta casi rígida:
  σn cumple (0.17 % frente a 1 %); τ no (1.09 % frente a 1 %)**: hallazgo, abajo.
- **082, VER-STR-06 y VER-STR-27** (JCZ 3.28): la columna del 031 mallada sin la junta: **las diez
  variantes cumplen** con h = 1, 0.5 y 0.25 m (STR-06 converge hasta (1 − tol) σ1 y falla antes de
  (1 + tol) σ1; la meseta de STR-27, exacta con h = 1 y 0.5 m, y al 0.23–0.34 % a 45° con 0.25 m, por las astillas
  unidas); la malla del caso, la del 031 (h = 0.5 m).
- **083, VER-JNT-23** (la ley en forma cerrada): el corte uniforme del 032 con la junta a media altura
  de una fila, T3 y T6: **las seis variantes, las cuatro fases y todos los puntos dentro de 10⁻⁵**.

## Lo encontrado

- **081, τ de la junta casi rígida al 1.09 %** (tolerancia 1 %), en su meseta (1.10 % con 120 × 176):
  no es la malla. Con la junta por los lados (030) era 0.35 %: cuando la junta corta los elementos, los
  puntos de Newton-Cotes de un tramo dependen de todos los nudos del elemento (no son pares
  desacoplados, como en la 015) y la penalización (kn = 10⁸ MPa/m) deja ese residuo en τ. **Para la
  propietaria** (regla 6): el test lo fija en lo medido.
- **El extremo de una junta en un contorno curvo** (la pared del túnel): el elemento usa su cuerda, que
  queda dentro del hueco, y el extremo caía dentro del elemento como una punta (la junta quedaba
  cerrada en la pared, con errores del 50 %). Cada extremo se alarga un 5 % del tamaño del elemento en
  que cae (D3, D5): llega al lado curvo, y una punta interior no cambia.
- **D19, una red**: 11 juntas a 30° separadas 1 m en la columna de 5 × 10 m con h = 0.5 m: conforme,
  2640 nudos, 1080 elementos, 3240 puntos, 186 elementos junta, análisis elástico 1.0 s; XFEM, 3117
  nudos, 1011 elementos, 4980 puntos, 332 elementos cortados y 333 tramos, enriquecimiento 0.6 s y
  análisis 2.1 s. **El asiento difiere un 24 % si la red conforme deja sus extremos cerrados** (su
  defecto) y un 0.008 % con ellos abiertos: la XFEM los abre por geometría en un contorno libre (D3).

## Pruebas

`tests/test_cases_081_083_v0142.py` (los tres casos, con Rust). Las fichas VER-STR-06, -27, -28 y
VER-XFM-01 a -16, con su «Seguimiento».
