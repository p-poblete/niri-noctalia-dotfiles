#!/usr/bin/python3
"""Crea (o actualiza) el tema «Petra» en el catálogo de ricing-profiles sin aplicarlo.

Parte del tema Base (no hereda el material ni el gancho de Liquid Glass) y define:
paleta azul noche / plata / violeta, fondo HUD generado, JetBrains Mono en Noctalia,
Inter en GTK, iconos Papirus-Dark, cursor Bibata-Modern-Ice, widgets HUD y sonido.
Uso: crear_perfil.py   (el gestor Super+P debe estar cerrado)
"""
import copy
import fcntl
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
rp = runpy.run_path(str(Path.home() / '.local/bin/ricing-profiles'), run_name='ricing_profiles')
from generar_fondo import generar  # noqa: E402

NOMBRE = 'Petra'
SONIDO = Path.home() / '.local/share/ricing-profiles/sonidos/petra-arranque.wav'
# Proyecto del asistente (otro repo): PETRA_PROYECTO si se movió.
GANCHO = Path(os.path.expanduser(os.getenv('PETRA_PROYECTO', '~/Proyectos/Personales/Petra'))) / 'tema_escritorio.sh'
# Animación de ventanas propia: proyección holográfica (selector «animacion»).
ANIMACION = 'holograma'
animacion = runpy.run_path(str(Path.home() / '.local/bin/animacion'), run_name='animacion')
BASE, PLATA, VIOLETA = '#0F172A', '#CBD5E1', '#8B5CF6'

PALETA = {
    'dark': {
        'mSurface': BASE, 'mOnSurface': PLATA, 'mSurfaceVariant': '#1E293B', 'mOnSurfaceVariant': '#94A3B8',
        'mPrimary': VIOLETA, 'mOnPrimary': '#F8FAFC', 'mSecondary': PLATA, 'mOnSecondary': BASE,
        'mTertiary': '#C4B5FD', 'mOnTertiary': BASE, 'mError': '#F87171', 'mOnError': BASE,
        'mOutline': '#334155', 'mShadow': '#020617', 'mHover': '#1E293B', 'mOnHover': '#E2E8F0',
    },
    'light': {
        'mSurface': '#E2E8F0', 'mOnSurface': BASE, 'mSurfaceVariant': PLATA, 'mOnSurfaceVariant': '#334155',
        'mPrimary': '#7C3AED', 'mOnPrimary': '#FFFFFF', 'mSecondary': '#475569', 'mOnSecondary': '#FFFFFF',
        'mTertiary': '#6D28D9', 'mOnTertiary': '#FFFFFF', 'mError': '#DC2626', 'mOnError': '#FFFFFF',
        'mOutline': '#94A3B8', 'mShadow': BASE, 'mHover': PLATA, 'mOnHover': BASE,
    },
}

GTK_SETTINGS = '''[Settings]
gtk-font-name=Inter Variable 10
gtk-icon-theme-name=Papirus-Dark
gtk-cursor-theme-name=Bibata-Modern-Ice
gtk-cursor-theme-size=24
gtk-application-prefer-dark-theme=true
gtk-theme-name=adw-gtk3-dark
'''

SOMBRA = f'''// Tema Petra: sombra profunda y borde violeta fino solo en la ventana activa.
layout {{
    shadow {{
        on
        softness 18
        spread 2
        offset x=0 y=6
        color "#0206178c"
        inactive-color "#02061766"
    }}
    border {{
        on
        width 1
        active-color "{VIOLETA}99"
        inactive-color "#00000000"
        urgent-color "#F87171ff"
    }}
}}
'''

# Barra morada y mínima: navegación | hora | música, OCR, asistente y sistema.
# Fuera: entradas desactivadas de Base, pomodoro, gato, teléfono, Wallhaven, fondos y modo claro/oscuro
# (el tema tiene fondo propio y es solo oscuro).
BARRA = {
    'start': ['launcher', 'workspaces', 'group:g1'],
    'center': ['clock'],
    'end': ['media', 'ocr_2', 'group:ia', 'group:sistema', 'session'],
    'widget_spacing': 8,
    'capsule_group': [
        {'id': grupo, 'members': miembros, 'enabled': True, 'accordion': False, 'accordion_direction': 'end',
         'border_width': 1.0, 'fill': '#8B5CF624', 'opacity': 1.0, 'padding': 6.0}
        for grupo, miembros in (
            ('g1', ['volume', 'brightness']),
            # Orbe de Petra (plugin) en lugar del botón de micrófono «petra», que siguen usando otros temas.
            ('ia', ['scoria/petra-hud:orbe', 'pill']),
            ('sistema', ['notifications', 'bluetooth', 'network', 'battery', 'control-center']),
        )],
}

# Texto violeta claro, iconos violeta y borde violeta oscuro.
BARRA_COLORES = {'color': '#A78BFA', 'icon_color': '#8B5CF6', 'border': '#5B21B6'}

