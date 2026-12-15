# OGR FEM2D v0.0.124

**Spec 028, parte A (T1 a T5): las fases dinámicas en el motor.** Abierta por la propietaria el
2026-12-15; la spec revisada (D1–D28), el plan, las tareas y los casos 070 a 074 escritos antes de medir,
en su commit (T0, T0b). Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **La inercia es un grupo más de `solve_stage`** (D4; `engine/reference/dynamics.py`), como el
  acoplamiento de la 019: recibe su paso de tiempo antes de cada incremento, suma M ü + C u̇ a las
  fuerzas internas y M/(βΔt²) + γC/(βΔt) a la tangente. El Newton, los cortes, la búsqueda lineal, la
  caída frágil, las vigas, los bulones y las juntas sirven como están.
- **Newmark** (D3): γ = ½ y β = ¼ por defecto, editables; lo que no es incondicionalmente estable se
  niega (2β ≥ γ ≥ ½; Zienkiewicz y Taylor 2000, ec. 18.52).
- **La masa** (D6): consistente, integrada exacta, o concentrada por escalado de la diagonal; del peso
  de la fase o de `Material.inertia` cuando el peso no actúa. La de los revestimientos, con la de su
  giro, en sus nudos.
- **Rayleigh** (D8) con la rigidez elástica del principio de la fase, del terreno y los revestimientos.
- **Las funciones del tiempo** (D9): tabla y armónica con su retraso y sus ciclos. **El movimiento
  impuesto** (D10): desplazamiento, velocidad o aceleración.
- **La fase** (D11, D18): `Stage.dynamic` (`engine/dynamic.py`). Lo que cambia actúa de golpe; un
  apoyo que se suelta deja su reacción; varias fases dinámicas seguidas llevan la velocidad y la
  aceleración de una a otra. `StageOutcome.dynamic`: velocidades, aceleraciones, máximos, historias y
  el error local del paso (D7).
- **Las frecuencias naturales** (D21): `analysis.natural_frequencies`, con la forma y la masa
  participante de cada una.
- **La documentación del motor**: `docs/motor/dinamico.md`; `entrada.md`, al día.

## Lo encontrado

- **Las erratas de T10, resueltas con la fuente**: en su ec. 1.4 el término de la masa lleva signo más
  y no lleva el Δt delante de la aceleración (Z&T ec. 18.68); el β₂ sin definir de su estimador es el
  de GN22, 2β.
- **La Fig. 17.1 de Zienkiewicz y Taylor da 1/36 y 8/36 para el Q8 concentrado**: es la diagonal con
  2 × 2 puntos. Con la masa exacta son 3/76 y 16/76; es la que se usa.
- **Un desplazamiento impuesto que salta no se puede derivar con Newmark**: con γ = ½ la velocidad del
  apoyo queda en ±2U/Δt para siempre, y con masa consistente llega a los nudos de al lado. Se deriva
  por diferencias.
- **La aceleración de lo que se mueve tiene que pasar de una fase a la siguiente**: sin ella, partir una
  fase en dos movía la aceleración un 0.15 %; con ella, 10⁻¹³.
- **La escala del residuo**: en el primer paso con movimiento de un modelo en reposo no hay ninguna
  fuerza con la que compararlo; se usa el propio desequilibrio de la predicción. Con la carga de la
  fase, un paso así no convergía nunca.
- **VER-DYN-09**: con el E = 1 kPa del elemento blando del manual, ese elemento (apoyado en un suelo
  que no se mueve) tira de la masa un 1 % de la fuerza. El test lo baja para que la identidad lo sea.
- **La tercera frecuencia de la viga de DYN-03 es la de la barra** (axial), no la de flexión.

## Comprobado

- `tests/test_dynamics_v0124.py` (31): las funciones y su integral; la masa total en los cuatro
  elementos, en plano y en axisimetría; las matrices de la fuente; **el oscilador, con orden 2**; **la
  energía de la vibración libre, constante a 10⁻⁹** con β = ¼ y decreciente con γ = 0.6; los tres
  movimientos de un apoyo (DYN-09); el paso que se parte; **la carga lenta, la estática**, con la misma
  zona plástica en Mohr-Coulomb; el apoyo soltado; dos fases que son una; la excavación súbita; la razón
  de Rayleigh medida en el decremento; las frecuencias de la columna (10⁻⁴) y de la viga; **la viga con
  la carga súbita (DYN-03) al 1 %** de la suma de sus modos; cada regla; la regla 7.
- Mutaciones, 8 de 8: la de β sin los revestimientos sobrevivió a la primera pasada y trajo su test.
- Sin fase dinámica, los mismos bits: la suite de antes, sin cambios.
