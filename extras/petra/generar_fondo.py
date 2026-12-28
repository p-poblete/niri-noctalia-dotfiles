#!/usr/bin/python3
"""Genera el fondo del tema Petra: anillos HUD violeta sobre azul noche.

Uso: generar_fondo.py SALIDA.png [ANCHO ALTO]
Paleta: base #0F172A (60 %), plata #CBD5E1 (30 %), violeta #8B5CF6 (10 %).
"""
import math
import random
import sys

import cairo

BASE = (0x0F, 0x17, 0x2A)
PLATA = (0xCB, 0xD5, 0xE1)
VIOLETA = (0x8B, 0x5C, 0xF6)


def rgb(c, a=1.0):
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


def arco(ctx, cx, cy, r, ini, fin, ancho, color):
    ctx.set_line_width(ancho)
    ctx.set_source_rgba(*color)
    ctx.new_sub_path()
    ctx.arc(cx, cy, r, math.radians(ini), math.radians(fin))
    ctx.stroke()


def marcas(ctx, cx, cy, r, n, largo, ancho, color, cada=0, largo_mayor=0):
    ctx.set_line_width(ancho)
    ctx.set_source_rgba(*color)
    for i in range(n):
        a = 2 * math.pi * i / n
        l = largo_mayor if cada and i % cada == 0 else largo
        ctx.move_to(cx + r * math.cos(a), cy + r * math.sin(a))
        ctx.line_to(cx + (r - l) * math.cos(a), cy + (r - l) * math.sin(a))
    ctx.stroke()


