# OGR FEM2D v0.0.77

**Spec 019, parte D (T11 a T14): los casos 048 a 051 y el cierre.** Pendiente de cerrar por la
propietaria (D1–D20, para su OK).

## Los casos (`tests/test_cases_048_051_v0077.py`; `comprobaciones/estudios_048_051.txt`)

| Caso | Ficha | Malla y paso | Medido | Tolerancia |
|---|---|---|---|---|
| 048 | CON-01, Terzaghi | T6 con ventanas: 0.05 m arriba, 0.2 m hasta 4 m, 0.5 m abajo; 40 pasos por fase | p a 0.34, 0.27, 0.28, 0.27 y 0.67 % de q en Tv = 1e-4 … 1; U a 0.0042 | 1 % de q; 0.01 en U |
| 049 | CON-02, Mandel | T6 de 0.05 m; 20 pasos; la placa E = 10⁸, 0.5 m, sobre una junta kn = 10⁶, ks = 0 | 0.44 % en el centro (nueve tiempos), 0.25 % en la línea media | 1 % de q |
| 050 | CON-04, cilindro grueso | T6 de 0.05 m; 10 escalones | no drenado, Hill a 4.5·10⁻⁶ y 1.19/1.21 frente a 1.2006; drenado, elástico a 2.3·10⁻⁸ y 1.01/1.04 frente a 1.0174; rampas, +0.84 % y −0.17 % como mucho | 2 %; 3 %; 1 %; 5 %; 2 % |
| 051 | CON-05, zapata no drenada | T6 con ventanas 0.1 y 0.2 m; presiones 3, 4.6, 4.75, 4.9, 5.05 | converge 4.75, falla 4.9, frente a (2 + π) c′ cos φ′ = 4.8315 | ±5 % |

Los cuatro salen de `PENDING`. Las fichas, con su «Seguimiento».

## Lo encontrado

- **La factorización de una fase acoplada se repetía** en cada iteración y en cada escalón aunque la
  matriz fuera la misma (una fase elástica con pasos iguales): ahora la última se guarda y una matriz
  igual, valor a valor, no se factoriza otra vez; y la elástica de una fase acoplada se monta con la
  tangente de la variante (no con `stiffness`, en Python) y se factoriza solo si un escalón sin tiempo
  la pide. Los mismos bits (los errores del 048 no cambian en ninguna cifra); el 048, de 97 s a 32 s.
- **Una placa demasiado rígida deja el residuo en el redondeo** (049): con E = 10¹⁰ kPa (5·10⁷ veces
  el suelo) y kn = 10⁸ el residuo relativo no baja de 4·10⁻⁷. Con 10⁸ y 10⁶ la placa sigue rígida a
  efectos de la solución (su flecha, 2.4·10⁻⁶ m frente a un asiento de 3.7·10⁻³ m).
- **La horquilla de un colapso depende también de las fases** (051): con la malla gruesa, el salto de
  3.0 a 4.6 en 10 escalones falla antes del colapso. El caso fija sus fases como su malla (regla 9).
- **Lo que entra en una fase (un relleno) llevaba el exceso de antes**: sus puntos conservaban el de
  la última vez que estuvieron activos y, sin acoplarse, ese exceso congelado cargaba el relleno. Un
  elemento que entra lo hace sin tensión (spec 012, D2) y ahora también sin exceso, y un nudo que entra,
  con exceso nulo (`test_what_enters_has_no_excess`, que falla sin la corrección).
- **de Souza Neto et al. (2008), pág. 245**: Y = σy/√3 en la ec. (7.155) de Hill, donde su ec.
  (7.159) y Lamé piden 2σy/√3 (ya en la T0b; el caso 050 cumple con Y = 2k a 4.5·10⁻⁶).

## Tests

- `tests/test_cases_048_051_v0077.py` (6): los cuatro casos y las rampas del 050 (identidades).
- `tests/test_validation_cases_v001.py`: los cuatro, fuera de `PENDING`.
- `tests/test_coupling_engine_v0074.py`: lo que entra, sin exceso.
