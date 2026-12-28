#!/usr/bin/python3
"""Sonidos del tema Y2K, sintetizados con la biblioteca estándar (sin material de terceros).

Escribe en plugin/sonidos/: orbe.wav y boton.wav (clics cortos del plugin) y entrada.wav (al activar el tema).
Noctalia no regula el volumen de los sonidos de un plugin, así que lo discreto va en el propio archivo:
pico de -20 dBFS (el límite es -18) y entrada/salida suavizadas para que no haya chasquidos.
Uso: generar_sonidos.py [CARPETA]
"""
import math
import struct
import sys
import wave
from pathlib import Path

RATE = 44100
PICO = 10 ** (-20 / 20)  # -20 dBFS
LIMITE = 10 ** (-18 / 20)


def campana(notas, duracion):
    """Suma de notas (inicio s, frecuencia Hz, ganancia, caída s); cada una con un armónico de metal."""
    n = int(duracion * RATE)
    salida = [0.0] * n
    for inicio, hz, ganancia, caida in notas:
        for i in range(int(inicio * RATE), n):
            t = i / RATE - inicio
            envolvente = min(1.0, t / 0.004) * math.exp(-t / caida)
            if t > 0.01 and envolvente < 1e-4:
                break
            salida[i] += ganancia * envolvente * (math.sin(2 * math.pi * hz * t)
                                                  + 0.35 * math.sin(2 * math.pi * hz * 2.76 * t) * math.exp(-t / (caida * 0.4)))
    return salida


def normalizar(muestras):
    """Pico de -20 dBFS y 30 ms de salida suave: el último valor es 0 y no hay escalón al empezar ni al acabar."""
    pico = max(abs(m) for m in muestras)
    final = int(0.03 * RATE)
    salida = [m / pico * PICO for m in muestras]
    for k in range(final):
        salida[-1 - k] *= k / final
    salida[0] = 0.0
    return salida


SONIDOS = {
    'orbe': lambda: campana([(0, 1318.5, 1.0, 0.07), (0.045, 1760.0, 0.7, 0.09)], 0.34),
    'boton': lambda: campana([(0, 988.0, 1.0, 0.035)], 0.16),
    'entrada': lambda: campana([(0, 523.25, 0.8, 0.30), (0.16, 659.25, 0.8, 0.30), (0.32, 783.99, 0.8, 0.32),
                                (0.50, 1046.5, 1.0, 0.38)], 1.4),
}


def escribir(ruta, muestras):
    with wave.open(str(ruta), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', round(m * 32767)) for m in muestras))


def medir(ruta):
    """(duración en s, pico en dBFS, primera y última muestra) de un WAV de 16 bits."""
    with wave.open(str(ruta), 'rb') as w:
        datos = struct.unpack(f'<{w.getnframes()}h', w.readframes(w.getnframes()))
        pico = max(abs(d) for d in datos) / 32768
        return w.getnframes() / w.getframerate(), 20 * math.log10(pico), (datos[0], datos[-1])


def generar(carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, hacer in SONIDOS.items():
        escribir(carpeta / f'{nombre}.wav', normalizar(hacer()))
    return carpeta


if __name__ == '__main__':
    destino = generar(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'plugin/sonidos')
    for nombre in SONIDOS:
        dur, pico, extremos = medir(destino / f'{nombre}.wav')
        print(f'{nombre}.wav  {dur:.2f} s  pico {pico:.1f} dBFS  extremos {extremos}')
