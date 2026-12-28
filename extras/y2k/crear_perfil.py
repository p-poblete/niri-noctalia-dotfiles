#!/usr/bin/python3
"""Crea (o actualiza) el tema «Y2K» en el catálogo de ricing-profiles sin aplicarlo.

Parte de Liquid Glass y lo convierte en una consola de cromo: una sola barra inferior (aplicaciones,
pantallas y estado), ventanas de metal y objetos propios (plugin scoria/y2k). Ningún color es fijo:
todo sale de la paleta que Noctalia genera del fondo, en claro y en oscuro.
Uso: crear_perfil.py   (el gestor Super+P debe estar cerrado y Noctalia en marcha)
"""
import copy
import fcntl
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
rp = runpy.run_path(str(Path.home() / '.local/bin/ricing-profiles'), run_name='ricing_profiles')
animacion = runpy.run_path(str(Path.home() / '.local/bin/animacion'), run_name='animacion')
from generar_fondo import generar  # noqa: E402

NOMBRE, ORIGEN = 'Y2K', 'Liquid Glass'
NOCTALIA = Path.home() / '.local/bin/noctalia'
ENTORNO = {**os.environ, 'XDG_CONFIG_HOME': str(Path.home() / '.config/niri-session')}  # Como runtime() de ricing-profiles.
LETRA, TITULAR = 'Open Sans', 'Michroma'
ICONOS, CURSOR = 'Oxygen-Ricing-a', 'oxy-chrome'
ESQUEMA, MODO = 'faithful', 'light'
RADIO = 14
INICIALES = {'theme': {'source': 'wallpaper', 'wallpaper_scheme': ESQUEMA, 'mode': MODO}}