FONDO_WIDGET = {'background': True, 'background_color': 'surface', 'background_opacity': 0.62,
                'background_padding': 14, 'background_radius': 14, 'shadow': False,
                'font_family': 'JetBrains Mono'}


MONITORES = ('eDP-1', 'HDMI-A-1')  # pantalla del portátil y el externo que usan los otros temas


def widget(tipo, cx, cy, ancho=0.0, alto=0.0, ajustes=None, fondo=True):
    datos = {'box_width': float(ancho), 'box_height': float(alto), 'cx': float(cx), 'cy': float(cy),
             'enabled': True, 'output': 'eDP-1', 'placement_width': 1536.0, 'placement_height': 864.0,
             'rotation': 0.0, 'type': tipo}
    # Sin fondo del anfitrión: los widgets del plugin ya dibujan su tarjeta HUD.
    datos['settings'] = {**(FONDO_WIDGET if fondo else {'background': False}), **(ajustes or {})}
    if tipo == 'calendar':
        datos['settings'].pop('shadow', None)  # El calendario no tiene sombra propia.
    return datos


def widgets():
    """Dos columnas a la izquierda del reactor: telemetría (hora, estado, sistema, red, energía,
    música) y planificación (clima, agenda, tareas); a la derecha, solo el reloj analógico y
    las etiquetas del fondo. Visualizador en el núcleo del reactor (62 %)."""
    lista = [
        # Rejilla (unidades de colocación 1536×864): márgenes laterales de 24 y 14 entre tarjetas.
        # Telemetría x 24-316 (centro 170); planificación x 328-620 (centro 474), 12 antes del
        # anillo exterior del reactor (x 632 = 952 - 320).
        # Hora digital grande y fecha; a la derecha, su pareja analógica sin tarjeta.
        widget('clock', 144, 70, 240, 70, {'clock_style': 'digital', 'format': '{:%H:%M}',
               'color': 'on_surface', 'center_text': False, 'background': False}),
        widget('clock', 144, 118, 240, 24, {'clock_style': 'digital', 'format': '{:%d · %m · %Y}',
               'color': 'primary', 'center_text': False, 'background': False}),
        widget('clock', 1468, 82, 88, 88, {'clock_style': 'analog', 'circle': True, 'show_seconds': True,
               'color': 'primary', 'background': False}),
        # Estado de Petra (plugin propio).
        widget('scoria/petra-hud:estado', 170, 201, fondo=False),
        # Medidores tipo reactor: CPU+temperatura, RAM y GPU.
        # CPU (uso y temperatura), RAM y GPU con etiquetas (plugin: el medidor nativo no muestra stat2).
        widget('scoria/petra-hud:sistema', 170, 322, fondo=False),
        # Red (bajada y subida).
        widget('sysmon', 170, 437, 292, 118, {'display': 'graph', 'stat': 'net_rx', 'stat2': 'net_tx',
               'show_label': True, 'network_speed_unit': 'auto'}),
        # Batería (plugin propio).
        widget('scoria/petra-hud:bateria', 170, 546, fondo=False),
        # Música, oculta si no suena nada.
        widget('media_player', 170, 647, 292, 100, {'layout': 'horizontal', 'color': 'on_surface',
               'hide_when_no_media': True, 'album_art_background': False}),
        # Segunda columna: clima, agenda y tareas (antes a la derecha, chocaban con el reactor).
        # Las tarjetas crecen desde su centro: cada hueco cubre su altura máxima, con 12 entre tarjetas.
        # Telemetría: estado 136-266 (con cuota de Groq y 2 líneas), sistema 278-366, red 378-496,
        # energía 507-585, música 597-697. Planificación: clima 136-280, agenda 292-462 (máx. 3 avisos),
        # tareas 474-642. Ambas columnas empiezan en 136, bajo la fecha.
        # Clima propio del plugin: el nativo tiene ancho fijo y cortaba «Mayormente despejado».
        widget('scoria/petra-hud:clima', 474, 208, fondo=False),
        # Agenda de avisos de Petra (hoy, mañana, próximos) en lugar del calendario mensual.
        widget('scoria/petra-hud:agenda', 474, 377, fondo=False),
        widget('scoria/petra-hud:tareas', 474, 558, fondo=False),
        # Visualizador de audio en anillos sobre el núcleo del fondo (centro 62 %, 50 %).
        widget('fancy_audio_visualizer', 952, 432, 260, 260, {
            'background': False, 'visualization_mode': 'rings', 'sensitivity': 1.4, 'rotation_speed': 0.4,
            'ring_opacity': 0.7, 'inner_diameter': 0.55, 'bloom_intensity': 0.45, 'fade_when_idle': True,
            'primary_color': 'primary', 'secondary_color': 'secondary'}, fondo=False),
    ]
    orden, tabla = [], {}
    # Mismo diseño en el monitor externo (con la tapa cerrada solo queda ese): Noctalia reescala cx/cy
    # desde la colocación de 1536×864 al tamaño de cada salida.
    for n, salida in enumerate(MONITORES):
        for i, datos in enumerate(lista, 1):
            clave = f'desktop-widget-{n * 0x100 + i:016x}'
            orden.append(clave)
            tabla[clave] = {**copy.deepcopy(datos), 'output': salida}
    return {'enabled': True, 'widget_order': orden,
            'grid': {'cell_size': 16, 'major_interval': 4, 'visible': True}, 'widget': tabla}


