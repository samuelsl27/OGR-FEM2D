# Plan — Spec 046, HS-Small, y después Hardening Soil en Rust

> **Borrador del 2026-12-17**, con las decisiones de `spec.md` aún sin el OK de la propietaria. El qué y el
> porqué, en la spec; aquí, el cómo: las fórmulas con su fuente, los módulos, el orden y los riesgos.

B07 es Benz (2007), tesis (página = PDF − 15). Convenio del motor: tracción positiva (regla 10); B07 escribe en
compresión positiva, y la traducción se hace en un único sitio, como en `hardening_soil.py`.

## Formulación

### La historia de deformaciones (B07 §6.1.1)

- Solo la parte desviadora: e = ε − (ε_v / 3) I.
- Los vectores propios S del incremento ė (6.1); la historia en esa base, H̄ = Sᵀ H S (6.3).
- Por cada dirección principal i, la vuelta: T_ii = (1 + u(λ_i H̄_ii)(√(H̄_ii + 1) − 1)) / √(H̄_ii + 1), con u
  el escalón de Heaviside (6.4)–(6.5); la historia nueva, H* = T (H̄ + I) T − I (6.6).
- La medida escalar, γ_Hist = √3 ‖ė H*‖ / ‖ė‖ (6.7), con la norma de Hilbert-Schmidt.
- **Por leer en T1**: cómo se suma después el incremento a la historia (Box 6.1 y ap. A); el texto de §6.1.1
  no lo escribe entero.

### La rigidez (B07 §6.1.2, §7.3.1)

- G_0 = G_0^ref ((σ3 + c cot φ) / (p_ref + c cot φ))^m (7.28), con G_0^ref = E_0^ref / (2 (1 + ν_ur)) (7.27).
- La tangente, G = G_0 (γ_0.7 / (γ_0.7 + a γ_Hist))² (6.9, 7.32). **En el incremento**, la integral sobre la
  curva (6.10), con a = 0.385: G_{i+1} = G_0 / (γ^{i+1} − γ^i) · (γ^{i+1} / (1 + 0.385 γ^{i+1}/γ_0.7) −
  γ^i / (1 + 0.385 γ^i/γ_0.7)), γ = γ_Hist.
- El corte: G_ur = E_ur / (2 (1 + ν_ur)) (7.29) y γ_c = (γ_0.7 / a)(√(G_0 / G_ur) − 1) (7.31); por encima de
  γ_c, G = G_ur.
- K de G con ν_ur constante (6.11); D, la isótropa de (7.32).
- En descarga y recarga, γ_0.7 doble (§6.1.3, segunda regla de Masing); la rigidez mínima G_min y el
  multiplicador G_m = G_min / G_ur (6.12)–(6.13) deciden si es carga primaria.
- **Por leer en T1**: el origen de a = 0.385 (§3.3.3) frente a la definición de γ_0.7 («el 70 %»).

### El endurecimiento (B07 7.33–7.34)

- dγ^p = dλ_s h_i h_γ y dp_p = dλ_c h_i h_pp (7.33), con h_γ y h_pp los de Hardening Soil (7.22, ya en la
  026) y h_i de (7.34), que depende de G_m y de E_ur / E_i.
- **(7.34) se lee en la página en T1** (el texto extraído del PDF está roto) antes de escribirla en el código.

### La dilatancia (B07 §7.3.2; D3)

- En la contracción, tan ψ_m = (M exp((1/15) ln(p_cs / p)) − η) / 10 (7.39), con p_cs / p de (7.40).
- En la dilatación, Rowe con corte en 0 (7.35), la de la 026.
- Pendiente de D3 y del ap. B.

### La integración

- La de la 026 sin cambios (Euler implícito en principales, conjunto activo, paso complejo), con la D elástica
  de la historia al principio del paso. La historia se actualiza con el incremento total del paso.
- **Por decidir en T1, con el ap. A**: si G se evalúa con el γ_Hist del principio del paso o se itera (B07
  §6.1.2: «integrating the stiffness modulus reduction curve over the actual shear strain increment»).

## Módulos

| Parte | Archivos |
|---|---|
| A, la ley | `engine/reference/hs_small.py` (nuevo, reusa `hardening_soil.py`), `engine/interface.py` (tipo 11, `PYTHON_ONLY`), `engine/reference/laws.py`, `engine/hardening_soil_calibration.py` |
| B, el modelo y la ventana | `model/model.py` (ley, parámetros, reglas), `model/ogr_file.py` (versión), `model/translate.py`, `gui/dialogs/materials.py`, `gui/i18n/`, `report/`, `results/quantities.py` (γ_Hist, G/G_0), `api/` |
| C, el caso | `validacion/casos/<nuevo>/`, `spec/features/046-…/comprobaciones/` |
| D, Rust | `rust/src/hardening_soil.rs`, `rust/src/hs_small.rs`, `rust/src/complex.rs` (D11), `rust/src/lib.rs`, `engine/interface.py` (`PYTHON_ONLY` vacío) |

## Estrategia de pruebas

- **En un punto** (regla 8): el corte simple de D8 (A)–(C) con la solución cerrada de (6.8)–(6.10) y (7.31);
  la historia con una vuelta y con una rotación de las direcciones principales (Fig. 6.1, sin cifras: la forma).
- **La regla 7**: E_0^ref y γ_0.7 mueven el asiento de un modelo pequeño; con γ_0.7 → ∞, la rigidez inicial es
  G_0 hasta el corte.
- **La calibración**: la ida y vuelta de D5 con los datos del ap. D.
- **Rust**: la nube de pruebas y la malla de la 045, a 1e-10.

## Riesgos

- **El ap. A y el Box 6.1 pueden cambiar la forma de sumar la historia** (arriba): por eso se leen en T1, antes
  del código.
- **(D) de D8 puede no cumplir**: las arenas ya cumplían sin HS-Small. Si HS-Small mueve también las arenas,
  la idea de la 026 (D18) de que las diferencias son de HS-Small no se sostiene; se reporta (regla 6).
- **La calibración será más lenta** con la historia en cada punto del ensayo simulado. Se mide.
- **El tipo 11 depende de la tabla de 24 columnas** (045, D2): su fila (1 + 16 + la viscosidad) no cabe en 16,
  y `interface.material_row` la rechazaría. La 046 se abre después de la 045 (el orden del plan de cierre). Si
  la 045 se retrasa, la parte A puede ir antes llevando la ley en `Geometry.laws`, como la 024, y se dice.
- **El paso complejo en Rust** (D11) puede no dar la identidad bit a bit; se acepta a 1e-10.