# Se añade detrás del CSS heredado. shade() aclara u oscurece el color de la paleta: el mismo
# degradado da plata en claro y acero en oscuro.
CSS = '''
/* BEGIN RICING Y2K */
/* El metal parte de la paleta con luz añadida: sin ella, en oscuro los degradados no se ven. */
@define-color y2k_metal mix(@rg_base, white, 0.16);
@define-color y2k_vista shade(@rg_base, 1.09);
@define-color y2k_filo mix(@rg_base, @window_fg_color, 0.45);
@define-color y2k_hueco mix(@rg_base, @window_fg_color, 0.22);
/* Metal cepillado en la ventana: una sola pieza, con la luz arriba. */
%(ventana)s {
    background-color: @y2k_metal;
    background-image: repeating-linear-gradient(to bottom, rgba(255,255,255,0.07), rgba(255,255,255,0.07) 1px, rgba(0,0,0,0.025) 1px, rgba(0,0,0,0.025) 2px),
        linear-gradient(to bottom, mix(@y2k_metal, white, 0.10), @y2k_metal 50px, shade(@y2k_metal, 0.82));
    border-radius: 14px;
}
/* El contenido va hundido y liso: es donde se lee. */
%(vista)s { background-color: @y2k_vista; background-image: none; color: @window_fg_color; }
%(marco)s { margin: 0 8px 8px 8px; border: 1px solid @y2k_filo; border-radius: 8px; box-shadow: 0 1px 0 alpha(white, 0.5); }
/* Barra lateral de Nemo: plástico con la luz a la izquierda. Lo pinta el panel y no la lista, que repetiría el degradado en cada columna. */
window.nemo-window:not(.popup) .sidebar { background-image: linear-gradient(to right, mix(@y2k_vista, white, 0.14), @y2k_vista); }
window.nemo-window .sidebar treeview.view:not(:selected) { background-color: transparent; background-image: none; }
/* Botones de cromo con corte seco a media altura. */
%(botones)s {
    background-image: linear-gradient(to bottom, mix(@y2k_metal, white, 0.32), mix(@y2k_metal, white, 0.08) 48%%, shade(@y2k_metal, 0.80) 52%%, mix(@y2k_metal, white, 0.16));
    color: @window_fg_color;
    border-radius: 999px;
    box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 2px 0 alpha(white, 0.28);
}
%(encima)s { background-image: linear-gradient(to bottom, mix(@y2k_metal, white, 0.42), mix(@y2k_metal, white, 0.16) 48%%, shade(@y2k_metal, 0.90) 52%%, mix(@y2k_metal, white, 0.26)); }
%(pulsados)s {
    background-image: linear-gradient(to bottom, shade(@rg_base, 0.78), shade(@rg_base, 0.98));
    box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 2px 3px alpha(black, 0.25);
}
/* Gel del acento en lo principal y en la selección. */
button.suggested-action, window.unified .math-buttons button.suggested-action {
    background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.30), shade(@accent_bg_color, 1.08) 48%%, shade(@accent_bg_color, 0.96) 52%%, shade(@accent_bg_color, 1.15));
    color: @accent_fg_color;
    border-radius: 999px;
    box-shadow: inset 0 0 0 1px shade(@accent_bg_color, 0.65), inset 0 2px 0 alpha(white, 0.35);
}
/* El «=» de la calculadora: el corte de la mitad oscurece justo donde va la etiqueta y en claro la deja en 4,3; aquí la banda central se aclara. */
window.unified .math-buttons button.suggested-action {
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.32), shade(@accent_bg_color, 1.14) 40%%, shade(@accent_bg_color, 1.08) 60%%, shade(@accent_bg_color, 1.18));
}
%(seleccion)s {
    background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.22), shade(@accent_bg_color, 1.04) 49%%, shade(@accent_bg_color, 0.94) 51%%, shade(@accent_bg_color, 1.10));
    color: @accent_fg_color;
    border-radius: 7px;
}
list row:selected label, list row:selected image, placessidebar row:selected label { color: @accent_fg_color; }
/* Ruta activa de Nemo con el acento. */
%(ruta)s {
    background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.30), shade(@accent_bg_color, 1.08) 48%%, shade(@accent_bg_color, 0.96) 52%%, shade(@accent_bg_color, 1.15));
    color: @accent_fg_color;
    box-shadow: inset 0 0 0 1px shade(@accent_bg_color, 0.65), inset 0 2px 0 alpha(white, 0.35);
}
entry {
    background-color: @y2k_vista;
    box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 2px 3px alpha(black, 0.14);
}
/* Esferas de la cabecera: maximizar de cromo y cerrar de gel. */
%(esferas)s {
    color: transparent;
    background-image: linear-gradient(to bottom, mix(@y2k_metal, white, 0.75), mix(@y2k_metal, white, 0.25) 48%%, shade(@y2k_metal, 0.62) 52%%, mix(@y2k_metal, white, 0.50));
    background-color: @rg_base;
    box-shadow: inset 0 0 0 1px @y2k_filo;
    min-width: 15px; min-height: 15px;
}
%(cerrar)s {
    background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.5), @accent_bg_color 48%%, shade(@accent_bg_color, 0.8) 52%%, shade(@accent_bg_color, 1.25));
    box-shadow: inset 0 0 0 1px shade(@accent_bg_color, 0.6);
}
/* Cabecera cromada: reflejo con corte seco a media altura, filo claro arriba y oscuro abajo. */
%(cabecera)s {
    background-color: @y2k_metal;
    background-image: linear-gradient(to bottom, shade(@y2k_metal, 1.14), shade(@y2k_metal, 1.0) 49%%, shade(@y2k_metal, 0.70) 51%%, shade(@y2k_metal, 0.9));
    color: @window_fg_color;
    border-radius: 14px 14px 0 0;
    box-shadow: inset 0 1px 0 alpha(white, 0.75), inset 0 -1px 0 alpha(black, 0.35);
}
/* Desplazamiento de gel: carril hundido, deslizador del acento con corte seco y brillo. */
scrollbar trough { background-color: shade(@y2k_vista, 0.9); background-image: none; border: 0; border-radius: 999px; box-shadow: inset 0 1px 3px alpha(black, 0.3), inset 0 0 0 1px alpha(@y2k_filo, 0.6); }
scrollbar slider {
    min-width: 9px; min-height: 9px; margin: 1px; border: 0; border-radius: 999px;
    background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.30), shade(@accent_bg_color, 1.08) 48%%, shade(@accent_bg_color, 0.94) 52%%, shade(@accent_bg_color, 1.12));
    box-shadow: inset 0 0 0 1px shade(@accent_bg_color, 0.6), inset 0 1px 0 alpha(white, 0.5);
}
scrollbar slider:hover { background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.42), shade(@accent_bg_color, 1.18) 48%%, shade(@accent_bg_color, 1.02) 52%%, shade(@accent_bg_color, 1.22)); }
scrollbar slider:active { background-image: linear-gradient(to bottom, shade(@accent_bg_color, 0.85), shade(@accent_bg_color, 1.0)); }
/* Panel lateral biselado y contenido hundido con sombra interior suave. */
%(lateral)s { border-right: 1px solid alpha(black, 0.25); box-shadow: inset -1px 0 0 alpha(white, 0.55); }
%(hundido)s { box-shadow: inset 0 3px 6px -2px alpha(black, 0.28), inset 3px 0 6px -3px alpha(black, 0.18); }
/* Campos como pantalla hundida; botones planos que se hunden al pulsar. */
entry, %(campos)s { background-color: @y2k_vista; background-image: linear-gradient(to bottom, alpha(black, 0.12), alpha(black, 0) 40%%); border-radius: 999px; box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 2px 4px alpha(black, 0.25), 0 1px 0 alpha(white, 0.5); }
button:active, button:checked:not(.suggested-action) { box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 3px 5px alpha(black, 0.35); }
/* Menús de metal suave con filo y fila activa de gel. */
%(menus)s { background-color: @y2k_metal; background-image: linear-gradient(to bottom, mix(@y2k_metal, white, 0.06), @y2k_metal 40%%); color: @window_fg_color; border-radius: 10px; box-shadow: inset 0 0 0 1px @y2k_filo, inset 0 1px 0 alpha(white, 0.7); }
%(filas)s {
    color: @accent_fg_color; border-radius: 7px; background-color: @accent_bg_color;
    background-image: linear-gradient(to bottom, shade(@accent_bg_color, 1.40), shade(@accent_bg_color, 1.24) 49%%, shade(@accent_bg_color, 1.12) 51%%, shade(@accent_bg_color, 1.26));
}
%(filas)s * { color: @accent_fg_color; }
/* END RICING Y2K */
'''
SELECTORES = {
    3: {'ventana': 'window.nemo-window, window.xed-window, window.xreader-window, window.xviewer-window, window.unified, window.csd:not(.popup)',
        'vista': '.nemo-window .nemo-window-pane .view:not(:selected), .nemo-window notebook > stack iconview:not(:selected), '
                 '.nemo-window .sidebar, .nemo-window .sidebar .view:not(:selected), .xed-window .view text, .xed-window .view border, '
                 'window.csd:not(.popup) scrolledwindow .view:not(:selected), window.csd:not(.popup) scrolledwindow list',
        'marco': '.nemo-window paned, .xed-window paned',
        'botones': '.primary-toolbar button, headerbar button:not(.titlebutton):not(.suggested-action):not(.destructive-action), '
                   'window.unified .math-buttons button:not(.suggested-action)',
        'encima': '.primary-toolbar button:hover, headerbar button:hover:not(.titlebutton):not(.suggested-action):not(.destructive-action), '
                  'window.unified .math-buttons button:not(.suggested-action):hover',
        'pulsados': '.primary-toolbar button:active, .primary-toolbar button:checked, headerbar button:checked:not(.titlebutton), '
                    'window.unified .math-buttons button:not(.suggested-action):active',
        'ruta': '.nemo-window .path-bar button:checked',
        'seleccion': 'treeview.view:selected, treeview.view:selected:focus, .view:selected, iconview:selected, list row:selected, '
                     'placessidebar row:selected, .nemo-window .sidebar .view:selected, .nemo-window .sidebar .view:selected:focus, '
                     '.nemo-window .view:selected, .nemo-window iconview:selected, window.csd:not(.popup) .view:selected',
        'esferas': 'headerbar button.titlebutton.minimize image, headerbar button.titlebutton.maximize image',
        'cerrar': 'headerbar button.titlebutton.close image',
        'cabecera': '.nemo-window toolbar.horizontal.primary-toolbar, .xed-window toolbar.horizontal.primary-toolbar, window.csd:not(.popup) headerbar, window.csd:not(.popup) .titlebar, '
                    'window.unified.csd:not(.popup) headerbar.titlebar:not(.x)',  # la calculadora: la regla de fondo transparente pesa más
        'lateral': '.nemo-window .sidebar, .xed-window .sidebar',
        'hundido': '.nemo-window .nemo-window-pane .view:not(:selected), .nemo-window notebook > stack scrolledwindow',
        'campos': '.nemo-window .path-bar-box entry, .nemo-window .location-entry, headerbar entry',
        'menus': 'menu, .menu, .popup menu',
        'filas': 'menuitem:hover, menu menuitem:hover, .menu menuitem:hover'},
    4: {'ventana': 'window.background', 'vista': 'window.background .content-pane, window.background .view, window.background textview > text',
        'marco': 'window.background textview',
        'botones': 'headerbar button:not(.close):not(.minimize):not(.maximize):not(.suggested-action):not(.destructive-action)',
        'encima': 'headerbar button:hover:not(.close):not(.minimize):not(.maximize):not(.suggested-action):not(.destructive-action)',
        'pulsados': 'headerbar button:checked:not(.suggested-action)',
        'ruta': 'headerbar button.path-bar-button:checked',
        'seleccion': '.navigation-sidebar > row:selected, placessidebar row:selected, gridview > child:selected, '
                     'columnview row:selected, listview > row:selected',
        'esferas': 'headerbar windowcontrols button.minimize image, headerbar windowcontrols button.maximize image',
        'cerrar': 'headerbar windowcontrols button.close image',
        'cabecera': 'headerbar',
        'lateral': '.navigation-sidebar, .sidebar-pane',
        'hundido': 'window.background .content-pane',
        'campos': 'searchbar entry, headerbar entry',
        'menus': 'popover.menu > contents, popover > contents',
        'filas': 'popover modelbutton:hover, popover.menu modelbutton:hover'},
}

