# v0.0.200 — El tamaño de los programas congelados, contado una vez

Fecha: 2027-01-01.

Al leer en la CI lo que pesan los congelados desde la v0.0.197 (039-01) se encontró que el total que dice
`poc/freeze/build.py` estaba inflado en Linux y en macOS.

## Qué se encontró

- **El total seguía los enlaces simbólicos.** En Linux y en macOS, PyInstaller pone en la raíz del programa enlaces a
  las bibliotecas que están en las carpetas (`scipy.libs`, `numpy.libs`…), y el total las contaba dos veces. La lista de
  las carpetas más grandes, de la v0.0.197, no los sigue: por eso las de los casos en Linux sumaban 169 MB y el total
  decía 232. En Windows no hay enlaces y las cifras no cambian.
- **La bajada de la v0.0.197 es real**: antes y después se midió igual.

| `wheels`, MB (medidos con los enlaces) | Linux | Windows | macOS |
|---|---|---|---|
| Casos, antes (v0.0.196) | 527 | 257 | 118 |
| Casos, v0.0.199 | 232 | 125 | 85 |
| Programa, v0.0.199 (igual que antes) | 642 | 329 | 373 |

## Qué cambia

- `poc/freeze/build.py`: el total y la lista de carpetas recorren los mismos archivos, cada uno una vez (`files`,
  `total`). Solo cambia la cifra que se imprime: ni los programas congelados ni su comprobación.
- 039-01, resuelta. Qué se le quita al programa se decide en la spec 051, que ya tiene las cifras.

## Tests

- `test_freeze_v0197.py`: una biblioteca enlazada cuenta una vez, en el total y en las carpetas. Con la cuenta de antes
  falla. Donde el sistema no deja crear enlaces (Windows sin ese privilegio) hace de enlace un archivo que dice serlo.
- La suite entera, en Windows y con `--jobs 8`: **3122 de 3122**, sin fugas ni tramos muertos.
