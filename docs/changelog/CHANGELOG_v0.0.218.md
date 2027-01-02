# v0.0.218 — La revisión de las decisiones de la spec 042

Fecha: 2027-01-02. Versión puntual sobre la spec 042, cerrada. La propietaria pidió revisar D1–D35 con la bibliografía y
con criterio geotécnico, y decidir la 042-01. Cambia el resultado de dos casos: una junta elástica entre elementos
acoplados, y Duncan-Chang con Δφ a confinamientos casi nulos.

## Qué se encontró

- **Una junta elástica tiene que llevar el exceso de agua** (042-01). Trabajaba en tensiones totales, y con la carga recién
  puesta sobre un terreno sin drenar se cerraba q/kn en el instante. En ese instante el agua toma toda la carga y el esqueleto no
  recibe nada: la junta no tiene con qué cerrarse. Además, una elástica y una Mohr-Coulomb que no llega a su
  resistencia daban cosas distintas, y son la misma junta.
- **La ecuación en que se apoyaba la 036 (de Borst 2017, ec. 70) la da la propia fuente como una anomalía**: dice que sin una
  presión dentro de la junta la tensión no cuadra a través de ella, que es la opción menos razonable, y propone la media de las dos
  caras (pág. 13). Es lo que hacen ya las juntas con resistencia (D26) y las que llevan el agua de la fase (036, D2).
- **El caso 094 se ha vuelto a deducir antes de medir**, sin tocar la malla, los pasos ni las tolerancias. La junta se cierra según
  se disipa el exceso, y el agua que pierde entra en el terreno, la mitad a cada lado. La solución, por Laplace, coincide con otra
  sin transformada (volúmenes finitos) y, con kn infinita, con las dos series de Terzaghi de antes. El motor la da a la primera: p
  a 0.19 % de q y U a 6.4·10⁻⁴, igual con la junta conforme que con la XFEM.
- **Dónde más se nota**: en el caso 049 (Mandel), cuya placa se apoya en una junta elástica. El instante se aparta 3.7·10⁻⁵ de q/2, y
  diez veces menos con kn diez veces mayor: es el agua que la junta pierde al cerrarse con la tensión efectiva q/2. El error del caso
  sigue en el 0.44 %, con tolerancia del 1 %. La presión de la junta es la media de sus caras y no una incógnita suya, y con una
  junta muy blanda y una carga instantánea eso es una aproximación.
- **φ = φ0 − Δφ log10(σ3/pa) daba más resistencia cuanto menos confinamiento** (D30). La fuente la da solo para las presiones
  ensayadas (Duncan et al. 1980, pág. 32), y el tope de 89° no bastaba. Con los datos de Oroville, la resistencia a σ3 = pa/250 era de
  62 kPa y a pa/2000, de 665: un suelo sin cohesión que se endurece al descargarlo.
- **El caso 103 no comprueba que G = g·pc** (D29). A εa = 20 % el suelo está casi en estado crítico, y con G constante también
  cumple (386.7 kPa y 5.14 %). La ficha decía lo contrario. La forma de G está bien: se ve al descargar.
- **«Más tracción de la que tiene una roca» no vale siempre** (D31). Hoek y Martin (2014, pág. 291) lo dicen de la roca intacta con mi
  bajo; por encima de 25 el criterio se queda corto.

## Qué cambia

- **Toda junta entre elementos acoplados lleva la media del exceso de sus dos caras**, elástica o con resistencia, conforme o XFEM.
  El texto junto al resultado, la ayuda y `docs/motor/` lo dicen.
- **Duncan-Chang con Δφ**: φ deja de variar donde la resistencia dejaría de crecer con σ3, es decir, donde la tangente de la
  envolvente de Mohr se pone horizontal: tan φ (1 − sen φ) = Δφ/ln 10 (`friction_range`). Por debajo, la resistencia va a cero con σ3.
  Con Oroville eso pasa a 0.4 kPa; con φ0 = 50° y Δφ = 7°, a 0.0015 kPa. Dentro de las presiones de los ensayos no cambia nada. Un
  Δφ con el que φ0 ya queda fuera se rechaza.
- El caso 094, con su solución nueva (`tests/_two_layers_094.py`), y la ficha del 103, con lo que no comprueba.

## Las decisiones, una a una

