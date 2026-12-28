#!/usr/bin/python3
"""Genera los trazados de la cera de la lámpara de lava del tema Y2K.

Uso: generar_lava.py            escribe plugin/lava_trazos.luau y comprueba los fotogramas
     generar_lava.py --hoja PNG compone una hoja de contactos con los dibujos que el plugin
                                ya escribió en su carpeta de datos (paleta viva, la más reciente)

Las gotas son metabolas: un campo suma el aporte de cada gota y la cera es donde supera el umbral, así que
dos gotas cercanas se funden con un cuello continuo y se separan al alejarse. El contorno se extrae con
marching squares y se guarda como trazados SVG (curvas cuadráticas) sin colores: los pone el plugin con la paleta.
El bucle es cerrado (todas las ciclos son enteros) y se comprueba que la cera nunca sale del vidrio.
"""
import math
import re
import zlib
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / 'plugin' / 'lava_trazos.luau'
DATOS = Path.home() / '.local/state/noctalia/plugins/data/scoria/y2k'

N = 48                       # fotogramas del bucle
VIDRIO = [(40, 30), (72, 30), (94, 206), (18, 206)]   # mismo trapecio que lava.luau
CAJA = (18, 30, 76, 176)     # x, y, ancho, alto del dibujo (el vidrio, sin el resto del lienzo)
ARRIBA, ABAJO = 52, 196      # recorrido del centro de las gotas
TOPE, SUELO = 36, 204.4      # la cera queda por debajo de la tapa y por encima del borde del vidrio
MARGEN = 1.6                 # separación mínima de la cera a la pared
PASO = 0.5                   # rejilla del campo

# Gotas: radio, fase (ciclos), ciclos por bucle, deriva en x, fase y ciclos de la deriva
GOTAS = [(18, 0.00, 1, 5, 0.00, 1), (12.5, 0.33, 1, -7, 0.25, 1), (15, 0.66, 1, 3, 0.60, 1),
         (9, 0.50, 1, -5, 0.45, 1)]
MAX_SALTO = 10               # px máximos que el centro de una gota se mueve entre fotogramas seguidos


def borde_x(y):
    """Mitad del vidrio a la altura y: (izquierda, derecha)."""
    k = (y - 30) / 176
    return 40 - 22 * k, 72 + 22 * k


def estado(t):
    """Elipses (cx, cy, radio, sx, sy) de las gotas y la base en el instante t (en bucles, 0 a 1)."""
    lista = []
    for r, fase, ciclos, deriva, fx, cx in GOTAS:
        f = 2 * math.pi * (ciclos * t + fase)
        sube = (1 - math.cos(f)) / 2
        y = ABAJO - (ABAJO - ARRIBA) * sube
        media = 16 + (y - 30) * 0.125 - 3
        radio = min(r * (1.15 - 0.35 * sube), media - 2)
        x = 56 + deriva * math.sin(2 * math.pi * (cx * t + fx))
        x = min(max(x, 56 - media + radio + 1), 56 + media - radio - 1)
        lista.append((x, y, radio, 1.0, 1 + 0.18 * abs(math.sin(f))))
    # Charco unido a la base: ancho, con la superficie ondulando despacio.
    lista.append((56, 207 + 3 * math.sin(2 * math.pi * t), 22, 1.5, 0.85))
    return lista


