#!/usr/bin/python3
"""Genera el fondo del tema Y2K: formas de cromo y gel naranja sobre plata helada.

Uso: generar_fondo.py SALIDA.png [ANCHO ALTO [SUPERMUESTREO]]
Todo se calcula aquí (trazado de rayos con numpy): no usa imágenes ajenas.
La izquierda queda lisa para los widgets y la franja superior, clara para la barra.
"""
import sys

import numpy as np
from PIL import Image

F = np.float32
# Esferas (x, y, z, radio) que se funden entre sí. Encuadre: y en [-1, 1], x en [-1.78, 1.78].
CROMO = [(0.42, 0.10, 0.0, 0.40), (0.86, 0.40, 0.05, 0.25), (0.92, -0.22, 0.0, 0.31),
         (0.40, -0.36, 0.1, 0.22), (1.30, 0.06, -0.1, 0.17), (0.02, 0.42, 0.0, 0.11)]
GEL = [(1.28, -0.58, 0.25, 0.21), (1.50, -0.42, 0.2, 0.11), (0.10, -0.74, 0.2, 0.085), (1.42, 0.62, 0.1, 0.10)]
# Anillo alrededor del conjunto: centro, radio mayor, radio menor e inclinación.
ANILLO = ((0.72, 0.04, 0.0), 0.98, 0.026, 1.18, -0.36)


def union_suave(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def esferas(p, lista, k):
    total = None
    for x, y, z, r in lista:
        d = np.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) - r
        total = d if total is None else union_suave(total, d, k)
    return total


def anillo(p):
    (cx, cy, cz), mayor, menor, gx, gz = ANILLO
    x, y, z = p[0] - cx, p[1] - cy, p[2] - cz
    x, y = x * np.cos(gz) - y * np.sin(gz), x * np.sin(gz) + y * np.cos(gz)
    y, z = y * np.cos(gx) - z * np.sin(gx), y * np.sin(gx) + z * np.cos(gx)
    return np.sqrt((np.sqrt(x * x + y * y) - mayor) ** 2 + z * z) - menor


def cromo(p):
    return np.minimum(esferas(p, CROMO, 0.16), anillo(p))


def gel(p):
    return esferas(p, GEL, 0.09)


def trazar(sdf, x, y, pasos=90):
    """Cámara ortográfica mirando a -z. Devuelve máscara de impacto y profundidad."""
    z = np.full_like(x, 1.6)
    vivos = np.arange(x.size)
    toca = np.zeros(x.size, bool)
    for _ in range(pasos):
        d = sdf((x[vivos], y[vivos], z[vivos]))
        z[vivos] -= d * 0.92
        cerca = d < 0.0007
        toca[vivos[cerca]] = True
        vivos = vivos[~cerca & (z[vivos] > -1.6)]
        if not vivos.size:
            break
    return toca, z


def normal(sdf, p, e=0.0015):
    n = []
    for eje in range(3):
        a, b = list(p), list(p)
        a[eje] = a[eje] + F(e)
        b[eje] = b[eje] - F(e)
        n.append(sdf(a) - sdf(b))
    largo = np.sqrt(sum(c * c for c in n)) + 1e-9
    return [c / largo for c in n]


