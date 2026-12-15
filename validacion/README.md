# Casos de validación

**Esto es lo más valioso del repositorio.** Un motor de cálculo no vale por sus funciones, sino por
los casos cuyo resultado correcto se conoce y reproduce.

## Estructura de un caso

```
validacion/casos/NNN-nombre-corto/
├── caso.md          ← qué es, de dónde sale el valor esperado (fuente científica), ficha de origen
├── modelo.ogrfem2d  ← el modelo, con su malla, listo para abrir (ADR-0004)
└── esperado.json    ← valores de referencia y tolerancia, legibles por el test
```

## `esperado.json`

```json
{
  "id": "001-kirsch",
  "ficha": "VER-STR-01",
  "fuente": "Kirsch (1898), en Jaeger y Cook (1976), Fundamentals of Rock Mechanics, 3.ª ed.",
  "tipo_referencia": "analitica",
  "tolerancia_relativa": 0.01,
  "comparaciones": [
    {"magnitud": "sigma_theta", "donde": {"tipo": "contorno_excavacion"}, "valor": 60.0, "unidad": "MPa"}
  ],
  "notas": "Malla y orden de elemento con los que se fija la tolerancia."
}
```

`ficha` apunta a la ficha de trabajo (fuera del repositorio) de la que sale el caso. `tipo_referencia`:
`analitica`, `publicada`, `identidad` o `comparacion` (otro programa; **una comparación no es una
validación**).

Lo que calculamos nosotros al reproducir un caso en otro programa **nunca** es un valor esperado:
sirve para entender cómo se comporta ese programa. Un valor publicado en su manual sí se puede usar,
citando la fuente; si es el resultado de ese programa, el caso es `comparacion`, y si es una solución
analítica, se cita por su fuente científica original.

## Qué va aquí y qué no

| Va aquí (se versiona) | Se queda fuera (no se versiona) |
|---|---|
| El modelo `.ogrfem2d` propio | Archivos de proyecto de programas comerciales |
| El valor esperado y **su fuente científica** | Capturas o informes de otros programas |
| El test que lo comprueba | Los PDF de manuales de terceros |

La distinción es de copyright: el `.ogrfem2d` es propio y el número esperado es un hecho citable; el
archivo nativo y el manual de otro programa son material de terceros.

## Dónde se corre cada caso: la suite y el banco

Un caso se mide **con su malla** en uno de dos sitios, y lo dice su `esperado.json`:

- **En la suite** (lo normal): un test lo corre en cada pasada, con la malla, el dominio y los ajustes
  que fijaron sus estudios.
- **En el banco**, con `"se_corre_en": "banco"` y su motivo en `"por_que_en_el_banco"`: los casos que
  con su malla tardan demasiado para la suite (minutos, hasta una hora). Los corre
  `validacion/banco.py`, que lee del caso el valor esperado, las tolerancias y las comparaciones, y
  sale con 1 si alguno no cumple:

  ```bash
  .venv/Scripts/python validacion/banco.py           # todos los del banco
  .venv/Scripts/python validacion/banco.py 009       # los que contengan eso
  .venv/Scripts/python validacion/banco.py --lista   # los nombra y no corre nada
  .venv/Scripts/python validacion/banco.py --jobs 8  # todos, ocho a la vez, cada uno en su proceso
  ```

  Con `--jobs N` cada caso corre en un proceso suyo, N a la vez: los casos son independientes y
  cada uno es el mismo cálculo que solo, así que solo cambia el reloj (2026-12-05).

Un caso con `modelo.ogrfem2d` que va al banco (las zapatas de los casos 013 a 015) se mide **por su
modelo**: el banco abre el archivo, lo traduce a la entrada del motor y lo resuelve, como haría el
programa.

El banco se corre **cada cierto tiempo, cuando el programa ha avanzado mucho**, y siempre antes de
cerrar una spec que toque las leyes o el solver; lo que imprime va al changelog de esa versión. Los
tests de la suite **no tienen que ser los casos enteros**: de un caso del banco, la suite guarda lo
barato (lo que dice su `esperado.json`, que las dos variantes del motor coinciden en una malla gruesa,
las identidades que se puedan medir en ella). Un test comprueba que los casos que dicen ir al banco son
los que el banco corre, para que ninguno salga de la suite sin que quede escrito
(`tests/test_bench_v0020.py`). Decisión de la propietaria del 2026-12-04, como el banco de
verificación de OGR Slip2D.

## Lo que mide cada versión y las páginas de los casos

Desde la v0.0.147 (spec 032, D9) **cada test que mide un caso lleva el decorador
`@registro.caso("NNN-…")`** (`validacion/registro.py`) y anota lo medido con `registro.mide(...)`; el
banco anota igual. Sin la variable `OGR_FEM2D_REGISTRO` no hace nada; con ella, cada test escribe en
esa carpeta su veredicto («cumple» o «no cumple», con el mensaje) y lo que midió, con la versión y el
commit. Un test (`tests/test_case_record_v0147.py`) exige que **cada caso tenga un test decorado, vaya
al banco o esté declarado pendiente** (un hallazgo sin malla fijada).

Las páginas se generan del registro de una corrida:

```bash
OGR_FEM2D_REGISTRO=build/registro QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --jobs 8
OGR_FEM2D_REGISTRO=build/registro .venv/Scripts/python validacion/banco.py --jobs 8   # los del banco
.venv/Scripts/python validacion/paginas.py --registro build/registro                 # en build/paginas
```

Una página por caso y un índice, en HTML sin nada de fuera: la fuente, el tipo de referencia (una
comparación se dice como tal), la malla, la tolerancia, lo esperado, la ficha y lo medido con su
veredicto. **Un caso que no cumple sale en rojo; uno sin anotación, «no medido en esta versión».** Una
página cuyo texto nombre un producto comercial no se escribe: el índice dice que está retenida y por
qué (hoy, el 037).

## Reglas

- **La tolerancia va en el caso, no en el test**, porque depende de la calidad de la fuente y de la
  malla con que se fija.
- Un test recorre todos los casos automáticamente.
- **Si un caso falla, no se toca el caso**: el fallo está en el código o en el propio valor de
  referencia, y averiguar cuál es el trabajo que hace útil la validación.