def campo(t, rejilla):
    """Valor > 0 dentro de la cera. Suma de metabolas recortada por la pared del vidrio."""
    xs, ys = rejilla
    f = np.zeros_like(xs)
    for cx, cy, r, sx, sy in estado(t):
        f += r * r / (((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2 + 1e-6)
    izq, der = borde_x(ys)
    # Repulsión suave de la pared: la cera se curva sola al acercarse al vidrio (no solo se recorta contra él).
    cerca = np.minimum((xs - izq) * 0.992, (der - xs) * 0.992)
    f -= 1.6 * np.exp(-np.maximum(cerca, 0) / 3.5) * (ys < 199)
    pared = np.minimum.reduce([(xs - izq) * 0.992, (der - xs) * 0.992, SUELO - ys, ys - TOPE]) - MARGEN
    return f, pared


def contornos(g, x0, y0):
    """Marching squares: lazos cerrados (listas de puntos) donde g cruza 0."""
    ny, nx = g.shape
    dentro = g > 0

    def cruce(a, b):
        (i1, j1), (i2, j2) = a, b
        v1, v2 = g[j1, i1], g[j2, i2]
        s = v1 / (v1 - v2)
        return (x0 + (i1 + (i2 - i1) * s) * PASO, y0 + (j1 + (j2 - j1) * s) * PASO)

    arista = {}
    pos = {}

    def clave(a, b):
        k = (min(a, b), max(a, b))
        if k not in pos:
            pos[k] = cruce(a, b)
        return k

    vecinos = {}
    mixto = dentro[:-1, :-1] != dentro[1:, :-1]
    mixto |= dentro[:-1, :-1] != dentro[:-1, 1:]
    mixto |= dentro[:-1, :-1] != dentro[1:, 1:]
    for j, i in zip(*np.nonzero(mixto)):
        i, j = int(i), int(j)
        a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
        aristas = {'ab': (a, b), 'bc': (b, c), 'dc': (d, c), 'ad': (a, d)}
        cruzan = [n for n, (p, q) in aristas.items() if dentro[p[1], p[0]] != dentro[q[1], q[0]]]
        if len(cruzan) == 2:
            pares = [tuple(cruzan)]
        else:  # silla: el centro decide qué esquinas se cortan
            centro = (g[j, i] + g[j, i + 1] + g[j + 1, i + 1] + g[j + 1, i]) / 4 > 0
            esquinas = {'ab_ad': a, 'ab_bc': b, 'bc_dc': c, 'dc_ad': d}
            pares = [tuple(n.split('_')) for n, p in esquinas.items() if dentro[p[1], p[0]] != centro]
        for n1, n2 in pares:
            k1, k2 = clave(*aristas[n1]), clave(*aristas[n2])
            vecinos.setdefault(k1, []).append(k2)
            vecinos.setdefault(k2, []).append(k1)

    lazos, vistos = [], set()
    for ini in vecinos:
        if ini in vistos:
            continue
        lazo, prev, cur = [], None, ini
        while cur not in vistos:
            vistos.add(cur)
            lazo.append(pos[cur])
            sig = [v for v in vecinos[cur] if v != prev and v not in vistos]
            if not sig:
                break
            prev, cur = cur, sig[0]
        if len(lazo) > 3:
            lazos.append(lazo)
    return lazos


def remuestrear(lazo, paso=2.8):
    """Un punto cada `paso` unidades de arco (mínimo 6)."""
    n = len(lazo)
    acum = [0.0]
    for i in range(n):
        a, b = lazo[i], lazo[(i + 1) % n]
        acum.append(acum[-1] + math.dist(a, b))
    largo = acum[-1]
    m = max(6, round(largo / paso))
    salida, k = [], 0
    for s in range(m):
        d = largo * s / m
        while acum[k + 1] < d:
            k += 1
        a, b = lazo[k], lazo[(k + 1) % n]
        u = (d - acum[k]) / max(acum[k + 1] - acum[k], 1e-9)
        salida.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return salida


def num(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s


def trazado(lazos):
    """Curvas cuadráticas por los puntos medios de cada lado, con los vértices como control."""
    partes = []
    for lazo in lazos:
        p = remuestrear(lazo)
        medio = [((p[i][0] + p[(i + 1) % len(p)][0]) / 2, (p[i][1] + p[(i + 1) % len(p)][1]) / 2) for i in range(len(p))]
        txt = f'M{num(medio[-1][0])} {num(medio[-1][1])}Q'
        txt += ' '.join(f'{num(p[i][0])} {num(p[i][1])} {num(medio[i][0])} {num(medio[i][1])}' for i in range(len(p)))
        partes.append(txt + 'Z')
    return ''.join(partes)


def fotograma(k):
    x0, y0, w, h = CAJA
    x0, y0 = x0 - 2, y0 - 2
    xs, ys = np.meshgrid(x0 + np.arange(int((w + 4) / PASO) + 1) * PASO, y0 + np.arange(int((h + 4) / PASO) + 1) * PASO)
    f, pared = campo(k / N, (xs, ys))
    cuerpo = np.minimum(f - 1, pared * 0.5)
    return (contornos(cuerpo, x0, y0), cuerpo > 0)


# --- Comprobaciones ---------------------------------------------------------------------------------

def distancia_pared(x, y):
    """Distancia del punto al borde del trapecio del vidrio (negativa si está fuera)."""
    mejor, dentro = 1e9, True
    for i in range(4):
        (ax, ay), (bx, by) = VIDRIO[i], VIDRIO[(i + 1) % 4]
        dx, dy = bx - ax, by - ay
        u = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        mejor = min(mejor, math.hypot(x - ax - u * dx, y - ay - u * dy))
        if (dx * (y - ay) - dy * (x - ax)) < 0:   # los vértices van en sentido horario en pantalla
            dentro = False
    return mejor if dentro else -mejor


def puntos(d):
    """Todos los puntos de un trazado (extremos y controles). Cada curva queda dentro de su casco convexo."""
    v = [float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', d)]
    return list(zip(v[0::2], v[1::2]))


def comprobar(cuerpos, mascaras):
    peor = 1e9
    for d in cuerpos:
        for x, y in puntos(d):
            peor = min(peor, distancia_pared(x, y))
    assert peor >= 1.0, f'la cera sale del vidrio o toca su borde: margen {peor:.2f}'
    # Bucle cerrado: el último fotograma y el primero son vecinos de la misma curva periódica.
    a, b = estado(0), estado(1)
    assert all(abs(p - q) < 1e-9 for u, v in zip(a, b) for p, q in zip(u, v)), 'el bucle no cierra'
    sube = max(math.dist(u[:2], v[:2]) for k in range(N) for u, v in zip(estado(k / N)[:-1], estado((k + 1) / N)[:-1]))
    assert sube <= MAX_SALTO, f'una gota se mueve {sube:.1f} px entre fotogramas (máximo {MAX_SALTO})'
    saltos = [int(np.logical_xor(mascaras[k], mascaras[(k + 1) % N]).sum()) for k in range(N)]
    assert saltos[-1] <= max(saltos[:-1]) * 1.05, f'salto en el empalme: {saltos[-1]} frente a {max(saltos[:-1])}'
    return peor, saltos, sube


def escribir():
    cuerpos, mascaras, piezas = [], [], []
    for k in range(N):
        c, m = fotograma(k)
        cuerpos.append(trazado(c))
        mascaras.append(m)
        piezas.append(len(c))
    peor, saltos, sube = comprobar(cuerpos, mascaras)
    cuerda = lambda lista: ',\n'.join(f'  "{d}"' for d in lista)
    # El número identifica la geometría: los dibujos que escribe el plugin cambian de nombre si ella cambia.
    ident = zlib.crc32(''.join(cuerpos).encode()) % 1000000
    SALIDA.write_text(
        '--!nonstrict\n-- Generado por extras/y2k/generar_lava.py: no editar a mano.\n'
        f'-- Contornos de la cera ({N} fotogramas en bucle) sin colores; los pone lava.luau con la paleta.\n'
        f'return {{\n  id = {ident}, n = {N}, caja = {{ {CAJA[0]}, {CAJA[1]}, {CAJA[2]}, {CAJA[3]} }},\n'
        f' cuerpo = {{\n{cuerda(cuerpos)},\n }},\n}}\n')
    print(f'{N} fotogramas, {SALIDA.stat().st_size / 1024:.1f} KB; trozos de cera por fotograma {min(piezas)}-{max(piezas)}')
    print(f'desplazamiento máximo de una gota entre fotogramas: {sube:.1f} px (tope {MAX_SALTO})')
    print(f'vidrio: margen mínimo de la cera a la pared {peor:.2f} (se exige >= 1,0); empalme: salto último->primero '
          f'{saltos[-1]} px² frente a un máximo de {max(saltos[:-1])} y media {sum(saltos[:-1]) / (N - 1):.0f}')


# --- Hoja de contactos con los dibujos reales del plugin -------------------------------------------

def hoja(destino):
    cera = sorted(DATOS.glob('lava_cera-v*-00.svg'), key=lambda p: p.stat().st_mtime)
    if not cera:
        sys.exit('El plugin aún no ha escrito dibujos de la cera')
    huella = re.match(r'lava_cera-v\w+-(.*)-00\.svg', cera[-1].name).group(1)
    faltan = [k for k in range(N) if not (DATOS / cera[-1].name.replace('-00.svg', f'-{k:02d}.svg')).exists()]
    if faltan:
        sys.exit(f'Faltan {len(faltan)} fotogramas de la paleta {huella}')
    fondo = {p.name.split('-v')[0]: p for p in DATOS.glob(f'lava_*-v*-{huella}.svg')}
    trozos = []
    for k in range(N):
        cuerpo = (DATOS / cera[-1].name.replace('-00.svg', f'-{k:02d}.svg')).read_text()
        interior = re.sub(r'^<svg[^>]*>|</svg>$', '', cuerpo)
        x, y, w, h = CAJA
        trozos.append(f'<g transform="translate({(k % 8) * 150} {(k // 8) * 280})">'
                      + re.sub(r'^<svg[^>]*>|</svg>$', '', fondo['lava_vidrio'].read_text())
                      + f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}">{interior}</svg>'
                      + re.sub(r'^<svg[^>]*>|</svg>$', '', fondo['lava_metal'].read_text()) + '</g>')
    alto = -(-N // 8) * 280
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{alto}" viewBox="0 0 1200 {alto}">'
           f'<rect width="1200" height="{alto}" fill="#808080"/>{"".join(trozos)}</svg>')
    with tempfile.NamedTemporaryFile('w', suffix='.svg', delete=False) as f:
        f.write(svg)
    subprocess.run(['inkscape', f.name, '--export-type=png', f'--export-filename={destino}', '-w', '1200'], check=True,
                   capture_output=True)
    Path(f.name).unlink()
    print(f'hoja de la paleta {huella}: {destino}')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--hoja':
        hoja(sys.argv[2])
    else:
        escribir()
