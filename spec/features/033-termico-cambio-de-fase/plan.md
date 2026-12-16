# Plan — Spec 033, el cambio de fase y las leyes de propiedades térmicas

> **Escrito el 2026-12-16** con D1–D24 de `spec.md`. El qué y el porqué, en la spec; aquí, el cómo:
> las fórmulas con su fuente o su deducción, los módulos y el orden.

TGR es Tubini, Gruber y Rigon (2021); MVS, McKenzie, Voss y Siegel (2007); TM, el TM 5-852-6 (1988);
CK04, Côté y Konrad (2004); BM18, Boulanger-Martel et al. (2018); Dai, Dai et al. (2019); Z&T,
Zienkiewicz y Taylor (2000, vol. 1). Todas en `Bibliografia/13_Termico_y_cambio_de_fase/` (Z&T, en la
01), con sus páginas y erratas en el `00_LEEME.md`.

## Formulación

### El agua de un material y su fracción no helada (D6, D10)

Cada material con agua da **n** (porosidad), **θ** (contenido volumétrico de agua, agua más hielo
contados como agua, 0 ≤ θ ≤ n), **ρ_d** (densidad seca, kg/m³) y **una curva f(T)**, la fracción del agua
que no está helada (la S_w de MVS en un suelo saturado):

    lineal       f = 1 si T ≥ T_f;  r si T ≤ T_s;  r + (1 − r)(T − T_s)/(T_f − T_s) entre      (MVS 6–8)
                 f' = (1 − r)/(T_f − T_s) entre, 0 fuera
    exponencial  f = 1 si T ≥ T_f;  (1 − r) exp[−((T − T_f)/w)²] + r bajo T_f              (MVS 9)
                 f' = 2(1 − r)(T_f − T)/w² · exp[−((T − T_f)/w)²] bajo T_f                  (MVS 10)
    tabla        (Tₖ, fₖ), Tₖ creciente, fₖ en [0, 1] no decreciente; recta entre puntos y
                 constante fuera (las tablas de la 029); f' la pendiente de cada tramo

Con ella, **θ_u = θ f** (el agua no congelada) y **θ_i = θ(1 − f)** (el hielo, medido como el agua de la
que sale: la masa se conserva, el volumen del hielo no se usa; D23 deja fuera el 9 %).
**La exponencial tiene el máximo de f' en T_f − w/√2**; la lineal, una meseta; la tabla, el tramo de
mayor pendiente.

### La entalpía, la capacidad y el calor latente (D5, D7, D8)

TGR ec. (8), con T_ref = 0 °C:

    h(T) = C_T(T) (T − T_ref) + ρ_w L θ f(T)          (sin calor latente, sin el segundo término)

La **capacidad**, la constante de la 029 (C_T = ρc) o **por componentes** (TM ecs. 2-1 y 2-2 por masas;
TGR ec. 7 con la masa del hielo igual a la del agua):

    C_T(T) = ρ_d c_s + ρ_w θ [c_w f(T) + c_i (1 − f(T))]

(TM: C_u = γ_d(c + 1.0 w) y C_f = γ_d(c + 0.5 w), con w = ρ_w θ/ρ_d y c_i/c_w ≈ 0.5: la misma fórmula
con f = 1 y f = 0, y el TM no da el paso intermedio, que aquí es el de la fracción). **La capacidad
aparente**, la derivada:

    C_a(T) = C_T(T) + C_T'(T)(T − T_ref) + ρ_w L θ f'(T),    C_T' = ρ_w θ (c_w − c_i) f'

Con la constante, C_a = ρc + ρ_w L θ f' (MVS ec. 5 en un suelo saturado; TGR ec. 3). **C_a ≥ 0**
(condición C1 del NCZ) si T − T_ref > −L/(c_w − c_i) ≈ −160 °C con las constantes de D13: el motor lo
comprueba y lo dice.

### La discretización: entalpía por nudo (D3)

La forma débil de ∂h/∂t = ∇·(k∇T) + Q con la parte del almacenamiento **concentrada**: la capacidad
concentrada de la 028 (Z&T 17.20, la diagonal escalada) con densidad 1 da a cada nudo i de cada elemento
e un peso **m_ie > 0** con Σᵢ m_ie = V_e (en axisimetría, el anillo). Entonces

    Hᵢ(T) = Σ_e m_ie h_e(T)          (h_e la entalpía del material del elemento)

es **exacta para un campo uniforme**, positiva y **diagonal**: la estructura de TGR ec. (16). El paso,
Euler implícito (TGR ec. 12):

    H(Tⁿ⁺¹) − H(Tⁿ) + Δt [K(Tⁿ⁺¹) Tⁿ⁺¹ − fⁿ⁺¹] = 0

con K la conducción y la convección de la 029 y f los flujos, la convección y las fuentes en tⁿ⁺¹. Con
ρc constante y sin agua es **la 029 concentrada con θ = 1** (H − H⁰ = M_c(T − T⁰)): es la identidad
de D21. Los nudos de un elemento sin agua tienen h = ρc(T − T_ref).

