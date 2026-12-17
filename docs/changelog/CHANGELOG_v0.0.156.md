# OGR FEM2D v0.0.156

**Spec 033, T0, T1 y parte A (T2 a T4): el cambio de fase agua-hielo en el motor.** Abierta por la
propietaria el 2026-12-16; la spec revisada (D1–D24), el plan, las tareas, las fuentes bajadas y las
comprobaciones, en su commit. Sin tocar `rust/` ni el núcleo.

## Lo nuevo

- **Las fuentes** (D2): siete documentos abiertos bajados el 2026-12-16 a
  `Referencias/Bibliografia/13_Termico_y_cambio_de_fase/` y anotados en su `00_LEEME.md` con lo leído,
  sus erratas y **la lista de lo que falta** (Johansen 1977 y Farouki 1981, de DTIC, en mantenimiento
  ese día; Lunardini 1980 y Kersten 1949, tras una comprobación de navegador; Côté y Konrad 2005, Lu et
  al. 2007 y Tarnawski et al. 2009, de pago). La pieza clave: **Tubini, Gruber y Rigon (2021)**, la
  forma de entalpía conservativa y el algoritmo NCZ, con las soluciones de Neumann y Lunardini.
- **`engine/reference/freezing.py`** (D5–D9): las curvas de la fracción no helada (lineal, exponencial y
  tabla; McKenzie et al. 2007), la capacidad constante o por componentes (TM 5-852-6), la entalpía
  h = C_T(T − T_ref) + ρ_w L θ f, su derivada, y las conductividades de **Johansen** y de **Côté y
  Konrad**, con las constantes del agua y del hielo y su fuente.
- **El transitorio con agua, en entalpía** (D3, D4; `thermal.py`): la entalpía por nudo con la
  capacidad concentrada de la 028 (densidad 1), el paso de Euler implícito H(T¹) − H(T⁰) + Δt[KT¹ − f¹]
  = 0, **el NCZ** y Picard sobre k alrededor; el balance con su parte latente (D16); el estacionario con
  las leyes (D12); `water_fields` (f, θ_u, θ_i por elemento). Sin agua, el código de la 029 sin cambios.
  Un transitorio con agua pide θ = 1 y la capacidad concentrada (D14).
- `docs/motor/termico.md`, la sección del cambio de fase.

## Lo encontrado

- **La «compensación de entalpía» de la referencia** (T12 §1.4, «no documentada») tiene formulación
  publicada: la forma de entalpía con la condición de Roe (Tubini et al. 2021, ecs. 9–12). Lo que la
  referencia dice de ella (el frente no depende del paso; THM-05 con unos tres pasos por etapa) es lo que
  esa forma garantiza, y se ve aquí: el deshielo de 084 da el mismo error con 10 y con 40 pasos por fase.
- **Tubini et al. (2021) tienen el signo de Q cambiado** en sus ecs. (22) y (24)–(26): de su ec. (21)
  sale h₁(T) + (A − Q)T = d, no A + Q. **Con A + Q el NCZ no converge a Neumann**: el prototipo lo
  programó primero así y dio errores de 1.7 °C y 300 mm en el frente; con A − Q, 0.07 °C y 10 mm. Es la
  primera mutación de los tests.
- **Más erratas de la misma fuente**: (E5) con erf en B y (E8) con erfc; (E7) con α_w donde va λ_w; (F3)
  con ψ donde va γ; el primer miembro de (F8), mal compuesto; c_w y c_i en J m⁻³ °C⁻¹ (son J kg⁻¹ °C⁻¹).
  Las soluciones se dedujeron de nuevo de sus condiciones: **los ψ y γ de Lunardini salen iguales a los
  de su tabla F1 en todas sus cifras** (0.158/5.616, 0.137/2.060, 0.061/1.397).
- **Lunardini con erf pierde la solución en el redondeo**: con la sólidus de −0.1 °C, ψ√(α₁/α₄) ≈ 5.4 y
  γ ≈ 5.6, y erf(5.6) − erf(5.4) no tiene cifras; escrita con erfc y su forma escalada, sí.
- **«Jame-Newman» es la capacidad por componentes del TM 5-852-6**, con densidades de masa donde la
  referencia escribe pesos unitarios (T12, ec. 3.23): la duda 3 se resuelve sin la tesis de Jame.
- **Las fuentes de las conductividades no concuerdan en tres cosas** (D23): la conductividad del cuarzo
  (8.8 W/m K en Dai et al. 2019; 7.7 en la referencia), el signo del k_dry de Lu (+0.56n en Dai; −0.56n
  en la referencia) y los factores de forma de de Vries (dos manuales comerciales distintos). Sin los
  originales, ninguna de las tres se programa.
- **Picard sobre k puede ciclar** con Johansen en un suelo no saturado (S_r = 0.67): K_e salta de 0.88 a
  0.67 al helarse y la iteración oscila entre dos estados con un cambio fijo de 0.0022 °C. Tubini (ap. C)
  dice que esa convergencia no hace falta para un paso conservativo: el paso se queda con la k de su
  última pasada y se dice (D4, ampliada con esto).
- **La capacidad aparente por componentes deja de ser positiva bajo −160 °C** (T − T_ref <
  −L/(c_w − c_i)): el motor lo dice si la temperatura baja de ahí.

## Comprobado

- `spec/completed/033-termico-cambio-de-fase/comprobaciones/cambio_de_fase.py`: Neumann (congelación de
  Tubini y deshielo de 084) y Lunardini, con diferencias finitas sobre la ecuación del calor y las
  condiciones de los frentes; el prototipo de una dimensión, con las tolerancias de 084 y 085.
- `tests/test_freezing_v0156.py` (23): las curvas y sus derivadas; dh/dT = C_a; la capacidad del TM; el
  latente ρ_w L θ; Johansen y Côté y Konrad frente a sus formas (`tests/_freezing_033.py`) y sus
  límites; **sin agua, los mismos bits**; **con ρc constante y sin latente, la 029 concentrada con
  θ = 1** en T3, T6, Q4 y Q8 a 10⁻⁸; el balance con latente a 10⁻⁶; el estacionario igual con y sin
  latente; **la columna de 084 igual al prototipo** (0.0699 °C los dos); **la congelación del agua pura
  de Tubini con pasos de una hora y de un día**, el frente dentro de un elemento; la k que salta; la regla
  7 en 16 opciones y en las 6 constantes. Ocho mutaciones a mano, cada una con algún test en rojo.
