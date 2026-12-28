#!/usr/bin/env python3
"""Vista previa acotada; nunca interpreta el contenido del archivo."""
import sys
import unicodedata
from pathlib import Path

def clean(text):
    return ''.join(c if c in '\n\t' or not unicodedata.category(c).startswith('C') else '�' for c in text)

try:
    path = Path(sys.argv[1])
    print(clean(path.name))
    print('─' * 40)
    with path.open('rb') as stream:
        data = stream.read(65536)
    if b'\0' in data:
        print('Archivo binario · sin vista previa de texto')
    else:
        for number, line in enumerate(data.decode('utf-8', errors='replace').splitlines()[:160], 1):
            print(f'{number:4}  {clean(line)[:500]}')
except (OSError, IndexError) as error:
    print(f'No se puede mostrar: {clean(str(error))}')