### El NCZ (D4; TGR §3.2, con una errata más)

Por nudo, C_a,ᵢ = Σ_e m_ie C_a,e. **T\*ᵢ** es el máximo de C_a,ᵢ: se busca entre los **candidatos** de
las curvas de los materiales del nudo (una rejilla del intervalo de congelación, el máximo analítico de
la exponencial y el lado izquierdo de cada quiebro); un nudo sin agua tiene T* = +∞. Con él (TGR 18–19):

    pᵢ = C_a,ᵢ, qᵢ = 0                         si T ≤ T*ᵢ
    pᵢ = C_a,ᵢ(T*ᵢ), qᵢ = pᵢ − C_a,ᵢ(T)         si T > T*ᵢ
    h₁ = H (T ≤ T*);  H(T*) + C_a(T*)(T − T*) (T > T*);   h₂ = h₁ − H

Con A = ΔtK y b = H(Tⁿ) + Δt fⁿ⁺¹, el sistema es h₁(T) − h₂(T) + AT = b (TGR 20). **La iteración
exterior** linealiza h₂ en Tᵏ⁻¹ (TGR 21), que da

    h₁(Tᵏ) + (A − Qᵏ⁻¹) Tᵏ = dᵏ⁻¹,    dᵏ⁻¹ = b + h₂(Tᵏ⁻¹) − Qᵏ⁻¹Tᵏ⁻¹

**y no A + Q** como escriben TGR (22) y (24)–(26): con A + Q el punto fijo es h₁ − h₂ + AT + 2QT = b, no
la solución (hallazgo, comprobado con el prototipo: con + Q no converge a Neumann). **La interior**
linealiza h₁ por Newton (TGR 24–25): (P − Q + A) Tᵏ,ˡ = dᵏ⁻¹ − h₁(Tᵏ,ˡ⁻¹) + P Tᵏ,ˡ⁻¹, con P − Q = C_a ≥ 0.
**El arranque**, T⁰ = min(Tⁿ, T*) nudo a nudo (TGR: «T⁰ ≤ T*»). Las temperaturas impuestas, fijas.
**El criterio**: |rᵢ|/(Pᵢ − Qᵢ + Aᵢᵢ) < tolerancia (°C) en cada nudo libre, para los residuos interior
(TGR 26) y exterior (TGR 23). **Picard sobre K** alrededor (TGR ap. C): K con la temperatura de la pasada
anterior hasta que el mayor cambio sea menor que la tolerancia. Las pasadas de cada bucle, las de la 029.
Un paso que no converge para la fase y lo dice (029, D15).

### Las conductividades (D9)

Con **S_r = θ/n** (agua y hielo) y **helado ⇔ f < 1**:

    k = k_dry + K_e (k_sat − k_dry)                                   (Dai 1; CK04 2, 11)
    k_sat = k_s^(1−n) k_w^n                         sin helar          (Dai 7; CK04 4)
    k_sat = k_s^(1−n) k_i^(n−θ_u) k_w^(θ_u)         helado             (BM18 4)

**Johansen**: K_e = 0.7 log₁₀ S_r + 1 (grueso, S_r > 0.05), log₁₀ S_r + 1 (fino, S_r > 0.1), 0 por debajo
(Dai 2; la fuente no da la ley ahí: se dice); helado, K_e = S_r. k_dry = (0.135ρ_d + 64.7)/(2700 −
0.947ρ_d) (natural; Dai 4 con ρ_d en kg/m³) o 0.039 n^−2.2 (roca triturada; Dai 6).
**Côté y Konrad**: K_e = κS_r/(1 + (κ − 1)S_r) con κ_u o κ_f (Dai 13; CK04 8–9; BM18 1); k_dry =
χ·10^(−ηn) (Dai 12). k_s dada. **La conductividad es k₁**: k₂/k₁ y el ángulo, los de la 029.

En el motor la ley se evalúa **en cada punto de integración con su temperatura** (como la tabla de la
029); con temperatura uniforme no hay diferencia.

### El estacionario (D12) y los campos (D15)

El estacionario no tiene almacenamiento: K(T)T = f por Picard, con la ley en cada punto. Los campos de
cada elemento, en su centro y con la temperatura de su centro: f, θ_u, θ_i y el tensor k.

### El balance (D16)

Por paso, el residuo de cada fila, r = H(T¹) − H(T⁰) + Δt[K(T¹)T¹ − f¹]: en los nudos impuestos es el
calor que entra por ellos; en los libres, cero a la tolerancia. Sumando todas las filas (la conducción
suma cero por columnas, 029): **Σᵢ[Hᵢ(T¹) − Hᵢ(T⁰)] = Δt(entra por las temperaturas + convección +
flujos + fuentes)**, con el error de los residuos libres. **El latente**, Σᵢ Σ_e m_ie ρ_w L θ_e [f_e(T¹ᵢ)
− f_e(T⁰ᵢ)], aparte.