def construir(catalogo):
    base = catalogo['profiles'].get('liquid-clear') or next(iter(catalogo['profiles'].values()))
    snap = copy.deepcopy(base['snapshot'])
    snap.pop('palette', None)
    n = snap['noctalia']
    n['hooks'] = {'wallpaper_changed': []}
    n['shell'].update(font_family='JetBrains Mono', corner_radius_scale=0.7, app_icon_colorize=False)
    n['shell'].setdefault('panel', {}).update(border_color='outline_variant', transparency_mode='glass')
    n['desktop_widgets'] = widgets()
    n['dock'].update(position='bottom', auto_hide=True, background_opacity=0.72, border='outline_variant',
                     border_width=1.0, radius=14, radius_top_left=14, radius_top_right=14,
                     radius_bottom_left=14, radius_bottom_right=14, icon_size=40, magnification=True,
                     magnification_scale=1.25)
    for barra in n.get('bar', {}).values():
        barra.update(radius=12, radius_top_left=12, radius_top_right=12, radius_bottom_left=12,
                     radius_bottom_right=12, border_width=1.0, background_opacity=0.78,
                     concave_edge_corners=False, font_weight=500)
        barra.pop('border', None)  # Se fija con la paleta (contorno violeta).
        barra.update(copy.deepcopy(BARRA))
    archivos = snap['files']
    for v in (3, 4):
        archivos[f'.config/niri-session/gtk-{v}.0/settings.ini'] = GTK_SETTINGS
    archivos['.config/niri/ricing-shadow.kdl'] = SOMBRA
    preset = animacion['LIBRARY'] / f'{ANIMACION}.kdl'
    if preset.is_file():  # Mismos movimientos que Base; solo cambian apertura y cierre.
        archivos['.config/niri/nirimation.kdl'] = animacion['merge'](
            archivos['.config/niri/nirimation.kdl'], preset.read_text(), ANIMACION).replace(
            '// Base: encendido/apagado CRT (preset local crt).', '// Petra: proyección holográfica (preset local holograma).', 1)
    ventanas = archivos['.config/niri/ricing-windows.kdl']
    archivos['.config/niri/ricing-windows.kdl'] = ventanas.replace(
        'geometry-corner-radius 16', 'geometry-corner-radius 10', 1).replace(
        '// Prueba acordada: cristal discreto, espacio equilibrado y movimiento controlado.',
        '// Tema Petra: esquinas más técnicas (10 px); resto igual que Base.', 1)
    return snap


def main():
    estado = rp['STATE'].parent
    with (estado / 'selector.lock').open('a') as cerrojo:
        try:
            fcntl.flock(cerrojo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit('Cierra el gestor de temas (Super+P) y vuelve a ejecutar.')
        catalogo = rp['load_catalog']()
        with tempfile.TemporaryDirectory(prefix='petra-fondo-') as tmp:
            fondo_tmp = Path(tmp) / 'petra-hud.png'
            generar(str(fondo_tmp), 1920, 1080)
            fondo, _ = rp['store_image'](str(fondo_tmp))
        pid = next((k for k, p in catalogo['profiles'].items() if p.get('name') == NOMBRE), None)
        if pid == catalogo['active']:
            print(f'{NOMBRE} está activo: se guardará pendiente; aplícalo con ricing-profiles --aplicar {NOMBRE}')
        perfil = {'name': NOMBRE, 'snapshot': construir(catalogo), 'wallpaper': fondo,
                  'wallpapers': {'default': fondo, 'monitors': {}}, 'icon_source': 'wallpaper',
                  'wallpaper_pending': True}
        if SONIDO.is_file():
            perfil['sound'] = str(SONIDO)
        if GANCHO.is_file():  # El tema y el asistente van juntos.
            perfil['al_entrar'] = [str(GANCHO), 'entrar']
            perfil['al_salir'] = [str(GANCHO), 'salir']
        else:
            print(f'Aviso: no existe {GANCHO}; el tema no encenderá ni apagará a Petra (define PETRA_PROYECTO).',
                  file=sys.stderr)
        nuevo = pid is None
        pid = pid or rp['uuid'].uuid4().hex
        catalogo['profiles'][pid] = perfil
        rp['circular_icon'](fondo)
        rp['save_catalog'](catalogo)
        # Paleta y colores de apps con el motor nativo de Noctalia; barra morada.
        rp['save_profile_colors'](catalogo, pid, PALETA, BARRA_COLORES, mode='dark')
        print(('CREADO ' if nuevo else 'ACTUALIZADO ') + NOMBRE + ' ' + pid)


if __name__ == '__main__':
    main()
