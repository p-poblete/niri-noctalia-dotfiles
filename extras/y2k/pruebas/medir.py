"""Mide una zona de una captura, en píxeles reales.

medir.py contraste IMAGEN X Y ANCHO ALTO   fondo = color más repetido; texto = percentil 98 de los más alejados
medir.py relieve   IMAGEN X Y ANCHO ALTO   luminancia media del primer y del último 10 % de altura, y su diferencia
"""
import sys
from collections import Counter

from PIL import Image


def luz(c):
    v = [x / 255 / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


modo, ruta, x, y, an, al = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
zona = Image.open(ruta).convert('RGB').crop((x, y, x + an, y + al))
pixeles = [zona.getpixel((i, j)) for j in range(al) for i in range(an)]
if modo == 'contraste':
    # Agrupa los tonos casi iguales de un degradado para hallar el fondo.
    fondo = luz(tuple(v * 8 + 4 for v in Counter(tuple(v // 8 for v in p) for p in pixeles).most_common(1)[0][0]))
    valores = sorted(contraste(luz(p), fondo) for p in pixeles)
    print(f'contraste {valores[int(len(valores) * 0.98)]:.1f}')
else:
    luces, tira = [luz(p) for p in pixeles], max(1, al // 10) * an
    arriba, abajo = sum(luces[:tira]) / tira, sum(luces[-tira:]) / tira
    print(f'arriba {arriba:.3f} abajo {abajo:.3f} diferencia {arriba - abajo:.3f}')
