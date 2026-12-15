# OGR FEM2D v0.0.147

**Spec 032, parte D (T13 a T16): lo que mide cada caso en una versión, y sus páginas.** Sin cambios
en el cálculo ni en ningún caso.

## Lo hecho

- **`validacion/registro.py`**: el decorador `@registro.caso("NNN-…")` y `registro.mide(...)`. **Sin
  `OGR_FEM2D_REGISTRO` no hace nada** (el decorador devuelve la función tal cual); con ella, cada test
  escribe su veredicto y lo medido, con la versión y el commit, en un archivo propio (dos tramos del
  runner no chocan). Lo medido dentro de un bucle se acota a las 40 primeras medidas.
- **La adopción** (con un script, revisada a mano): **75 tests decorados en 29 archivos**, uno o más
  por caso, y `registro.mide` en las 53 asignaciones de lo medido (`got`, `worst`, `errors`, `out`…)
  dentro de ellos y de las funciones de los casos 001, 002 y 005. Los tests no cambian en nada más. El
  **banco** anota cada caso con sus comprobaciones.
- **`validacion/paginas.py`**: una página por caso y un índice, HTML sin nada de fuera, en español: la
  fuente, el tipo de referencia (una comparación se dice como tal), la tolerancia, la malla, lo
  esperado, la ficha y lo medido con su veredicto. Un caso que no cumple, en rojo; sin anotación, «no
  medido en esta versión»; uno declarado pendiente por la suite, «pendiente».
- `validacion/README.md`: el registro y las páginas.

## Lo encontrado

- **Los tests de los casos no tenían forma común**: 35 archivos, `esperado.json` con una tolerancia,
  varias o por variante, y la comparación dentro de bucles y de funciones auxiliares. Por eso el
  registro anota el **veredicto del test** (lo que ya decide si el caso cumple) y lo medido tal cual,
  en vez de rehacer las comparaciones.
- **Tres casos no los mide ningún test**: 037 (su SSR es un hallazgo; se comparan los círculos A y
  B), 063 y 064 (hallazgos aceptados de la 022: ninguna malla de su familia cumple su criterio). La
  suite los declara pendientes (`PENDING` de `test_validation_cases_v001.py`) y sus páginas lo dicen;
  el censo los acepta por esa lista, no por otra.
- **El 037 nombra el programa comercial** (hallazgo de la v0.0.144): su página no se escribe y el
  índice dice que está retenida y por qué; ni su fuente sale en el índice.

## Los tests

`tests/test_case_record_v0147.py` (10): el censo (cada caso decorado, en el banco o pendiente) y sus
dientes (un decorador quitado lo rompe); un nombre que no es de un caso, rechazado; sin la variable no
envuelve; con ella, un test que pasa y uno que falla (que sigue fallando); el bucle acotado; **los
mismos bits con y sin registro** (D22); las páginas (veredictos, rojo, no medido, pendiente, la
comparación dicha); ninguna página con una marca ni con recursos de fuera; el conversor de Markdown.
