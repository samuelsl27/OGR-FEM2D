# v0.0.216 — XFEM y el agua dentro de una junta

Fecha: 2027-01-02. Spec 042, parte D (T23–T26). No cambia ningún resultado: lo nuevo se negaba antes.

## Qué se encontró

- **El agua que toma una junta que se abre sale del terreno.** El término que lleva el exceso a la junta tiene su simétrico
  en el balance del agua, y sin él la junta inventaría agua. Con dilatancia y sin tiempo, el volumen del conjunto no cambia,
  y es lo que comprueba el test.
- **Una junta elástica sigue en tensiones totales** en una fase acoplada. Llevarle el exceso es lo coherente, y es lo primero
  que se hizo, pero cambia el cierre instantáneo del caso 094, ya validado (q/kn). Se ha dejado como estaba, se dice junto al
  resultado, y queda en `spec/pendientes.md` para que lo decida la propietaria.

## Qué cambia

- **Una junta con resistencia entre elementos acoplados** se calcula, conforme o XFEM (D26, 036-08): lleva la media del
  exceso de sus dos caras y su ley actúa sobre la tensión efectiva. Desaparece la regla `joint_coupled`.
- **Juntas XFEM con elementos infinitos** (D23), si la junta no llega al contorno infinito.
- **Juntas XFEM con deformación térmica** (D24, 036-11).
- **Contornos que absorben, entradas y fuerzas dinámicas sobre el lado de un elemento cortado** (D25, 036-10). El campo
  libre sigue negado ahí: su columna es terreno sin juntas.
- Junto al resultado, qué hace una junta al lado de terreno acoplado (regla 12).

## Tests

- `test_xfem_more_v0216.py` (14), con el **caso 102**: un bloque que desliza sobre una junta con exceso de agua, a 10⁻⁶ de
  τ = c + σ′n·tan φ antes y después de drenar. Las demás son identidades: la junta sin instalar es la malla sin ella, y las
  partes de un lado suman el lado.
- `test_engine_input_v002.py`, `test_xfem_v0139.py` y `test_joint_water_v0170.py`, sin las negativas que se levantan.