# Plantilla de Noctalia: el borde y la sombra de niri siguen la paleta.
BORDE = '''// Tema Y2K: filo de cromo; la ventana activa lleva el acento. Generado por Noctalia.
layout {
    shadow {
        on
        softness 24
        spread 1
        offset x=0 y=8
        color "{{colors.on_surface.default.hex}}59"
        inactive-color "{{colors.on_surface.default.hex}}2e"
    }
    border {
        on
        width 2
        active-gradient from="{{colors.surface.default.hex}}" to="{{colors.primary.default.hex}}" angle=180
        inactive-gradient from="{{colors.surface.default.hex}}" to="{{colors.outline.default.hex}}" angle=180
        urgent-color "{{colors.error.default.hex}}"
    }
}
'''
FUZZEL = '''[colors]
background={{colors.surface.default.hex}}f5
text={{colors.on_surface.default.hex}}ff
match={{colors.primary.default.hex}}ff
selection={{colors.primary.default.hex}}4d
selection-text={{colors.on_surface.default.hex}}ff
selection-match={{colors.primary.default.hex}}ff
border={{colors.outline.default.hex}}ff
'''

# Elementos de barra propios: [widget.*] es común a todos los temas, de ahí el prefijo.
ICONOS_ESCALA = 1.25
APPS = ['nemo', 'brave-browser', 'Alacritty', 'md.obsidian.Obsidian', 'com.spotify.Client']
WIDGETS_BARRA = {
    'y2k_apps': {'type': 'taskbar', 'pinned': APPS, 'pinned_opacity': 1.0, 'colorize_icons': False, 'icon_scale': 1.8,
                 'item_spacing': 8, 'show_active_indicator': True, 'active_indicator_color': 'primary',
                 'group_by_workspace': False},
    'y2k_ventana': {'type': 'active_window', 'min_length': 160.0, 'max_length': 160.0, 'icon_size': 18.0, 'title_scroll': 'none',
                    'show_empty_label': True, 'empty_label': 'Escritorio', 'colorize_icons': False},
    'y2k_musica': {'type': 'media', 'max_length': 110.0, 'art_size': 18.0, 'hide_when_no_media': True, 'title_scroll': 'none'},
    # Iconos de estado algo mayores. En la pantalla, la letra es `on_display` y la pista de la batería
    # se mezcla hacia ella: sin un color propio el nivel no se distingue.
    'y2k_bateria': {'type': 'battery', 'display_mode': 'graphic', 'show_label': True, 'color': 'primary', 'scale': ICONOS_ESCALA},
    'y2k_notificaciones': {'type': 'notifications', 'hide_when_no_unread': True, 'scale': ICONOS_ESCALA},
    'y2k_bluetooth': {'type': 'bluetooth', 'scale': ICONOS_ESCALA},
    'y2k_red': {'type': 'network', 'show_label': False, 'scale': ICONOS_ESCALA},
    'y2k_volumen': {'type': 'volume', 'show_label': False, 'scale': ICONOS_ESCALA},
    'y2k_brillo': {'type': 'brightness', 'show_label': False, 'scale': ICONOS_ESCALA},
    'y2k_hora': {'type': 'clock', 'format': '{:%H:%M  ·  %a %d %b}'},
}


