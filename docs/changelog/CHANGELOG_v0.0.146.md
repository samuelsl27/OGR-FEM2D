# OGR FEM2D v0.0.146

**Spec 032, parte C (T9 a T12): tres tutoriales vivos.** Sin cambios en el cálculo.

## Lo hecho

- **`ogr_fem2d/tutorials.py`**: cada tutorial es una lista de pasos, cada paso **el menú y la entrada
  que usa una persona** y **las operaciones que esa entrada llama**, con sus argumentos. Los mismos
  datos construyen el modelo (`build`), lo calculan y lo comparan (`measure`) y escriben su página en
  la ayuda: la página y el modelo no se pueden separar.
- **Los tres**, con su `tutorial.json` (la solución cerrada y la tolerancia, escritas en el plan de la
  spec antes de medir) y su `modelo.ogrfem2d` en `tutoriales/`, escritos por
  `tutoriales/construir.py`:

  | Tutorial | Referencia | Tolerancia | Lo que da |
  |---|---|---|---|
  | 01, un túnel circular en roca elástica | Kirsch (1898): σθ = 25 MPa en los hastiales y 5 MPa en la clave | 5 % de 25 MPa | −1.36 % y +0.58 % (3 s) |
  | 02, el factor de seguridad de un talud | Bishop y Morgenstern (1960) en Griffiths y Lane (1999), ej. 1: 1.380 | 8 % | 1.406, +1.90 % (13 s); el estudio del caso 019 daba +1.9 % con la misma malla |
  | 03, la filtración hacia un pozo | Thiem (1906): 4.887, 8.661 y 13.242 m | 2 % | +0.17, +0.04 y −0.002 % (21 s) |

- **La ayuda**: un grupo *Tutoriales* con su índice y una página por tutorial (qué es, los pasos con
  su menú, lo que debe dar y por qué no es exacto), en español y en inglés, y un enlace que abre una
  copia del modelo, como los casos. **Ayuda > Tutoriales** en el menú.

## Lo encontrado

- **Construir dos veces da el mismo archivo, byte a byte**: el `.ogrfem2d` no lleva marcas de tiempo
  ni rutas. El test lo exige: un cambio del programa que cambie lo que hace un paso se ve aquí.
- **Una región necesita su material antes de excavarse**: el primer intento de excavar el túnel sin
  asignar la región interior lo rechazó el modelo («lies in no region with an assignment»). El paso
  lo dice.
- **Una malla uniforme pide `size`, no `max_size`**, y **el flujo pide la permeabilidad antes que el
  método `fem`** (el modelo rechaza un material que toma su presión del flujo sin propiedad
  hidráulica): los pasos van en ese orden.

## Los tests

`tests/test_tutorials_v0146.py` (9): cada modelo es el de sus pasos; los tres dentro de su tolerancia;
un valor cerrado equivocado (3σv, olvidando σh) falla; cada paso nombra un menú, una entrada y
operaciones que existen; cada texto con su español; las páginas en el árbol y en español; la copia se
abre y el archivo del tutorial no cambia.
