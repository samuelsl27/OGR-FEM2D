# OGR FEM2D v0.0.133

**Spec 029, parte D (T10 y T11): los casos 075 a 077 y el cierre.** La spec queda hecha a falta del
OK de la propietaria a D1–D26.

## Lo nuevo

- **Los casos 075 (VER-THM-01), 076 (VER-THM-03) y 077 (VER-THM-04)**, construidos por el programa
  con la malla mapeada de cada uno y guardados en su carpeta (`tests/_case_075_077.py`), medidos por
  `tests/test_cases_075_077_v0133.py` contra las tolerancias escritas antes de medir.
- «Los RF, uno a uno» en `spec.md`; el «Seguimiento» de los casos y de las fichas; el plan de
  desarrollo.

## Lo medido

| Caso | Qué | Medido | Tolerancia |
|---|---|---|---|
| 075 A | el centro con 8 T3 | 200 a 3·10⁻¹⁴ | 10⁻⁹ |
| 075 B | la serie en siete puntos, 800 T6 | 2.5·10⁻⁴ °C | 0.5 °C |
| 076 | el perfil en t = 1, 400 Q4 y 100 pasos | 0.130 % de T(0, 1) | 0.5 % |
| 077 | la superficie desde 600 s / al cabo del día | 0.061 / 0.013 °C | 0.25 / 0.05 °C |

Los números de 076 y 077 son **los del prototipo de una dimensión** que fijó las tolerancias: el Q4
de un elemento de ancho con los lados adiabáticos es el elemento lineal de una dimensión.

## Lo encontrado

- **THM-01: el centro es 200 °C exactos, no los 200.11 del manual** (por superposición); la malla de
  8 T3 los da a redondeo con cualquier diagonal (la estrella de cinco puntos).
- **THM-03: «1 W/m» es un flujo por unidad de superficie** (W/m²).
- **La cota de la capacidad consistente es conservadora en una malla graduada**: en 077 la dan los
  elementos gruesos del fondo, donde nada cambia; el aviso dice ahora qué elemento.