def grupo(ident, miembros, relleno, letra, **extra):
    return {'id': ident, 'members': miembros, 'enabled': True, 'accordion': False, 'accordion_direction': 'end',
            'border': 'outline_variant', 'border_width': 1.0, 'fill': relleno, 'foreground': letra, 'opacity': 1.0, 'padding': 12.0, **extra}


# Pantallas: roles del fork de Noctalia, oscuro y claro tanto en modo claro como en oscuro.
PANTALLA = ('display', 'on_display')
BARRA = {
    # La pantalla va tras las apps y no centrada: con música crece y taparía el grupo del final.
    'start': ['scoria/y2k:orbe', 'group:apps', 'group:lcd'],
    'center': [],
    # `pill` (uso de Claude) fija sus colores para el fondo de la paleta: va en cápsula propia, no en la pantalla oscura.
    'end': ['group:uso', 'group:estado', 'session_mac'],
    'capsule_group': [
        grupo('apps', ['y2k_apps'], 'surface_container', 'on_surface'),
        grupo('lcd', ['workspaces', 'y2k_ventana', 'y2k_musica'], *PANTALLA),
        grupo('uso', ['pill'], 'surface_container', 'on_surface'),
        # `bar` (teléfono) va en la barra lateral: aquí, su etiqueta «Sin red» desborda la cápsula cuando el móvil no está.
        grupo('estado', ['petra', 'y2k_notificaciones', 'y2k_red', 'y2k_volumen',
                         'y2k_bateria', 'control_center_mac', 'y2k_hora'], *PANTALLA),
    ],
}