def escalon(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def estudio(r):
    """Entorno que refleja el cromo: cielo claro, horizonte oscuro en seco y suelo plateado."""
    alto = r[1] + 0.10 * np.sin(r[0] * 3.1 + 0.6)
    puntos = [-1.0, -0.55, -0.22, -0.05, 0.0, 0.05, 0.28, 0.62, 1.0]
    tonos = np.array([[.40, .48, .57], [.82, .88, .93], [.60, .68, .76], [.14, .18, .25], [.02, .03, .06],
                      [.30, .42, .55], [.66, .78, .88], [1.0, 1.0, 1.0], [.42, .54, .66]], F)
    color = np.stack([np.interp(alto, puntos, tonos[:, i]) for i in range(3)], -1)
    # Ventana de luz en seco que cruza el reflejo.
    luz = escalon(.50, .58, r[0] * .55 + r[1] * .75) * (1 - escalon(.80, .86, r[0] * .55 + r[1] * .75))
    color += luz[:, None] * .55
    return color


def fondo(x, y):
    t = np.clip((y + 1) / 2, 0, 1)[:, None]
    color = np.array([.705, .765, .815], F) * (1 - t) + np.array([.925, .948, .965], F) * t
    foco = np.exp(-(((x - .55) / 1.1) ** 2 + ((y - .05) / .8) ** 2))[:, None]
    color = color + foco * .10
    # Dibujo técnico: círculos finos, cruz de registro y trama de puntos que se apaga a la izquierda.
    d = np.sqrt((x - .72) ** 2 + (y - .04) ** 2)
    fino = np.zeros_like(x)
    for radio, peso in ((1.12, .5), (1.18, .25), (1.50, .4), (1.95, .28)):
        fino += peso * np.exp(-((d - radio) / .0016) ** 2)
    angulo = np.degrees(np.arctan2(y - .04, x - .72)) % 360
    fino += .55 * ((angulo % 5) < .28) * (np.abs(d - 1.15) < .022)
    trama = ((x * 27) % 1 - .5) ** 2 + ((y * 27) % 1 - .5) ** 2 < .010
    fino += .26 * trama * escalon(-.3, 1.5, x) * escalon(.1, -1.0, y)
    tinta = np.array([.25, .36, .46], F)
    f = np.clip(fino, 0, 1)[:, None] * .55
    return np.clip(color, 0, 1) * (1 - f) + tinta * f


def sombra(x, y, lista, dx, dy, difuso):
    s = np.zeros_like(x)
    for cx, cy, _, r in lista:
        d = np.sqrt((x - cx - dx) ** 2 + ((y - cy - dy)) ** 2)
        s = np.maximum(s, 1 - escalon(r * .55, r + difuso, d))
    return s[:, None]


def bloque(x, y):
    color = fondo(x, y)
    color *= 1 - sombra(x, y, CROMO, -.02, -.10, .30) * .20
    naranja = np.array([1.0, .56, .22], F)
    s = sombra(x, y, GEL, -.02, -.07, .13) * .50
    color = color * (1 - s) + color * naranja * s  # El gel tiñe su propia sombra.

    toca, z = trazar(cromo, x, y)
    if toca.any():
        p = [x[toca], y[toca], z[toca]]
        n = normal(cromo, p)
        r = [2 * n[2] * n[0], 2 * n[2] * n[1], 2 * n[2] * n[2] - 1]
        c = estudio(r)
        borde = (1 - np.clip(n[2], 0, 1)) ** 3
        c = c * (1 - borde[:, None] * .45) + np.array([.16, .22, .30], F) * borde[:, None] * .45
        color[toca] = c
    toca_g, zg = trazar(gel, x, y)
    toca_g &= ~toca | (zg > z)
    if toca_g.any():
        p = [x[toca_g], y[toca_g], zg[toca_g]]
        n = normal(gel, p)
        frente = np.clip(n[2], 0, 1)[:, None]
        # Plástico translúcido: oscuro arriba, encendido abajo (la luz lo atraviesa) y borde saturado.
        abajo = escalon(-.35, .95, -n[1] * .9 - n[0] * .25)[:, None]
        c = np.array([.93, .33, .04], F) * (1 - abajo) + np.array([1.0, .74, .30], F) * abajo
        c = c * (.62 + .38 * frente ** .6)
        c = c * .86 + color[toca_g] * np.array([1.0, .6, .3], F) * .14
        brillo = escalon(.80, .90, n[1] * .62 - n[0] * .34 + n[2] * .70) * escalon(-.1, .5, n[1])
        c = c + brillo[:, None] * .62
        color[toca_g] = c
    return np.clip(color, 0, 1)


def generar(salida, ancho=1920, alto=1080, muestras=2):
    w, h = ancho * muestras, alto * muestras
    ys = 1 - (np.arange(h, dtype=F) + .5) * 2 / h
    xs = ((np.arange(w, dtype=F) + .5) * 2 / w - 1) * ancho / alto
    filas = []
    for i in range(0, h, 120):
        y, x = np.meshgrid(ys[i:i + 120], xs, indexing='ij')
        c = bloque(x.ravel().astype(F), y.ravel().astype(F))
        filas.append(c.reshape(*x.shape, 3).astype(F))
    imagen = np.concatenate(filas)
    imagen = imagen.reshape(alto, muestras, ancho, muestras, 3).mean((1, 3))
    ruido = np.random.default_rng(2000).normal(0, .0035, (alto, ancho, 1))  # Evita bandas en los degradados.
    Image.fromarray((np.clip(imagen + ruido, 0, 1) * 255 + .5).astype(np.uint8)).save(salida, optimize=True)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    generar(sys.argv[1], *(int(v) for v in sys.argv[2:5]))
