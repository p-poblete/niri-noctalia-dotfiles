"""Gota de cristal líquido original para fastfetch (medios bloques en color real)."""
import math, sys, json
W, H = 32, 38            # píxeles; cada celda de terminal = 1 × 2 píxeles
BG = (30, 30, 32)        # fondo de la terminal (#1E1E20) para suavizar bordes
SS = 4                   # supermuestreo
CX, CY, R = 0.5, 0.64, 0.335
def half_width(y):
    if y >= CY:
        return math.sqrt(max(0.0, R * R - (y - CY) ** 2))
    t = (y - 0.03) / (CY - 0.03)
    return -1.0 if t < 0 else R * math.sin(t * math.pi / 2) ** 0.85
def inside(x, y):
    """Gota: círculo abajo y punta arriba, con flancos curvos."""
    return abs(x - CX) <= half_width(y)
def liquid(x, y):
    # Cristal: reflejo de cielo arriba, líquido de colores abajo.
    sky = max(0.0, 1 - y / 0.55)
    c = [0.05 + 0.10 * sky + 0.04 * y, 0.07 + 0.16 * sky + 0.06 * y, 0.20 + 0.30 * sky + 0.14 * y]
    for col, off, amp, w, ph in [((0.20, 0.50, 1.00), 0.54, 0.05, 0.065, 0.0),
                                 ((0.62, 0.36, 0.98), 0.66, 0.045, 0.06, 0.25),
                                 ((0.30, 0.82, 0.95), 0.78, 0.04, 0.05, 0.5),
                                 ((1.00, 0.52, 0.78), 0.89, 0.035, 0.045, 0.8)]:
        curve = off + amp * math.sin(2 * math.pi * (x * 1.3 + ph))
        k = math.exp(-((y - curve) / w) ** 2) * 0.85
        c = [a + k * b for a, b in zip(c, col)]
    # Reflejo fino que sigue el borde izquierdo y punto especular.
    hw = half_width(y)
    if hw > 0 and 0.18 < y < 0.80:
        edge = CX - hw
        streak = math.exp(-((x - edge - 0.075) / 0.022) ** 2) * math.sin(math.pi * (y - 0.18) / 0.62) ** 1.5
        c = [a + 0.75 * streak for a in c]
    spec = math.exp(-(((x - 0.40) / 0.030) ** 2 + ((y - 0.40) / 0.022) ** 2))
    c = [a + 1.1 * spec for a in c]
    return [1 - math.exp(-v * 1.5) for v in c]
def rim(x, y):
    e = 0.012
    return not all(inside(x + dx, y + dy) for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e)))
def pixel(px, py):
    acc, cover = [0.0, 0.0, 0.0], 0
    for i in range(SS):
        for j in range(SS):
            x, y = (px + (i + 0.5) / SS) / W, (py + (j + 0.5) / SS) / H
            if inside(x, y):
                c = liquid(x, y)
                if rim(x, y): c = [min(1, v + 0.35) for v in c]   # borde iluminado
                acc = [a + v for a, v in zip(acc, c)]; cover += 1
    if cover == 0: return None
    a = cover / SS ** 2
    col = [v / cover * 255 for v in acc]
    return tuple(int(round(a * v + (1 - a) * b)) for v, b in zip(col, BG))
grid = [[pixel(x, y) for x in range(W)] for y in range(H)]
lines = []
for row in range(0, H, 2):
    out = ''
    for x in range(W):
        top, bot = grid[row][x], grid[row + 1][x]
        if top and bot: out += '\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm▀\x1b[0m' % (*top, *bot)
        elif top: out += '\x1b[38;2;%d;%d;%dm▀\x1b[0m' % top
        elif bot: out += '\x1b[38;2;%d;%d;%dm▄\x1b[0m' % bot
        else: out += ' '
    lines.append(out)
if '--png' in sys.argv:
    from PIL import Image
    im = Image.new('RGB', (W, H), BG)
    for y in range(H):
        for x in range(W):
            if grid[y][x]: im.putpixel((x, y), grid[y][x])
    im.resize((W * 12, H * 12), Image.NEAREST).save(sys.argv[-1])
else:
    sys.stdout.write('\n'.join(lines) + '\n')