# Segunda barra, vertical a la izquierda: los indicadores secundarios, siempre a la vista.
LATERAL = {
    'start': [],
    'center': ['group:fondo', 'group:utiles', 'group:equipo'],  # Juntos: repartidos dejaban huecos grandes.
    'end': [],
    'capsule_group': [
        grupo('fondo', ['wallpaper_mac', 'wallhaven', 'toggle', 'theme_mode'], 'surface_container', 'on_surface'),
        grupo('utiles', ['cat', 'widget', 'ocr_2', 'ocr', 'Teclado', 'widget_2', 'bar_2'], *PANTALLA),
        grupo('equipo', ['status', 'bar', 'y2k_bluetooth', 'y2k_brillo'], 'surface_container', 'on_surface'),
    ],
}


def objeto(tipo, cx, cy, **ajustes):
    return {'type': tipo, 'enabled': True, 'output': 'eDP-1', 'cx': float(cx), 'cy': float(cy), 'box_width': 0.0, 'box_height': 0.0,
            'placement_width': 1536.0, 'placement_height': 864.0, 'rotation': 0.0, 'settings': {'background': False, **ajustes}}


def cambiar(texto, viejo, nuevo, veces=1):
    """Sustitución que avisa si Liquid Glass cambió y el texto esperado ya no está."""
    if texto.count(viejo) < veces:
        sys.exit(f'Liquid Glass ha cambiado: no encuentro «{viejo}». Revisa crear_perfil.py.')
    return texto.replace(viejo, nuevo)


def instalar_fuentes():
    destino = Path.home() / '.local/share/fonts/ricing-y2k'
    destino.mkdir(parents=True, exist_ok=True)
    for fuente in (AQUI / 'fuentes').iterdir():
        shutil.copy2(fuente, destino / fuente.name)
    subprocess.run(['fc-cache', str(destino)], check=True)


def instalar_cursor():
    '''Cursor de cromo de Oxygen (KDE 4, LGPL), extraído del paquete de la distribución sin instalarlo.'''
    destino = Path.home() / '.local/share/icons' / CURSOR
    if not destino.is_dir():
        with tempfile.TemporaryDirectory(prefix='y2k-cursor-') as tmp:
            subprocess.run(['apt-get', 'download', 'oxygen-cursor-theme-extra'], cwd=tmp, check=True, capture_output=True)
            subprocess.run(['dpkg-deb', '-x', str(next(Path(tmp).glob('*.deb'))), f'{tmp}/x'], check=True)
            shutil.copytree(f'{tmp}/x/usr/share/icons/{CURSOR}', destino, symlinks=True)
    enlace = Path.home() / '.icons' / CURSOR  # libXcursor no busca en ~/.local/share.
    if not enlace.exists():
        enlace.symlink_to(destino)


def plantilla_terminal():
    return (rp['TEMPLATE_DIR'] / 'alacritty.toml').read_text().replace('.default.hex', '.dark.hex')


def instalar_plantilla_terminal(plantilla, colores):
    '''Noctalia mantiene al día los colores de la terminal de este tema; los demás no la cargan.'''
    sesion = Path.home() / '.config/niri-session'
    entrada = sesion / 'noctalia/templates/ricing-pantalla.toml'
    salida = sesion / 'alacritty/themes/ricing-pantalla.toml'
    entrada.write_text(plantilla)
    salida.write_text(colores)
    (sesion / 'noctalia/ricing-pantalla.toml').write_text(
        f'[theme.templates.user.ricing_pantalla]\nenabled = true\ninput_path = "{entrada}"\noutput_path = "{salida}"\n')


def instalar_plugin():
    destino = Path.home() / '.config/noctalia/plugins/y2k'
    shutil.copytree(AQUI / 'plugin', destino, dirs_exist_ok=True)

    def msg(*args):
        r = subprocess.run([str(NOCTALIA), 'msg', *args], capture_output=True, text=True, timeout=15, env=ENTORNO)
        if r.returncode:
            sys.exit(f'Noctalia rechazó {args}: {r.stderr or r.stdout}')
    msg('plugins', 'enable', 'scoria/y2k')
    for nombre, valores in WIDGETS_BARRA.items():
        for clave, valor in valores.items():
            msg('config-set', f'widget.{nombre}.{clave}', json.dumps(valor, ensure_ascii=False))


