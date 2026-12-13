# OGR FEM2D v0.0.95

**Spec 022, parte F3 (T14 y T17): el caso 062 (`VER-STR-29`), y los casos 063 y 064 escritos antes
de medir.** Las zapatas (F4, F5) quedan paradas por lo encontrado abajo, para la propietaria.

## Lo nuevo

- **062, los triaxiales con descarga de Duncan y Chang (1970), figs. 15 y 16**, contra los vértices
  de sus curvas calculadas, leídos de la figura antes de medir (recortes ampliados con los ejes
  calibrados por los lados del recuadro): `tests/test_case_062_v0095.py`. Densa (trayectoria del
  texto, pág. 1645): B′ 0.1778 (leído 0.190), C′ 0.0905 (0.100), D′ 0.5782 (0.577), E′ 0.4203
  (0.4215), F′ 0.6377 (0.630), G′ 0.5620 (0.557), H′ 0.5577 (0.551), I′ 0.4443 (0.442) %; todos
  dentro de 0.02 %. Suelta (trayectoria leída de su panel izquierdo): B′ 2.391 (2.35) y C′ 2.222
  (2.30) %, dentro de 0.15 %. La probeta de un Q8 da la curva del punto a 1e-12.
- **063 y 064** (`VER-STR-15` y `-14`), escritos antes de medir con las curvas de las figs. 19 y 18
  leídas como el centro de cada círculo del escaneo; `tests/_footings_022.py` los arma para el motor.
  Pendientes (`PENDING`).
- **El motor**: una fase cuyas leyes guardan menos estados que otras del modelo (una fase elástica
  antes de una de Duncan-Chang) se paraba con un error de forma; ahora la fase recibe los estados
  de sus leyes y el punto conserva el resto.

## Lo encontrado

- **062: los escalones**. Escrito antes de medir con 200 por tramo; la arena suelta no cumplía el
  criterio de los escalones (D se movía 1.24·10⁻⁴ % de 200 a 400): 400, que lo cumple. La tolerancia
  contra la fuente no cambia.
- **Las zapatas (063, 064) no convergen con el Newton completo**, para la propietaria (regla 6):
  - **la respuesta de la ley de la fuente es discontinua en la carga neutra**: un punto sobre su
    curva primaria (q = qmax) toma Et si el escalón sube q y Eur si lo baja, y la tensión salta entre
    las dos para incrementos casi neutros; el Newton cicla con periodo 2 (medido en las dos zapatas;
    forzando Eur en todos los puntos converge cuadrático);
  - **el salto de (1 − Rf)² Ei a E_f en S = 1** (E_f del orden de 10⁻⁴ Ei con los 10 lb/ft² de la
    fuente) es un pliegue que también hace ciclar el Newton aun reconociendo la descarga un escalón
    tarde; con la búsqueda lineal y 8 particiones se llega a 5 psi en 064;
  - **la fuente no iteraba**: cada incremento con el módulo de las tensiones medias estimadas por
    extrapolación (pág. 1646); una corrección por escalón sin iterar, en el motor, se vuelve inestable
    en 064 a 10 psi con un escalón por incremento.
- **064 frente a la fig. 18, ya en los primeros incrementos**: a 2.5 psi el asiento calculado aquí es
  0.013–0.018 in, del orden de la estimación elástica con Ei = K pa (σ3/pa)^n de la tensión de
  gravedad (≈ 0.01 in), y la curva de la fuente da 0.002 in (seis veces menos). En 063, a 0.25 t/ft²
  el asiento es el elástico de su ec. (16) a un 1 %, y a 1.5 t/ft² un 25 % mayor que el punto de la
  fuente (malla gruesa, r = 1). Las mallas de 1970 (125 y 204 cuadriláteros) son probablemente mucho
  más rígidas: ni la tolerancia de 064 ni quizá la de 063 se cumplirían, y no se aflojan.
