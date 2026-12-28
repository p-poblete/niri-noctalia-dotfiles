#!/usr/bin/python3
"""Sonido de arranque del tema Petra (~1,3 s): barrido ascendente y acorde suave.
Uso: generar_sonido.py SALIDA.wav"""
import math
import struct
import sys
import wave

TASA = 48000


def muestra(t):
    v = 0.0
    # Barrido 220→880 Hz en 0,35 s con envolvente rápida.
    if t < 0.38:
        f0, f1, d = 220, 880, 0.35
        fase = 2 * math.pi * (f0 * t + (f1 - f0) * t * t / (2 * d)) if t < d else 2 * math.pi * (f0 * d + (f1 - f0) * d / 2 + f1 * (t - d))
        env = min(1, t / 0.02) * max(0, 1 - t / 0.38)
        v += 0.28 * env * math.sin(fase)
    # Acorde (La mayor 9) que entra a los 0,3 s y se apaga lentamente.
    if t >= 0.3:
        u = t - 0.3
        env = min(1, u / 0.04) * math.exp(-u * 2.6)
        for f, a in ((440, 0.20), (554.37, 0.14), (659.25, 0.12), (987.77, 0.07), (1318.5, 0.04)):
            v += a * env * (math.sin(2 * math.pi * f * u) + 0.25 * math.sin(2 * math.pi * f * 2.003 * u))
    # Dos «bips» de confirmación.
    for ini in (0.12, 0.2):
        if ini <= t < ini + 0.045:
            u = t - ini
            v += 0.08 * math.sin(2 * math.pi * 2093 * u) * math.sin(math.pi * u / 0.045)
    return v


def generar(salida, duracion=1.3):
    n = int(TASA * duracion)
    datos = [muestra(i / TASA) for i in range(n)]
    pico = max(abs(x) for x in datos) or 1
    with wave.open(salida, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TASA)
        w.writeframes(b''.join(struct.pack('<h', int(x / pico * 0.6 * 32767)) for x in datos))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    generar(sys.argv[1])