SONIDO = Path.home() / '.local/share/ricing-profiles/sonidos/y2k-entrada.wav'


def sonido_entrada(previo):
    '''Campos de sonido del perfil. «sound» se pone en un perfil nuevo o creado antes de que existieran los sonidos
    (aún sin «sonido_ofrecido»); si Piero la borra después, «sonido_ofrecido» sigue ahí y no se repone.'''
    if previo is None or not previo.get('sonido_ofrecido'):
        return {'sonido_ofrecido': True, 'sound': previo.get('sound', str(SONIDO)) if previo else str(SONIDO)}
    return {'sound': previo['sound']} if 'sound' in previo else {}


def instalar_sonido():
    SONIDO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(AQUI / 'plugin/sonidos/entrada.wav', SONIDO)


def ajustar_bloqueo(grupo_bloqueo):
    for w in grupo_bloqueo['widget'].values():
        s = w['settings']
        if 'font_family' in s:
            s['font_family'] = TITULAR if w['type'] == 'clock' else LETRA
        if 'background_opacity' in s:
            s.update(background_opacity=0.90, background_radius=float(RADIO))
        if w['type'] in ('clock', 'label'):
            s['shadow'] = False  # Letra oscura en claro: la sombra la ensucia.


def retoques(catalogo, pid):
    '''Lo que Piero ajusta a mano en Y2K y sobrevive a una actualización: modo, esquema, fondos y sitio de los objetos.'''
    if pid is None:
        return INICIALES['theme'], None, {}
    perfil = catalogo['profiles'][pid]
    vivo = pid == catalogo['active']
    ajustes = rp['read_settings']() if vivo else perfil['snapshot']['noctalia']
    fondos = rp['owned_wallpaper_layout'](rp['wallpaper_layout']()) if vivo else perfil.get('wallpapers')
    tema = {k: ajustes.get('theme', {}).get(k, v) for k, v in INICIALES['theme'].items()}
    if tema['source'] != 'wallpaper':  # Una paleta manual necesita su propio archivo: se vuelve al fondo.
        tema['source'] = 'wallpaper'
    sitios = {w['type']: {k: w[k] for k in ('cx', 'cy', 'output', 'box_width', 'box_height', 'rotation') if k in w}
              for w in ajustes.get('desktop_widgets', {}).get('widget', {}).values()}
    return tema, fondos, sitios


def comprobar_dependencias():
    faltan = [paquete for paquete, esta in (
        ('oxygen-icon-theme', Path('/usr/share/icons/oxygen/base').is_dir()),
        ('fonts-open-sans', 'Open Sans' in subprocess.run(['fc-list', LETRA, 'family'], capture_output=True, text=True).stdout),
    ) if not esta]
    if faltan:
        sys.exit('Faltan paquetes: sudo apt install ' + ' '.join(faltan))


