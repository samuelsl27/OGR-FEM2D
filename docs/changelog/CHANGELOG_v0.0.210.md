# v0.0.210 — La consolidación: desacoplada, con exceso inicial y con su grado

Fecha: 2027-01-02. Spec 041, parte B (T7–T12). **Cambia el resultado de una consolidación con agua compresible (Kw
dado) en la que la presión de la fase cambia** (D8). Ningún caso de validación se mueve.

## Qué se encontró

- **Faltaba un término en la ecuación del exceso** (019-12): cuando la presión de la fase cambia y el agua es
  compresible, el agua que se almacena por ese cambio no se contaba. En una columna sellada la presión total no debe
  cambiar: al subir 5 kPa la de la fase, el exceso tiene que bajar 5, y bajaba 3.25. Con agua incompresible no hay
  término.
- **El exceso inicial tiene una definición limpia**: es parte del estado con que empieza la fase, como las tensiones. Da
  lo mismo que tras un instante no drenado, a 1e-13.

## Qué cambia

- **El almacenamiento del flujo transitorio puede salir de la elasticidad** (D5): mv = 1/Eoed + n/Kw, con el E y el ν
  del material. Es la consolidación desacoplada (018-04, 019-03). Se niega si el material no tiene E y ν constantes.
- **Una fase de consolidación puede empezar con un exceso uniforme** (D6, parte de 019-07), en la tabla de fases.
- **Cada consolidación da su grado U** (D7, 019-10), por disipación del exceso, en la consulta, el informe y la API. Dice
  desde qué fase se cuenta.
- **El agua que almacena el cambio de presión de la fase entra en la ecuación** (D8, 019-12).
- La cavitación y el caudal impuesto del exceso se cierran sin hacer: ningún caso los pide y no tienen fuente.

## Documentos

- `docs/motor/consolidacion.md`, `flujo.md` y `entrada.md`; `docs/resultados/formato.md` (`excess_volume`).

## Tests

- **Caso 099**, la consolidación desacoplada de una columna (CON-07) contra la serie de Terzaghi. La presión se aparta
  como mucho un 0.67 % de la carga, y U, 0.0043; las tolerancias, 1 % y 0.01, se escribieron antes de medir. Con 80
  pasos por fase en lugar de 40, el error baja a la mitad: es del paso de tiempo.
- `test_consolidation_v0210.py` (15): el caso 099, el término nuevo, el exceso inicial y U contra Terzaghi.

## Suite

Va en el mismo commit que la v0.0.212; la suite, en su changelog.