| Decisión | Veredicto | Por qué |
|---|---|---|
| D1, D7, D22, D33, D34 | se mantienen | Alcance, versiones e interfaz; sin contenido geotécnico |
| D2, laterales en x y base fija | se mantiene | Griffiths y Lane (1999, págs. 391 y 400): rodillos en los laterales y base fija. La caja con campo constante, fija entera: no tiene superficie y una cara libre la descargaría. Queda una duda con la apertura de Slip2D, la 042-06 |
| D3, el aviso de la superficie fija | se mantiene | Un terreno que no puede moverse en superficie da un factor sin sentido, pero hay modelos que lo quieren |
| D4, lo impuesto en una componente | se mantiene | Un apoyo por componente es lo físico; el texto ya lo dice |
| D5, extremos abiertos en el contorno externo | se mantiene | Una junta que aflora puede abrirse y deslizar en la boca; cerrada, une las dos caras en un nudo. Las paredes de excavación, 042-03 |
| D6 | se mantiene | Sin nada que fije x, el modelo entero se traslada |
| D8, masa sin peso | se mantiene | La inercia no depende de que el peso actúe como carga |
| D9, D10, D13 | se mantienen | Geometría y tests |
| D11, D12 | se mantienen | La progresión es exacta; el tamaño del externo no tiene fuente, y no se inventa |
| D14, muelles desde su instalación | se mantiene | Un puntal entra sin carga y toma solo lo que el terreno se mueve después; sobre el total llevaría una fuerza de antes de existir |
| D15 | se mantiene | Sin fuente para quitar una interfaz; un puntal que se retira es un muelle |
| D16, Bandis | se mantiene | Ecs. 12.18–12.20 de Jaeger, Cook y Zimmerman (2007, pág. 370), releídas: iguales. κ₀ es la rigidez con tensión baja. Es para juntas encajadas; una sin encajar es más blanda |
| D17, el anillo con agua fuera | se mantiene | Equilibrio, N = p·r |
| D18, D20, D21 | se mantienen | Identidades |
| D19, los clavos | se mantiene, como comparación | El factor baja al afinar la malla (042-02): no puede ser una validación |
| D23, D24, D25, D27 | se mantienen | Identidades; lo que se niega no tiene fuente (042-04) |
| **D26, el exceso dentro de la junta** | **corregida** | También en la elástica (042-01, arriba) |
| D28, volumen constante | se mantiene | Sin grados libres la tensión sale de la ley; es la identidad del ensayo |
| D29, G = g·pc | se mantiene; **el test, corregido** | La ley es la de la fuente; el caso no la distinguía |
| **D30, φ variable** | **corregida** | Fuera de las presiones ensayadas (arriba). Rechazarla con c > 0 es lo de la fuente |
| D31, corte de Hoek-Brown | se mantiene; **el texto, corregido** | El valor lo da quien usa el programa: la relación de la fuente es de roca intacta, y sus autores la llaman preliminar |
| D32, tabla y distancia al terreno | se mantiene | Interpolación y distancia, las del núcleo |
| D35 | se mantiene | No se toca OGR-Core, OGR-GUI, Slip2D ni `rust/` |

## Lo que queda

- **042-01, resuelta. Nueva, la 042-06**: un `.ogr` de Slip2D se abre con los laterales fijos también en y, y un modelo nuevo, solo en x.
  En el muro del caso 101 el factor es el mismo con los dos contornos.

## Tests

- `test_cases_092_094_v0172.py`: el 094 con la junta conforme y la XFEM, y su solución contra la otra y contra su límite.
- `test_xfem_more_v0216.py`: una junta elástica y una que no llega a su resistencia dan lo mismo.
- `test_cases_048_051_v0077.py`: el instante del 049 se comprobaba a 10⁻⁸; ahora, a 10⁻⁴ y que baja con 1/kn. La tolerancia del caso no cambia.
- `test_joint_water_v0170.py`: que la junta es impermeable se mide con una que apenas se cierra; la de antes era muy blanda
  (kn = 500 kPa/m).
- `test_laws_v0217.py`: la resistencia no baja al crecer σ3 en dieciséis décadas; la descarga del caso 103 da 3·G = 300·pc.

## Suite

En una copia del árbol, `ogr_core 0.2.42`, Python 3.14 en Windows, con `--jobs 6`:

- **Primera pasada: 3459 de 3461, y una fuga de estado.** Los dos fallos son los del 049 y de `test_joint_water`, explicados arriba. La
  fuga era una caché en `friction_range`; ahora es la raíz cerrada de la cúbica, sin caché.
- **Segunda pasada, con eso corregido: 3461 de 3461**, sin fugas.
