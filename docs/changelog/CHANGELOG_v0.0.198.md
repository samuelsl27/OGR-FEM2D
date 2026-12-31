# v0.0.198 — El aviso de una E casi nula, y la documentación de la spec 039

Fecha: 2026-12-31. Spec 039, partes C y D. Ningún número del programa cambia.

## Qué hay

- **Un aviso que no detiene el cálculo** (RF-7). Cuando la E de un material que varía con la profundidad cambia más de
  diez veces dentro de un elemento, la malla puede no resolverla. Lo dicen `project_validate` y `analysis_run`, en una
  clave nueva, `warnings`, y la ventana del cálculo al empezar. `ready` no cambia. La regla está en un solo sitio
  (`results/calculate.py`, `start_warnings`), como los rechazos.
- **La menor E que usa el cálculo, con el resultado** (RF-6, regla 12): en «lo que decide el resultado» del informe y del
  archivo de resultados, con su punto. Con el aviso, dice también de cuánto a cuánto va E y dónde.
- **La ayuda** explica qué pasa con una E casi nula en la superficie (020-15).
- **`docs/motor/reduccion.md`, «Los estudios con guiones»**: la memoria con varios estudios a la vez, y por qué el
  conjunto de procesos necesita un archivo en Windows (020-15).
- **Los criterios de finalización de la 010, la 017, la 031 y la 032**, marcados con su evidencia.
- **Una propuesta de estado para 65 fichas** (`comprobaciones/estado_fichas.md` de la spec): 50 VALIDADO, 12 CON
  DIFERENCIAS y 3 EN CURSO, y las líneas de cierre de VER-STR-14 y -15. La propietaria la aprobó ese
  mismo día, después del commit de esta versión, y está escrita en las fichas y en su índice, fuera del repositorio.

## Qué se encontró

- **El umbral no tiene fuente publicada: se midió.** Son 171 corridas de la capa del caso 052 contra su serie, con T3, T6,
  Q4 y Q8 (`comprobaciones/umbral_e0.txt`). El cociente entre la menor y la mayor E en las esquinas de un elemento separa
  los casos: con 0.1 o más, el error añadido no pasa del 4.8 %; todos los que añaden más de un 5 % están por debajo de
  0.091. El peor añade un 25 % en el asiento, con una oscilación del 177 %.
- **Hay falsos avisos**: por debajo de 0.1, algún caso añade solo un 0.45 %. Por eso el aviso dice que la malla *puede* no
  resolverlo.
- **Los puntos de integración no sirven para medirlo**: el T3 tiene uno solo, y los del Q4 y el Q8 quedan dentro.
- **En la esquina de un escalón, la cota de la capa depende del lado.** Con la referencia en la cima de la capa, cada
  esquina se lee un poco hacia dentro de su elemento; sin eso, un banco daría un cociente falso.
- **El RF-10 de la 031** se cerró sin test propio, pero lo tiene desde la v0.0.191: su criterio se marca diciéndolo.
- **La spec contaba 62 fichas con «Resultados comparados»; son 63**: la de VER-STR-08 lo lleva en negrita.
- El perfil cuesta alrededor de un segundo con 15 000 elementos, y solo en los modelos con E variable.

## Tests

- `test_young_warning_v0198.py`, nuevo: el cociente y la menor E contra la ley escrita a mano, con los cuatro elementos,
  con corte, con tasa negativa y con un escalón; lo excavado desde el principio no cuenta; el umbral, contra las corridas
  de las que sale; la validación y el arranque dicen lo mismo y el cálculo termina; la ventana, en los dos idiomas.
- Ocho mutaciones, y las ocho hacen fallar algún test.

## Suite

La suite entera con `--jobs 8`: **3121 de 3121**, sin fugas ni tramos muertos. Es la segunda pasada seguida, tras la de la
v0.0.197 (3108 de 3108), y ningún test que compara con el reloj ha fallado en ninguna de las dos.