## Las comprobaciones (`comprobaciones/cambio_de_fase.py`, T1)

1. **Neumann**, deducida (las erratas de TGR ap. E, fuera) y comprobada con diferencias finitas:
   la ecuación del calor en cada zona a 10⁻⁶, T(X) = T_m exacta y la condición de Stefan a 10⁻⁵ (con
   diferencias de primer orden). λ de la congelación de TGR, tabla E1, con nuestras capacidades (por
   masas: ρ_w c_i, no ρ_i c_i): 0.116234; **del deshielo de 084: λ = 0.106269, X a 10, 50 y 100 días =
   0.118, 0.265 y 0.374 m** (la ficha lee 0.15, 0.30 y 0.45 en la figura) y **T a 3 m: −1.985, −1.505 y
   −1.142 °C** (la ficha, −2, −1.5 y −1.1).
2. **Lunardini**, deducida de sus condiciones (F3 lleva ψ donde va γ; el primer miembro de F8, mal
   compuesto) y escrita con erfc (la diferencia erf(5.6) − erf(5.4) se pierde en el redondeo): **ψ y γ
   iguales a los de la tabla F1 en todas sus cifras** (0.158/5.616, 0.137/2.060, 0.061/1.397).
3. **El prototipo de una dimensión** con la entalpía concentrada y el NCZ: la columna de Q4 con lados
   adiabáticos es este elemento, y su error es el del programa. Da las tolerancias de 084 y 085
   (`cambio_de_fase.txt`).

## Los módulos

- **`engine/reference/freezing.py`** (nuevo): `Curve` (lineal, exponencial, tabla: f, f', candidatos de
  T*), `Constants`, `Johansen`, `CoteKonrad`, `Water` (n, θ, ρ_d, curva, latente, c_s o None, ley) con
  `capacity(T)`, `enthalpy(T)`, `apparent(T)`, `conductivity(f)`, `fraction(T)`; funciones puras, la
  referencia de cada ley en un punto (regla 8).
- **`engine/reference/thermal.py`**: `ThermalSystem` con `waters` y `water_of` (índice por elemento,
  −1 sin agua) y `constants`; `Assembly.conduction` evalúa la ley por punto; **`transient` con agua
  pasa a `_enthalpy_transient`** (la del NCZ), sin agua no cambia nada; `steady` itera con las leyes;
  `element_fields` da k de la ley; **`water_fields`** da f, θ_u, θ_i. `docs/motor/termico.md`, la
  sección del cambio de fase.
- **`model/model.py`**: `ThermalWater` (el bloque de D10, D6, D7, D8 y D9) en
  `ThermalProperty.water`; `ThermalSettings` con las constantes (D13).
- **`model/thermal.py`**: sus reglas (D14), la traducción a `Water` y `Constants`, la negativa de θ ≠ 1
  o no concentrada con agua, y las notas (D15).
- **`model/ogr_file.py`**: la versión 31 (D17); lee la 30.
- **`results/thermal.py`**, `results/translate.py`, `results/catalog` y `report`: los campos nuevos, el
  latente del balance y lo que va con el resultado.
- **`api`**: las operaciones de la propiedad térmica y de los ajustes, con los campos nuevos (D19).
- **`gui`**: el diálogo de propiedades térmicas con «Agua y hielo», el de ajustes con las constantes, y
  las magnitudes en Interpretar (D18).

## Los casos (D20)

Sus tolerancias, de `comprobaciones/cambio_de_fase.txt` (el prototipo), con margen, **antes de medir**:

- **084 (VER-THM-05)**: la columna de 10 m de agua (n = 0.99999, θ = 0.999, ρ_d = 0), k = 1.5 W/m °C
  helada y sin helar, la capacidad por componentes, la curva lineal T_f = 0, T_s = −0.001; −2 °C al
  principio y en la base, +2 °C arriba; fases a 10, 50 y 100 días. **La malla y los pasos los fija el
  prototipo** (una fila de Q4).
- **085 (Lunardini)**: la barra de 2 m de TGR tabla F1 (ρ_d = 1680, θ = ρ_d ξ₀/ρ_w = 0.336, r =
  ξ_f/ξ₀ = 0.391, ρc = 690 030, L = 334 560, k₁ en tabla con los tres valores), las sólidus −0.1, −1 y
  −4 °C, de +4 °C con −6 °C en x = 0; 24 h.
- **086 (VER-THM-11)**: una columna de capas con la S_r de la ficha (0 a 1), a 20 °C y a −5 °C (la curva
  de la arcilla de Healy, de la tabla 11.3, como tabla), la ley de Côté y Konrad con los datos de la
  tabla 11.1; la k de cada elemento contra la forma cerrada, al redondeo.

## Orden

A (motor) → B (modelo, archivo, resultados, operaciones) → C (ventana) → D (casos, cierre), cada parte con
la suite entera en verde antes de su commit (AGENTS.md).
