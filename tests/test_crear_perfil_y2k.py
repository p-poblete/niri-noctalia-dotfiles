"""retoques() de extras/y2k/crear_perfil.py: qué sobrevive a una actualización. Home temporal; nunca el real."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
BIN = RAIZ / 'home/.local/bin'
Y2K = RAIZ / 'extras/y2k'

if not all((BIN / n).is_file() for n in ('ricing-profiles', 'animacion')) or not (Y2K / 'crear_perfil.py').is_file():
    CREAR, MOTIVO = None, 'faltan las copias del repo de ricing-profiles, animacion o crear_perfil.py'
else:
    # El módulo ejecuta ~/.local/bin/ricing-profiles al importarse: se redirige a las copias del repo y a un HOME temporal.
    _tmp = tempfile.TemporaryDirectory()
    _run = runpy.run_path
    try:
        with patch.dict(os.environ, {'HOME': _tmp.name}), \
                patch.object(runpy, 'run_path', lambda ruta, **k: _run(str(BIN / Path(ruta).name), **k)), \
                patch.object(sys, 'path', [str(Y2K), *sys.path]):
            import crear_perfil as CREAR
        MOTIVO = ''
    except Exception as error:  # dependencias del sistema ausentes (gi, etc.)
        CREAR, MOTIVO = None, f'no se pudo importar crear_perfil: {error}'


def ajustes(modo, esquema, **sitio):
    return {'theme': {'source': 'wallpaper', 'wallpaper_scheme': esquema, 'mode': modo},
            'desktop_widgets': {'widget': {'a': {'type': 'clock', **sitio}, 'b': {'type': 'weather', 'cx': 5, 'otro': 1}}}}


@unittest.skipIf(CREAR is None, MOTIVO)
class RetoquesTests(unittest.TestCase):
    def test_sin_perfil_devuelve_los_valores_iniciales(self):
        tema, fondos, sitios = CREAR.retoques({'profiles': {}, 'active': None}, None)
        self.assertEqual(tema, CREAR.INICIALES['theme'])
        self.assertIsNone(fondos)
        self.assertEqual(sitios, {})

    def test_perfil_inactivo_conserva_lo_guardado(self):
        fondos = {'default': 'x.png', 'monitors': {}}
        catalogo = {'active': 'otro', 'profiles': {'p': {
            'snapshot': {'noctalia': ajustes('dark', 'vibrant', cx=0.2, cy=0.4, output='DP-1', color='rojo')}, 'wallpapers': fondos}}}
        tema, fondos_, sitios = CREAR.retoques(catalogo, 'p')
        self.assertEqual((tema['mode'], tema['wallpaper_scheme'], tema['source']), ('dark', 'vibrant', 'wallpaper'))
        self.assertEqual(fondos_, fondos)
        self.assertEqual(sitios['clock'], {'cx': 0.2, 'cy': 0.4, 'output': 'DP-1'})  # solo las claves de posición
        self.assertEqual(sitios['weather'], {'cx': 5})

    def test_perfil_activo_lee_el_estado_vivo(self):
        guardado = ajustes('light', 'faithful', cx=1)
        vivo = ajustes('dark', 'content', cx=0.9, rotation=10)
        vivo['theme']['source'] = 'manual'
        catalogo = {'active': 'p', 'profiles': {'p': {'snapshot': {'noctalia': guardado}, 'wallpapers': {'default': 'viejo'}}}}
        with patch.dict(CREAR.rp, {'read_settings': lambda: vivo, 'wallpaper_layout': lambda: 'crudo',
                                   'owned_wallpaper_layout': lambda crudo: {'default': 'vivo', 'de': crudo}}):
            tema, fondos, sitios = CREAR.retoques(catalogo, 'p')
        self.assertEqual((tema['mode'], tema['wallpaper_scheme']), ('dark', 'content'))
        self.assertEqual(tema['source'], 'wallpaper')  # la paleta manual vuelve al fondo
        self.assertEqual(fondos, {'default': 'vivo', 'de': 'crudo'})
        self.assertEqual(sitios['clock'], {'cx': 0.9, 'rotation': 10})


@unittest.skipIf(CREAR is None, MOTIVO)
class SonidoEntradaTests(unittest.TestCase):
    def test_perfil_nuevo_lleva_sonido(self):
        self.assertEqual(CREAR.sonido_entrada(None), {'sonido_ofrecido': True, 'sound': str(CREAR.SONIDO)})

    def test_perfil_anterior_a_los_sonidos_lo_recibe(self):
        self.assertEqual(CREAR.sonido_entrada({'name': 'Y2K'})['sound'], str(CREAR.SONIDO))

    def test_sonido_propio_se_respeta(self):
        self.assertEqual(CREAR.sonido_entrada({'sound': '/mio.wav'})['sound'], '/mio.wav')

    def test_si_piero_la_quito_no_se_repone(self):
        self.assertEqual(CREAR.sonido_entrada({'name': 'Y2K', 'sonido_ofrecido': True}), {})

    def test_si_sigue_puesta_se_conserva(self):
        self.assertEqual(CREAR.sonido_entrada({'sonido_ofrecido': True, 'sound': '/x.wav'}), {'sound': '/x.wav'})


class WavTests(unittest.TestCase):
    def test_duracion_pico_y_extremos(self):
        sys.path.insert(0, str(Y2K))
        import generar_sonidos as G
        with tempfile.TemporaryDirectory() as tmp:
            G.generar(tmp)
            for nombre, maximo in (('orbe', 0.4), ('boton', 0.4), ('entrada', 1.5)):
                dur, pico, extremos = G.medir(Path(tmp) / f'{nombre}.wav')
                self.assertLessEqual(dur, maximo)
                self.assertLessEqual(pico, -18)
                self.assertEqual(extremos, (0, 0))


if __name__ == '__main__':
    unittest.main()
