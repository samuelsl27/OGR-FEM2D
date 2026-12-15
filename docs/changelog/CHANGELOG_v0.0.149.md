# OGR FEM2D v0.0.149

**Spec 032, parte F (T22 y T23): el cierre.** Sin cambios en el cálculo.

## La suite entera con el registro (T22)

`OGR_FEM2D_REGISTRO=… tests/_runner.py --jobs 8`: **2731 tests, 0 fallos**, sin fugas ni tramos muertos; 75 anotaciones, todas «cumple», de 62 casos (45 de ellas con lo medido además del veredicto; las demás, de tests que comparan dentro de funciones sin un valor nombrado). Las páginas de los casos,
generadas de ese registro (`validacion/paginas.py`): **61 cumplen, 19 no medidos en esta versión (los del banco), 2 pendientes (063 y 064) y 1 retenida (037)**, en `build/paginas/` (no versionado).

- **Los 19 casos del banco salen «no medidos en esta versión»**: el banco (horas, con sus mallas) no se
  corrió en esta versión, que no toca las leyes ni el solver. Sus páginas lo dicen, como pide el RF-12;
  se medirán con `validacion/banco.py --jobs 8` y el mismo registro antes de una versión publicada.
- **037, 063 y 064, pendientes** (la suite los declara así: hallazgos sin malla fijada); **la página
  del 037, retenida** (nombra un producto).

## Lo encontrado

- **El primer registro de la suite dio 19 «no cumple» con la suite en verde**: los tests del banco
  (`test_bench_v0020`) llaman a `banco.main()` con corredores falsos para probar cómo decide, y con el
  registro encendido el banco anotó esos veredictos falsos como si fueran los de los casos 009, 010,
  013 a 023, 053 a 056, 059 y 060. Se vio al mirar de qué test salía cada «no cumple» antes de dar las
  páginas por buenas. **Ahora el banco anota solo cuando corre como programa** (`main(record=True)`
  desde `__main__`; sus procesos de `--jobs` también lo son), nunca cuando un test llama a `main()`, y
  un test lo vigila. La suite se volvió a correr entera con un registro limpio.
- Del resto de la spec, lo encontrado está en los changelogs de sus partes (v0.0.144 a v0.0.148).

## El cierre (T23)

- `spec.md`: los RF uno a uno, el estado y los criterios; `tasks.md`; la fila de la 032 en
  `plan_de_desarrollo.md`.
- **Para la propietaria**: su OK a D1–D22, a Inno Setup 6 y WiX 7.0.1 aquí (D2) y a
  `.claude/commands/release.md` (D13); el caso 037 (cambiar el nombre del programa comercial en su
  ficha, si quiere su página); el idioma del `.msi` (la interfaz en español y el formato en inglés: ¿cuál
  debe mandar?) y su comprobación en un terminal normal o en la CI; correr `release.yml` a mano para
  ver macOS y Linux; los dos modelos de ayuda de la suite (D7).