def construir(origen, tema, sitios):
    snap = copy.deepcopy(origen['snapshot'])
    snap.pop('palette', None)
    n = snap['noctalia']
    n['theme'].update(tema)
    n['hooks'] = {'wallpaper_changed': []}
    n['shell'].update(font_family=LETRA, corner_radius_scale=1.0)
    n['shell']['panel']['transparency_mode'] = 'solid'
    n['shell']['style'].update(glass_panel_opacity=0.96, glass_card_opacity_min=0.85, glass_card_opacity_max=0.92,
                               glass_neutral=0.0, glass_sheen=0.55, glass_rim=0.55, glass_gloss=0.80,
                               radius_sm=4.0, radius_md=8.0, radius_lg=11.0, radius_xl=float(RADIO))
    n['dock'].update(enabled=False, reserve_space=False)  # Las aplicaciones viven en la consola.
    esquinas = ('radius', 'radius_top_left', 'radius_top_right', 'radius_bottom_left', 'radius_bottom_right')
    for barra in n['bar'].values():
        barra.update(copy.deepcopy(BARRA))
        barra.update(position='bottom', thickness=60, scale=1.1, margin_ends=40, margin_edge=10, margin_opposite_edge=0, padding=10,
                     background_opacity=1.0, compositor_blur=False, shadow=True, contact_shadow=False, capsule=False,
                     capsule_thickness=0.74, widget_spacing=10, font_weight=600, font_scale=1.0, color='on_surface',
                     icon_color='on_surface', border='outline_variant', border_width=1.0, concave_edge_corners=False,
                     reserve_space=True, **{e: 30 for e in esquinas})
    n['bar']['lateral'] = {**copy.deepcopy(n['bar']['principal']), **copy.deepcopy(LATERAL), 'position': 'left', 'thickness': 48,
                           'scale': 1.0, 'margin_ends': 215, **{e: 24 for e in esquinas}}
    n['notification']['background_opacity'] = n['osd']['background_opacity'] = 0.96
    n['lockscreen'].update(blur_intensity=0.6, tint_intensity=0.30)
    ajustar_bloqueo(n['lockscreen_widgets'])
    objetos = [objeto('scoria/y2k:esferas', 198, 142), objeto('scoria/y2k:reproductor', 198, 400),
               objeto('scoria/y2k:clima', 150, 704), objeto('scoria/y2k:lava', 1454, 622), objeto('scoria/y2k:modem', 1262, 694),
               # Onda de música en el hueco entre el clima y el módem; solo se ve cuando suena algo.
               {**objeto('audio_visualizer', 768, 660, bands=48, mirrored=True, centered=False, show_when_idle=False, max_fps=20,
                         color_1='primary', color_2='secondary'), 'box_width': 720.0, 'box_height': 220.0}]
    for o in objetos:
        o.update(sitios.get(o['type'], {}))
    claves = [f'desktop-widget-{i:016x}' for i in range(1, len(objetos) + 1)]
    n['desktop_widgets'].update(enabled=True, widget_order=claves, widget=dict(zip(claves, objetos)))

    a, gtk = snap['files'], '.config/niri-session/gtk-{}.0/'
    for v in (3, 4):
        ini = a[gtk.format(v) + 'settings.ini']
        ini = re.sub(r'gtk-icon-theme-name\s*=.*', f'gtk-icon-theme-name = {ICONOS}', ini)
        ini = re.sub(r'gtk-cursor-theme-name\s*=.*', f'gtk-cursor-theme-name = {CURSOR}', ini)
        ini = cambiar(ini, 'prefer-dark-theme=true', 'prefer-dark-theme=false')
        ini = cambiar(ini, 'gtk-theme-name=adw-gtk3-dark', 'gtk-theme-name=adw-gtk3')
        ini = cambiar(ini, 'gtk-decoration-layout = :', 'gtk-decoration-layout = :maximize,close')
        ini = ini.replace("button-layout = ':'", "button-layout = ':maximize,close'")
        a[gtk.format(v) + 'settings.ini'] = cambiar(ini, 'Inter Variable 10', f'{LETRA} 10')
        css = cambiar(a[gtk.format(v) + 'gtk.css'], 'alpha(@rg_base, 0.55)', '@rg_base')
        a[gtk.format(v) + 'gtk.css'] = css.rstrip() + '\n' + CSS % SELECTORES[v]

    # La barra izquierda deja 77 columnas a media pantalla: las tarjetas ocupaban 79 y sus bordes saltaban de línea.
    ficha = '.config/niri-session/fastfetch/config.jsonc'
    a[ficha] = cambiar(a[ficha], '"right": 4', '"right": 1')
    a[ficha] = cambiar(a[ficha], 'Liquid Glass · estilo Tahoe', 'Y2K · consola de cromo'.ljust(27))

    niri = '.config/niri/'
    v = cambiar(a[niri + 'ricing-windows.kdl'], '// macOS Tahoe: esquinas amplias, sin borde ni anillo de foco, cursor estilo Mac.',
                '// Tema Y2K: derivado de Liquid Glass con esquinas medias y filo de cromo (ricing-shadow.kdl).')
    v = cambiar(v, '    border { off; }\n', '')
    v = cambiar(v, 'geometry-corner-radius 20', f'geometry-corner-radius {RADIO}')
    v = cambiar(v, 'phinger-cursors-light', CURSOR)
    v = re.sub(r'\n    backdrop-color "[^"]*"', '', v)  # Sin color fijo.
    # Aquí los widgets no llevan tarjeta: el grano y la saturación del cristal se veían como un recuadro detrás de cada uno.
    v = cambiar(v, '^noctalia-(dock|desktop-widget-)', '^noctalia-dock')
    a[niri + 'ricing-windows.kdl'] = cambiar(v, 'opacity 0.80', 'opacity 0.96')
    preset = (animacion['LIBRARY'] / 'iris.kdl').read_text().replace('duration-ms 420', 'duration-ms 240')
    a[niri + 'nirimation.kdl'] = animacion['merge'](a[niri + 'nirimation.kdl'], preset, 'iris')

    sesion = '.config/niri-session/'
    a[sesion + 'noctalia/templates/ricing-shadow.kdl'] = BORDE
    a[sesion + 'noctalia/templates/ricing-fuzzel.ini'] = FUZZEL
    f = cambiar(a[sesion + 'fuzzel/fuzzel-base.ini'], 'Inter Variable', LETRA)
    f = cambiar(f, 'icon-theme=WhiteSur-dark', 'icon-theme=oxygen')
    a[sesion + 'fuzzel/fuzzel-base.ini'] = cambiar(f, 'radius=20', f'radius={RADIO}')
    a[sesion + 'alacritty/ricing-window.toml'] = cambiar(a[sesion + 'alacritty/ricing-window.toml'], 'opacity = 0.55', 'opacity = 1.0')
    # Pantalla oscura también en modo claro: la variante oscura de la misma paleta.
    # Alacritty 0.13 exige `import` en la raíz, antes de las tablas ([general] es de la 0.14).
    a[sesion + 'alacritty/ricing-window.toml'] = cambiar(
        a[sesion + 'alacritty/ricing-window.toml'], '[window]\n',
        f'import = ["{Path.home()}/{sesion}alacritty/themes/ricing-pantalla.toml"]\n\n[window]\n')
    return snap


