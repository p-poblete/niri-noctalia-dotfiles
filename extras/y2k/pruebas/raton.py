"""Puntero absoluto por uinput. Uso: raton.py mover X Y | clic X Y | derecho X Y | posar X Y SEGUNDOS  (coordenadas lógicas 1536x864)"""
import fcntl, os, struct, sys, time
UI = ord('U') << 8
def io(n): return UI | n
def iow(n): return (1 << 30) | (4 << 16) | UI | n
fd = os.open('/dev/uinput', os.O_WRONLY | os.O_NONBLOCK)
for ev in (1, 3): fcntl.ioctl(fd, iow(100), ev)
for b in (0x110, 0x111): fcntl.ioctl(fd, iow(101), b)
for a in (0, 1): fcntl.ioctl(fd, iow(103), a)
mx = [0] * 64; mx[0], mx[1] = 15360, 8640
os.write(fd, struct.pack('80s4HI', b'raton-prueba', 3, 1, 1, 1, 0) + struct.pack('64i', *mx) + struct.pack('192i', *[0] * 192))
fcntl.ioctl(fd, io(1)); time.sleep(1.0)
def e(t, c, v): os.write(fd, struct.pack('llHHi', 0, 0, t, c, v))
def ir(x, y): e(3, 0, int(x * 10)); e(3, 1, int(y * 10)); e(0, 0, 0)
modo, x, y = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
ir(x - 6, y - 3); time.sleep(.15); ir(x, y); time.sleep(.4)
if modo in ('clic', 'derecho'):
    b = 0x110 if modo == 'clic' else 0x111
    e(1, b, 1); e(0, 0, 0); time.sleep(.08); e(1, b, 0); e(0, 0, 0); time.sleep(.5)
if modo == 'posar': time.sleep(float(sys.argv[4]))
fcntl.ioctl(fd, io(2)); os.close(fd)
