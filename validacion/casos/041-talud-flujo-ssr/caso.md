# 041 — Talud homogéneo con flujo: el SSR con las presiones del flujo

| Campo | Valor |
|---|---|
| Ficha de trabajo | `VER-SLP-36` (= `VER-SLP-110`; en `../Referencias/Ejemplos/Casos_por_problema/`) |
| Fuente científica | Duncan y Wright (2005), fig. 6.37, p. 100 (sin conseguir): FS 1.138 con las presiones de una red de flujo, publicado en el manual de la ficha; OGR Slip2D con el mismo flujo |
| Tipo de referencia | comparación |
| Tipo de análisis | deformación plana; flujo estacionario con superficie libre; Mohr-Coulomb; reducción de resistencia |

## Qué comprueba

Las presiones del flujo en el SSR (spec 017, D6, D7): el flujo se resuelve una vez, sus presiones
quedan fijas en todas las pruebas, y el factor se compara con el de equilibrio límite publicado y con
el de OGR Slip2D con el mismo flujo. **Es una comparación**: la ficha no da k, k(ψ), las condiciones
del flujo ni E y ν.

## Geometría, material, condiciones y fase

- El talud de la ficha, en ft: (0, 0), (0, 40), (120, 40), (200, 80), (440, 80), (440, 0); en SI con
  1 ft = 0.3048 m exacto.
- c = 200 psf, φ = 20°, γ = 125 pcf; ψ = φ; E y ν, los del caso 022, declarados.
- Flujo: altura total 75 ft en el contorno derecho bajo esa cota; presión nula en la llanura del pie;
  desconocida en el talud, en la coronación y en el contorno derecho sobre 75 ft; la base y el lado
  izquierdo sin condición. k = 1e-6 m/s, con la Gardner afilada del caso 040, declarada.
- γw = 62.4 pcf; el peso desde cero; la base fija y los lados en x.

## Valor esperado y de dónde sale

Sin tolerancia. Al lado: FS = 1.138 (Duncan y Wright, círculo); el SSR de la ficha, 1.12; el de OGR
Slip2D con el mismo flujo, por medir.

## Malla y resultado

Por fijar con su estudio en la T14 (regla 9).
