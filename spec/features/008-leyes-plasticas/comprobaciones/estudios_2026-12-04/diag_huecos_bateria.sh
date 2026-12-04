#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
# La batería del diagnóstico de los huecos frágiles (spec 008, T9 y T15), desde comprobaciones/:
#   sh estudios_2026-12-04/diag_huecos_bateria.sh > estudios_2026-12-04/diag_huecos_salida.txt 2>&1
PY=../../../../.venv/Scripts/python
D=estudios_2026-12-04
G8=1.69; G16=1.3; G32=1.140175; G64=1.067790; G128=1.033339; G256=1.016533
last() { tail -n 1; }
echo "== 1. Caso 011 con la simetria axial impuesta: la franja en axisimetria (la ley y el solver del motor)"
for s in "8 $G8" "16 $G16" "32 $G32" "64 $G64"; do $PY $D/diag_hueco_simetria.py franja $s 2>&1 | last; done
echo "== 2. La franja y los escalones (el motor: la marca se decide dentro de las iteraciones)"
for s in "32 $G32 1" "32 $G32 5" "32 $G32 80" "64 $G64 320" "128 $G128 20" "256 $G256 20" "256 $G256 80"; do $PY $D/diag_hueco_simetria.py franja $s 2>&1 | last; done
echo "== 3. La franja con las marcas congeladas dentro de las iteraciones (prototipo, marca en el punto)"
for s in "32 $G32" "64 $G64" "128 $G128" "256 $G256"; do $PY $D/diag_hueco_escalonado_puntos.py franja $s 2>&1 | last; done
echo "== 4. Caso 011, el cuarto de anillo en deformacion plana, por patron de diagonales (el motor, 20 escalones)"
for p in quiral alterno cruz; do for s in "8 4 $G8" "16 8 $G16" "32 16 $G32"; do $PY $D/diag_hueco_simetria.py anillo 011 $p $s 2>&1 | last; done; done
echo "== 5. El anillo 32 x 16 y los escalones (el motor)"
for p in quiral alterno; do for n in 1 5; do $PY $D/diag_hueco_simetria.py anillo 011 $p 32 16 $G32 $n 2>&1 | last; done; done
echo "== 6. El anillo con los puntos de r < c marcados desde el principio (el equilibrio de la solucion cerrada existe en la malla)"
for s in "011 quiral 16 8 $G16" "011 quiral 32 16 $G32" "012 quiral 32 16 $G32" "012 alterno 32 16 $G32"; do $PY $D/diag_hueco_detalle.py premarcado $s 2>&1 | last; done
echo "== 7. El anillo con las marcas congeladas (prototipo, marca en el elemento)"
for p in quiral alterno; do for s in "8 4 $G8" "16 8 $G16" "32 16 $G32"; do $PY $D/diag_hueco_escalonado.py 011 $p $s 2>&1 | last; done; done
for n in 1 80; do $PY $D/diag_hueco_escalonado.py 011 alterno 32 16 $G32 $n 2>&1 | last; done
echo "== 8. El anillo con las marcas congeladas (prototipo, marca en el punto)"
for p in quiral alterno; do for s in "16 8 $G16" "32 16 $G32"; do $PY $D/diag_hueco_escalonado_puntos.py anillo 011 $p $s 2>&1 | last; done; done
echo "== 9. Caso 012, el anillo (el motor y el prototipo de elemento)"
for p in quiral alterno; do for s in "16 8 $G16" "32 16 $G32"; do $PY $D/diag_hueco_simetria.py anillo 012 $p $s 2>&1 | last; done; done
for s in "16 8 $G16" "32 16 $G32"; do $PY $D/diag_hueco_escalonado.py 012 alterno $s 2>&1 | last; done
echo "== 10. Caso 011, u(a): la zona de arista"
$PY $D/diag011_ua_arista.py 2>&1
echo "== 11. Caso 011, las tensiones medias por corona y los puntos sin marcar (alterno 32 x 16, el motor)"
$PY $D/diag_hueco_detalle.py puntos 011 alterno 32 16 $G32 2>&1 | tail -n 32
echo "== 12. Caso 011, la franja de 32 elementos: los puntos marcados frente a la arista sigma_z = sigma_theta"
$PY $D/diag011_arista_puntos.py 2>&1 | last
echo "== 13. La franja de 512 elementos (el motor, 20 escalones)"
$PY $D/diag_hueco_simetria.py franja 512 1.008233 2>&1 | last