def rellenar(plantilla, fondo, tema):
    '''Primera versión de un archivo generado; después lo mantiene Noctalia.'''
    with tempfile.TemporaryDirectory(prefix='y2k-plantilla-') as tmp:
        Path(tmp, 'e').write_text(plantilla)
        subprocess.run([str(NOCTALIA), 'theme', fondo, '--scheme', tema['wallpaper_scheme'], '--default-mode', tema['mode'],
                        '-r', f'{tmp}/e:{tmp}/s'], check=True, capture_output=True, env=ENTORNO)
        return Path(tmp, 's').read_text()


def main():
    comprobar_dependencias()
    with (rp['STATE'].parent / 'selector.lock').open('a') as cerrojo:
        try:
            fcntl.flock(cerrojo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit('Cierra el gestor de temas (Super+P) y vuelve a ejecutar.')
        catalogo = rp['load_catalog']()
        perfiles = catalogo['profiles']
        origen = next((p for p in perfiles.values() if p.get('name') == ORIGEN), None)
        if origen is None:
            sys.exit(f'Falta el tema «{ORIGEN}», del que parte este.')
        pid = next((k for k, p in perfiles.items() if p.get('name') == NOMBRE), None)
        tema, disposicion, sitios = retoques(catalogo, pid)
        snap = construir(origen, tema, sitios)
        # El catálogo se guarda al final: si algo falla antes, el tema sigue como estaba.
        instalar_fuentes()
        instalar_cursor()
        if not (disposicion and disposicion.get('default')):
            with tempfile.TemporaryDirectory(prefix='y2k-fondo-') as tmp:
                generar(f'{tmp}/y2k.png')
                disposicion = {'default': rp['store_image'](f'{tmp}/y2k.png')[0], 'monitors': {}}
        fondo = disposicion['default']
        snap['files']['.config/niri/ricing-shadow.kdl'] = rellenar(BORDE, fondo, tema)
        snap['files']['.config/niri-session/fuzzel/ricing-palette.ini'] = rellenar(FUZZEL, fondo, tema)
        plantilla = plantilla_terminal()
        colores_terminal = rellenar(plantilla, fondo, tema)
        instalar_plugin()
        instalar_sonido()
        instalar_plantilla_terminal(plantilla, colores_terminal)
        nuevo = pid is None
        pid = pid or rp['uuid'].uuid4().hex
        # Al actualizar se conservan los campos del perfil que este script no gestiona.
        perfiles[pid] = {**perfiles.get(pid, {}), **sonido_entrada(perfiles.get(pid)), 'name': NOMBRE, 'snapshot': snap, 'wallpaper': fondo, 'wallpapers': disposicion,
                         'icon_source': 'wallpaper', 'wallpaper_pending': True,
                         # Los demás temas no declaran los botones de ventana: se retiran al salir.
                         'al_salir': ['gsettings', 'set', 'org.gnome.desktop.wm.preferences', 'button-layout', ':']}
        rp['circular_icon'](fondo)
        # Colores iniciales de GTK y terminal; después se devuelve el mando al fondo.
        paleta = rp['noctalia_colors'](snap['noctalia'], disposicion)
        rp['save_profile_colors'](catalogo, pid, paleta, {}, mode=tema['mode'])
        perfiles[pid]['snapshot']['noctalia']['theme'].update(tema)
        rp['save_catalog'](catalogo)
        print(('CREADO ' if nuevo else 'ACTUALIZADO ') + NOMBRE + ' ' + pid)
        if pid == catalogo['active']:
            print(f'Está activo: aplícalo de nuevo con ricing-profiles --aplicar {NOMBRE}')


if __name__ == '__main__':
    main()
