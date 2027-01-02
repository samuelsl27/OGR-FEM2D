# v0.0.219 — Un `.ogr` de OGR Slip2D se abre con los laterales fijos solo en x

Fecha: 2027-01-02. Versión puntual sobre la 042-06, que salió de revisar D2 de la spec 042. Decisión de la propietaria.
Sustituye, para los laterales, a D16 de la spec 004.

## Qué se encontró

- **La misma geometría tenía otro contorno según de dónde viniera**: un modelo nuevo nace con los laterales fijos en x (D2), y uno
  abierto de Slip2D los tenía fijos también en y.
- **Un lateral fijo en y sujeta el terreno**: no lo deja asentar, y si la rotura llega hasta él le da una resistencia que no tiene.
  Queda del lado inseguro. Griffiths y Lane (1999, págs. 391 y 400) ponen rodillos.
- **El muro del caso 101 no cambia**: los doce factores de sus tablas, con lados de 1 a 0.35 m, con y sin clavos, sin
  placa y con otra adherencia, son los mismos. Cada uno aguanta con su valor y no con el escalón siguiente (0.0078 más).

## Qué cambia

- Un `.ogr` se abre con el contorno de un modelo nuevo (`sides_base`): los laterales fijos en x, la base en x e y, y la superficie libre.
  El informe de la conversión lo dice.
- Como en un modelo nuevo, si se le pone un campo de tensiones constante que no es nulo, los laterales y la base quedan fijos en x e y;
  la superficie sigue libre, porque lleva su propia condición.
- **Los modelos ya guardados (`.ogrfem2d`) no cambian**: llevan escrito su contorno.

## Tests

- `test_model_slip2d_v009.py`: el terreno asienta a lo largo de sus laterales con su peso.

## Suite

En una copia del árbol, `ogr_core 0.2.42`, Python 3.14 en Windows, **3462 de 3462** con `--jobs 4`. Las dos pasadas de antes, sobre el
mismo árbol y con el equipo ocupado por otras suites, dieron un fallo cada una, y ninguno se repitió:

- `test_the_summary_waits_for_the_answer`: el cálculo cancelado no llegó a pararse en sus 5 s de gracia;
- `test_the_blast_in_a_spherical_cavity`: faltó memoria para un vector de 35 MB.
