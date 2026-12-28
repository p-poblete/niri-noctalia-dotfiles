"""Tiñe las carpetas en un home temporal, sin tocar el escritorio."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

RUTA = Path(__file__).resolve().parents[1] / 'home/.local/bin/ricing-carpetas'
CARGADOR = SourceFileLoader('ricing_carpetas', str(RUTA))
CARPETAS = module_from_spec(spec_from_loader('ricing_carpetas', CARGADOR))
CARGADOR.exec_module(CARPETAS)


class CarpetasTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name)
        self.iconos, self.sesion = raiz / 'icons', raiz / 'sesion'
        lugares = self.iconos / 'WhiteSur-dark/places/scalable'
        lugares.mkdir(parents=True)
        (lugares / 'folder.svg').write_text('<svg fill="#46a2d7" stroke="#ffffff"/>')
        (lugares / 'inode-directory.svg').symlink_to('folder.svg')
        for v in (3, 4):
            (self.sesion / f'gtk-{v}.0').mkdir(parents=True)
        for nombre, valor in (('ICONOS', self.iconos), ('SESION', self.sesion),
                              ('BASE', self.iconos / 'WhiteSur-dark')):
            parche = patch.object(CARPETAS, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def preparar(self, acento, tema=None):
        (self.sesion / 'gtk-3.0/noctalia.css').write_text(f'@define-color accent_color {acento};\n')
        for v in (3, 4):
            if tema:
                (self.sesion / f'gtk-{v}.0/settings.ini').write_text(
                    f'[Settings]\ngtk-icon-theme-name = {tema}\ngtk-cursor-theme-name = X\n')

    def tema(self, v=3):
        return (self.sesion / f'gtk-{v}.0/settings.ini').read_text()

    def test_cambio_de_acento_alterna_el_tema(self):
        self.preparar('#e66697', 'WhiteSur-Ricing-b')
        CARPETAS.main()
        self.assertIn('WhiteSur-Ricing-a\ngtk-cursor-theme-name = X', self.tema())
        CARPETAS.main()  # mismo acento: nada cambia
        self.assertIn('WhiteSur-Ricing-a', self.tema())
        self.preparar('#20c040')
        CARPETAS.main()
        self.assertIn('WhiteSur-Ricing-b', self.tema(4))
        lugares = self.iconos / 'WhiteSur-Ricing-b/places/scalable'
        svg = (lugares / 'folder.svg').read_text()
        rojo, verde, azul = CARPETAS.rgb(svg[svg.index('#'):][:7])
        self.assertGreater(verde, max(rojo, azul))
        self.assertIn('#ffffff', svg)
        self.assertEqual((lugares / 'inode-directory.svg').read_text(), svg)

    def test_oxygen_tine_los_azules_y_conserva_la_luz(self):
        from PIL import Image
        base = self.iconos / 'oxygen'
        for carpeta in ('places', 'apps'):
            (base / '48x48' / carpeta).mkdir(parents=True)
        imagen = Image.new('RGBA', (2, 1), (137, 171, 218, 255))
        imagen.putpixel((1, 0), (200, 40, 30, 255))  # un emblema rojo no cambia
        imagen.save(base / '48x48/places/folder.png')
        with patch.object(CARPETAS, 'OXYGEN', base):
            self.preparar('#20c040', 'Oxygen-Ricing-a')
            CARPETAS.main()
        self.assertIn('Oxygen-Ricing-b', self.tema())
        nueva = Image.open(self.iconos / 'Oxygen-Ricing-b/48x48/places/folder.png')
        rojo, verde, azul, _ = nueva.getpixel((0, 0))
        self.assertGreater(verde, max(rojo, azul))
        self.assertEqual(nueva.getpixel((1, 0)), (200, 40, 30, 255))

    def test_otros_temas_no_se_tocan(self):
        self.preparar('#e66697', 'Mint-Y')
        CARPETAS.main()
        self.assertIn('Mint-Y', self.tema())
        self.assertFalse((self.iconos / 'WhiteSur-Ricing-a').exists())


if __name__ == '__main__':
    unittest.main()


class CarpetasOxygenFaltaTests(unittest.TestCase):
    def test_sin_el_paquete_oxygen_falla_y_no_toca_los_ajustes(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            sesion = raiz / 'sesion'
            ajustes = [sesion / f'gtk-{v}.0/settings.ini' for v in (3, 4)]
            for ruta in ajustes:
                ruta.parent.mkdir(parents=True)
                ruta.write_text('[Settings]\ngtk-icon-theme-name = Oxygen-Ricing-a\n')
            antes = [r.read_text() for r in ajustes]
            with patch.object(CARPETAS, 'SESION', sesion), patch.object(CARPETAS, 'ICONOS', raiz / 'icons'), \
                    patch.object(CARPETAS, 'OXYGEN', raiz / 'no-existe'):
                self.assertEqual(CARPETAS.main(), 1)
            self.assertEqual([r.read_text() for r in ajustes], antes)
            self.assertFalse((raiz / 'icons').exists())
