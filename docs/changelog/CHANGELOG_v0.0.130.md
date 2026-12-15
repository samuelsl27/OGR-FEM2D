# OGR FEM2D v0.0.130

**Spec 029, parte A (T1 a T3): la conducción de calor en el motor.** Abierta por la propietaria el
2026-12-15; la spec revisada (D1–D26), el plan, las tareas y los casos 075 a 077 escritos antes de
medir, en su commit (T0, T0b). Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **El solver térmico es del motor de este programa** (D3; `engine/reference/thermal.py`), sobre sus
  elementos: T3, T6, Q4 y Q8, en deformación plana y en axisimetría. La referencia en Python, sin
  variante en Rust: el ensamblaje es vectorial y la solución, la dispersa de SciPy.
- **La conductividad** isótropa o anisótropa (k₁, k₂/k₁ y su ángulo, como el agua) y **en tabla
  k₁(T)**, leída en cada punto de integración e iterada por Picard (D10, D15).
- **La capacidad** es la masa de la 028 con ρc: consistente (por defecto) o concentrada (D11).
- **Las condiciones** (D13): temperatura, flujo que entra por un lado o por un nudo, convección (h y la
  temperatura del medio) y fuente por elemento, cada una con su función del tiempo de la 028 (D8).
- **El estacionario y el transitorio**: el método θ (θ = 1 por defecto, en [½, 1]), los pasos que
  crecen (D11), el balance de cada fase, las reacciones, la cota de la capacidad consistente avisada
  (RF-9), las historias en puntos y el gradiente y el flujo de cada elemento.
- **La documentación del motor**: `docs/motor/termico.md`.

## Lo encontrado

- **THM-01, el centro es 200 °C exactos y no 200.11**: por superposición (los cuatro problemas girados
  suman la placa uniforme) T = (T_sup + 3T_lat)/4. La serie de la ficha, sumada, da 200.000. Que la
  malla de 8 T3 dé 200 tampoco es casualidad: en triángulos rectángulos el elemento lineal es la
  estrella de cinco puntos, con cualquier diagonal (los tres sentidos, en el test).
- **La cota del paso de T12 (ec. 1.17) no es de estabilidad**: se deduce de pedir que C/Δt + θK sea una
  M-matriz con elementos lineales en una dimensión, y solo vale para la capacidad consistente (con la
  concentrada no hay cota). El test la comprueba en los dos sentidos.
- **En el cilindro hueco, el error del T6 en sus nudos baja como h² y poco más** (7.2·10⁻³, 1.6·10⁻³,
  2.7·10⁻⁴ con 4, 8 y 16 elementos): ln r no está en su espacio; el Q8 baja como h⁴ (7.9·10⁻⁴, 6.0·10⁻⁵,
  4.1·10⁻⁶). El calor que atraviesa cada anillo, a 10⁻⁶ con los dos.
- **Con k lineal en T, el elemento lineal de una dimensión es exacto en sus nudos** (la transformada de
  Kirchhoff): el Q4 de un elemento de ancho da la solución a 10⁻¹³; el T6, a 1.5·10⁻⁴.

## Comprobado

- `tests/test_thermal_v0130.py` (24): **el perfil lineal exacto** en T3, T6, Q4 y Q8 y con el tensor
  girado (10⁻¹²), con su gradiente y su flujo; la capacidad total en plano y en axisimetría; **la placa
  de 8 T3, 200 a 10⁻⁹** con las tres diagonales; la placa con fuente, exacta con T6 y Q8; el cilindro
  hueco; el flujo de un lado y de un nudo en axisimetría; la convección a través de una placa (exacta)
  y sus dos extremos; lo que se niega; **el mismo problema como agua en el solver del núcleo, a 10⁻¹¹**;
  **el semiespacio de JCZ (7.144)**, el flujo en el extremo de una barra y la superficie convectiva
  contra su forma cerrada; el transitorio largo que acaba en el estacionario; **el balance a redondeo
  con todo a la vez** (en tres esquemas); **el orden 1 de θ = 1 y 2 de θ = ½**; la cota de la capacidad
  consistente; las funciones del tiempo; los pasos que crecen; la tabla (constante, variable, que no
  converge); la regla 7 de cada opción.
- Mutaciones, 7 de 7: la de la tabla leída en la media de los nudos sobrevivió a la primera (el test de
  Kirchhoff tenía 0.02 de tolerancia) y trajo el Q4 exacto y el T6 a 5·10⁻⁴.
- Sin análisis térmico nada cambia: el módulo es nuevo y nadie lo llama todavía; la suite entera.
