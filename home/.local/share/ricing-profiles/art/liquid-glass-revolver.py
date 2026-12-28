"""Revólver original en ASCII con colores de Liquid Glass. Uso: revolver.py [--plano]"""
import math, sys
from PIL import Image, ImageDraw
W, H, K = 52, 28, 12                     # unidades de dibujo; se muestrean a COLS × ROWS
COLS, ROWS = 46, 15
RAMP = " .,:;-=+*#%@"

def p(pts): return [(x * K, y * K) for x, y in pts]
body = Image.new('L', (W * K, H * K)); part = Image.new('L', body.size)   # part: 1 metal, 2 cachas, 3 surco
d, q = ImageDraw.Draw(body), ImageDraw.Draw(part)
def shape(kind, fn, *a, **k):
    getattr(d, fn)(*a, fill=255, **k); getattr(q, fn)(*a, fill=kind, **k)

shape(4, 'rectangle', p([(2, 7), (26, 10.4)]))                       # cañón
shape(7, 'polygon', p([(2.6, 7), (3.2, 5.4), (4.8, 5.4), (5.2, 7)]))  # punto de mira
shape(5, 'rectangle', p([(9, 10.4), (25, 12.4)]))                     # varilla eyectora
shape(5, 'ellipse', p([(7.6, 10.2), (10.4, 12.6)]))
shape(1, 'rectangle', p([(24, 6), (41, 9)]))                          # puente superior
shape(1, 'polygon', p([(36, 6), (44, 6.5), (45, 12), (43, 18.5), (36, 18.5)]))   # armazón
shape(6, 'rounded_rectangle', p([(25, 8.2), (37.5, 17.6)]), radius=2.2 * K)   # tambor
shape(1, 'polygon', p([(41, 6.4), (45.2, 2.2), (47.4, 3.2), (44.6, 7.6)]))       # martillo
shape(2, 'polygon', p([(38.5, 17), (45, 15.6), (50.6, 24.6), (50, 27.2), (43, 27.6), (40.6, 24), (37.6, 19.6)]))  # empuñadura
shape(1, 'polygon', p([(37.6, 18.6), (41.6, 18.4), (40.2, 21)]))                # unión con el armazón
d.arc(p([(29, 14), (40, 25)]), 20, 200, fill=255, width=int(1.4 * K))          # guardamonte
q.arc(p([(29, 14), (40, 25)]), 20, 200, fill=1, width=int(1.4 * K))
shape(1, 'polygon', p([(34.6, 17.4), (35.8, 17.4), (34.2, 21.6), (33.4, 21.2)]))  # gatillo
for y in (10.6, 13, 15.4):                                                       # estrías del tambor
    q.line(p([(26.2, y), (36.6, y)]), fill=3, width=int(0.7 * K))
q.ellipse(p([(43.4, 20.4), (45.2, 22.2)]), fill=3)                               # tornillo de las cachas

body = body.resize((COLS, ROWS * 2), Image.Resampling.BOX)
part = part.resize((COLS, ROWS * 2), Image.Resampling.NEAREST)
CW, CH = COLS, ROWS * 2

def solid(x, y): return 0 <= x < CW and 0 <= y < CH and body.getpixel((x, y)) >= 110

def char(x, r, kind):
    top = not solid(x, r - 1) and not solid(x, r)          # arista superior en esta celda
    if kind == 4: return '_' if top else '='
    if kind == 5: return '-'
    if kind == 7: return '^'
    if kind == 6: return '#'
    if kind == 3: return ':'
    if kind == 2:
        edge = not (solid(x - 1, r + 1) and solid(x + 1, r + 1) and solid(x, r + 2) and solid(x, r - 1))
        return '%' if edge else ('x' if (x + r // 2) % 2 else '+')
    return '_' if top else '%'

def color(x, r, kind, ch):
    t = x / CW; lift = 1.0 - 0.35 * (r / CH)
    if kind == 2: c = (170 + 70 * t, 100 + 30 * t, 220 - 20 * t)        # violeta a rosa
    elif kind in (6, 3): c = (90, 200, 245)                              # tambor turquesa
    else: c = (40 + 90 * t, 140 + 60 * (1 - t), 255)                   # metal azul
    if ch in '_^': c = tuple(min(255, v + 70) for v in c)                # brillo en aristas
    return tuple(int(min(255, v * lift)) for v in c)

lines, plain = [], []
for row in range(ROWS):
    r = row * 2; out, txt = '', ''
    for x in range(CW):
        cover = (body.getpixel((x, r)) + body.getpixel((x, r + 1))) / 510
        if cover < 0.2:
            out += ' '; txt += ' '; continue
        kinds = [part.getpixel((x, r)), part.getpixel((x, r + 1))]
        if not any(kinds):
            near = [part.getpixel((nx, ny)) for nx in (x - 1, x, x + 1) for ny in (r - 1, r, r + 1, r + 2)
                    if 0 <= nx < CW and 0 <= ny < CH and part.getpixel((nx, ny))]
            kinds = [max(set(near), key=near.count)] if near else [1]
        kind = 3 if 3 in kinds else next((k for k in kinds if k), 1)
        ch = char(x, r, kind)
        out += '\x1b[38;2;%d;%d;%dm%s' % (*color(x, r, kind, ch), ch); txt += ch
    lines.append(out.rstrip() + '\x1b[0m'); plain.append(txt.rstrip())
while plain and not plain[0].strip(): plain.pop(0); lines.pop(0)
sys.stdout.write('\n'.join(plain if '--plano' in sys.argv else lines) + '\n')