def generar(salida, w=1920, h=1080):
    random.seed(7)  # Mismo fondo en cada generación.
    s = h / 1080
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    ctx = cairo.Context(sup)

    # Base: azul noche con viñeta suave.
    ctx.set_source_rgb(*rgb(BASE)[:3])
    ctx.paint()
    cx, cy = w * 0.62, h * 0.5
    vin = cairo.RadialGradient(cx, cy, 0, cx, cy, max(w, h) * 0.75)
    vin.add_color_stop_rgba(0, 0x16 / 255, 0x20 / 255, 0x3A / 255, 1)
    vin.add_color_stop_rgba(1, 0x08 / 255, 0x0D / 255, 0x1A / 255, 1)
    ctx.set_source(vin)
    ctx.paint()

    # Retícula de puntos plateados muy tenue.
    paso = 32 * s
    ctx.set_source_rgba(*rgb(PLATA, 0.06))
    y = paso / 2
    while y < h:
        x = paso / 2
        while x < w:
            ctx.arc(x, y, 1.1 * s, 0, 2 * math.pi)
            ctx.fill()
            x += paso
        y += paso

    # Halo violeta detrás del núcleo.
    halo = cairo.RadialGradient(cx, cy, 0, cx, cy, 360 * s)
    halo.add_color_stop_rgba(0, *rgb(VIOLETA, 0.22)[:3], 0.22)
    halo.add_color_stop_rgba(0.45, *rgb(VIOLETA)[:3], 0.06)
    halo.add_color_stop_rgba(1, *rgb(VIOLETA)[:3], 0)
    ctx.set_source(halo)
    ctx.paint()

    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # Anillos exteriores plateados finos.
    for r, a in ((400, 0.10), (372, 0.16), (300, 0.12)):
        arco(ctx, cx, cy, r * s, 0, 360, 1 * s, rgb(PLATA, a))
    marcas(ctx, cx, cy, 400 * s, 120, 6 * s, 1 * s, rgb(PLATA, 0.22), cada=10, largo_mayor=14 * s)

    # Segmentos violeta (el 10 % de detalle).
    for ini, fin in ((-150, -95), (-80, -20), (20, 62), (110, 175)):
        arco(ctx, cx, cy, 372 * s, ini, fin, 3 * s, rgb(VIOLETA, 0.85))
    for ini, fin in ((200, 250), (280, 330)):
        arco(ctx, cx, cy, 336 * s, ini, fin, 10 * s, rgb(VIOLETA, 0.18))
        arco(ctx, cx, cy, 336 * s, ini, fin, 1.5 * s, rgb(VIOLETA, 0.75))

    # Anillo medio: escala con cifras y segmentos de datos.
    marcas(ctx, cx, cy, 262 * s, 72, 8 * s, 1.2 * s, rgb(PLATA, 0.35), cada=6, largo_mayor=16 * s)
    arco(ctx, cx, cy, 236 * s, -90, 160, 1.2 * s, rgb(PLATA, 0.25))
    arco(ctx, cx, cy, 236 * s, 175, 255, 4 * s, rgb(VIOLETA, 0.9))
    ctx.select_font_face('JetBrains Mono', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(11 * s)
    ctx.set_source_rgba(*rgb(PLATA, 0.45))
    for i in range(12):
        a = 2 * math.pi * i / 12 - math.pi / 2
        t = f'{i * 30:03d}'
        ext = ctx.text_extents(t)
        ctx.move_to(cx + 286 * s * math.cos(a) - ext.width / 2, cy + 286 * s * math.sin(a) + ext.height / 2)
        ctx.show_text(t)

    # Núcleo tipo reactor: anillo segmentado y círculo central.
    for i in range(10):
        ini = i * 36 + 4
        arco(ctx, cx, cy, 150 * s, ini, ini + 26, 14 * s, rgb(PLATA, 0.10))
        arco(ctx, cx, cy, 150 * s, ini, ini + 26, 1.4 * s, rgb(VIOLETA, 0.70))
    arco(ctx, cx, cy, 112 * s, 0, 360, 1 * s, rgb(PLATA, 0.30))
    marcas(ctx, cx, cy, 112 * s, 48, 5 * s, 1 * s, rgb(PLATA, 0.30))
    nucleo = cairo.RadialGradient(cx, cy, 0, cx, cy, 70 * s)
    nucleo.add_color_stop_rgba(0, 0xE9 / 255, 0xDD / 255, 0xFF / 255, 0.55)
    nucleo.add_color_stop_rgba(0.35, *rgb(VIOLETA)[:3], 0.35)
    nucleo.add_color_stop_rgba(1, *rgb(VIOLETA)[:3], 0)
    ctx.set_source(nucleo)
    ctx.arc(cx, cy, 70 * s, 0, 2 * math.pi)
    ctx.fill()
    arco(ctx, cx, cy, 46 * s, 0, 360, 2 * s, rgb(VIOLETA, 0.9))

    # Cruces de mira y líneas guía hacia la izquierda (zona de widgets).
    ctx.set_line_width(1 * s)
    ctx.set_source_rgba(*rgb(PLATA, 0.14))
    ctx.move_to(cx - 430 * s, cy)
    ctx.line_to(cx - 180 * s, cy)
    ctx.move_to(cx + 180 * s, cy)
    ctx.line_to(cx + 430 * s, cy)
    ctx.move_to(cx, cy - 430 * s)
    ctx.line_to(cx, cy - 180 * s)
    ctx.move_to(cx, cy + 180 * s)
    ctx.line_to(cx, cy + 430 * s)
    ctx.stroke()

    # Etiquetas técnicas discretas (franja derecha, libre de widgets).
    ctx.set_font_size(12 * s)
    ctx.set_source_rgba(*rgb(PLATA, 0.40))
    for texto, dx, dy in (('P.E.T.R.A.  //  SISTEMA EN LÍNEA', 440, -18),
                          ('NÚCLEO 0x8B5CF6  ·  SINCRONÍA 99.7 %', 440, 2)):
        ctx.move_to(cx + dx * s, cy + dy * s)
        ctx.show_text(texto)
    ctx.set_source_rgba(*rgb(VIOLETA, 0.85))
    ctx.rectangle(cx + 426 * s, cy - 28 * s, 3 * s, 34 * s)
    ctx.fill()

    sup.write_to_png(salida)


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    generar(args[0], *(int(v) for v in args[1:3]))
