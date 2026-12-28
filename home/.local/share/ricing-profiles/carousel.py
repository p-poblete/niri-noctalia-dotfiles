"""Carrusel GTK4 efímero; sin servidor, navegador ni sondeo permanente."""
import configparser
import ctypes
import json
import subprocess
import ctypes.util
import os
from pathlib import Path
import time
import threading
import runpy

# Must precede gi/GTK: layer-shell interposes libwayland-client symbols.
# https://github.com/wmww/gtk4-layer-shell/blob/main/linking.md
LAYER_LIBRARY = ctypes.CDLL(
    ctypes.util.find_library('gtk4-layer-shell') or
    '/usr/local/lib/x86_64-linux-gnu/libgtk4-layer-shell.so',
    mode=ctypes.RTLD_GLOBAL,
)
os.environ['GDK_BACKEND'] = 'wayland'

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, GdkPixbuf


def rgba(value):
    value = value.strip().removeprefix('#')
    if len(value) not in (6, 8) or any(c not in '0123456789abcdefABCDEF' for c in value):
        raise ValueError('Color de paleta inválido')
    r, g, b = (int(value[i:i+2], 16) for i in (0, 2, 4))
    alpha = int(value[6:8], 16) / 255 if len(value) == 8 else 1
    return f'rgba({r},{g},{b},{alpha:.3f})'


def focused_monitor():
    """Monitor con el foco en Niri; si no responde, el primero que conozca GTK."""
    monitors = Gdk.Display.get_default().get_monitors()
    try:
        result = subprocess.run(['niri', 'msg', '--json', 'focused-output'], text=True,
                                capture_output=True, timeout=2)
        name = json.loads(result.stdout).get('name') if result.returncode == 0 else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        name = None
    for index in range(monitors.get_n_items()):
        monitor = monitors.get_item(index)
        if name and monitor.get_connector() == name:
            return monitor
    return monitors.get_item(0)


def layer_window(window, monitor=None):
    """Puente a la biblioteca instalada; no necesita typelib adicional."""
    library = LAYER_LIBRARY
    library.gtk_layer_is_supported.restype = ctypes.c_int
    if not library.gtk_layer_is_supported():
        raise RuntimeError('No se pudo acceder al protocolo layer-shell del compositor Wayland')
    capsule_pointer = ctypes.pythonapi.PyCapsule_GetPointer
    capsule_pointer.argtypes = [ctypes.py_object, ctypes.c_char_p]
    capsule_pointer.restype = ctypes.c_void_p
    pointer = capsule_pointer(window.__gpointer__, None)
    for name, arguments in [
        ('gtk_layer_init_for_window', [ctypes.c_void_p]),
        ('gtk_layer_set_namespace', [ctypes.c_void_p, ctypes.c_char_p]),
        ('gtk_layer_set_layer', [ctypes.c_void_p, ctypes.c_int]),
        ('gtk_layer_set_keyboard_mode', [ctypes.c_void_p, ctypes.c_int]),
        ('gtk_layer_set_anchor', [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]),
        ('gtk_layer_set_exclusive_zone', [ctypes.c_void_p, ctypes.c_int]),
        ('gtk_layer_set_monitor', [ctypes.c_void_p, ctypes.c_void_p]),
    ]:
        function = getattr(library, name)
        function.argtypes = arguments
        function.restype = None
    library.gtk_layer_init_for_window(pointer)
    # Reutiliza la regla de blur de Fuzzel, sin editar Niri.
    library.gtk_layer_set_namespace(pointer, b'ricing-fuzzel-backdrop')
    library.gtk_layer_set_layer(pointer, 3)  # overlay
    library.gtk_layer_set_keyboard_mode(pointer, 1)  # exclusive
    library.gtk_layer_set_exclusive_zone(pointer, -1)
    for edge in range(4):
        library.gtk_layer_set_anchor(pointer, edge, True)
    if monitor is not None:
        # Abre en la pantalla con el foco, la misma cuyo tamaño se usa para el diseño.
        library.gtk_layer_set_monitor(pointer, capsule_pointer(monitor.__gpointer__, None))
    return library


CARD_WIDTH, CARD_SPACING, AVATAR_SIZE = 176, 14, 104


def theme_font(home):
    """Familia tipográfica del tema activo (gtk-font-name), para que el gestor la siga."""
    settings = configparser.ConfigParser(interpolation=None)
    try:
        settings.read(home / '.config/niri-session/gtk-4.0/settings.ini')
        value = settings.get('Settings', 'gtk-font-name', fallback='Ubuntu Sans 11').strip()
    except (configparser.Error, OSError):
        return 'Ubuntu Sans'
    family = value.rsplit(' ', 1)[0] if value.rsplit(' ', 1)[-1].replace('.', '').isdigit() else value
    return family.replace('"', '') or 'Ubuntu Sans'


def keycap(text):
    label = Gtk.Label(label=text)
    label.add_css_class('kbd')
    label.set_valign(Gtk.Align.CENTER)
    return label


def icon_button(icon, text):
    button = Gtk.Button()
    face = Gtk.Box(spacing=6)
    face.append(Gtk.Image.new_from_icon_name(icon))
    face.append(Gtk.Label(label=text))
    button.set_child(face)
    return button


def hide_when_empty(label, container=None):
    """Una línea de estado vacía no debe reservar espacio."""
    target = container or label
    update = lambda *_: target.set_visible(bool(label.get_text()))
    label.connect('notify::label', update)
    update()


def setting_row(icon, text, callback, destructive=False, chevron=True):
    button = Gtk.Button()
    face = Gtk.Box(spacing=12)
    image = Gtk.Image.new_from_icon_name(icon)
    image.add_css_class('profile-row-icon')
    face.append(image)
    face.append(Gtk.Label(label=text, xalign=0, hexpand=True))
    if chevron:
        arrow = Gtk.Image.new_from_icon_name('go-next-symbolic')
        arrow.add_css_class('profile-row-chevron')
        face.append(arrow)
    button.set_child(face)
    if destructive:
        button.add_css_class('destructive')
    button.connect('clicked', lambda *_: callback())
    return button


def group(*rows):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.add_css_class('profile-group')
    for index, row in enumerate(rows):
        if index:
            box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        box.append(row)
    return box


def section(text):
    label = Gtk.Label(label=text.upper(), xalign=0)
    label.add_css_class('profile-section')
    return label


def action_bar(*buttons, note=None):
    bar = Gtk.Box(spacing=10)
    bar.set_margin_top(4)
    if note is not None:
        note.set_hexpand(True)
        bar.append(note)
    else:
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)
    for button in buttons:
        bar.append(button)
    return bar


def label_for(widget, text):
    """Nombre para lectores de pantalla en botones que solo muestran un icono."""
    widget.update_property([Gtk.AccessibleProperty.LABEL], [text])


class Carousel:
    def __init__(self, backend, application, use_layer=True):
        self.backend = backend
        self.catalog = backend['load_catalog']()
        self.ids = list(self.catalog['profiles'])
        self.index = self.ids.index(self.catalog['active'])
        self.animation = None
        self.editing = None
        self.file_page = None
        self.edit_page = None
        self.cards, self.names, self.images, self.indicators = [], [], [], []
        self.busy = False
        self.on_idle = lambda: None
        self.window = Gtk.ApplicationWindow(application=application, title='Perfiles de escritorio')
        self.window.set_decorated(False)
        self.window.add_css_class('profile-backdrop')
        self.monitor = focused_monitor() if Gdk.Display.get_default() else None
        if use_layer:
            self.layer = layer_window(self.window, self.monitor)
        self.install_style()
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.set_valign(Gtk.Align.CENTER)
        outer.set_halign(Gtk.Align.CENTER)
        self.window.set_child(outer)
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.panel.add_css_class('profile-panel')
        self.pages = Gtk.Stack()
        self.pages.set_hhomogeneous(False)
        self.pages.set_vhomogeneous(False)
        outer.append(self.pages)
        self.pages.add_named(self.panel, 'carousel')
        header = Gtk.Box(spacing=8)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        titles.set_hexpand(True)
        title = Gtk.Label(label='Temas de escritorio', xalign=0)
        title.add_css_class('profile-title')
        titles.append(title)
        self.subtitle = Gtk.Label(xalign=0)
        self.subtitle.add_css_class('profile-subtitle')
        titles.append(self.subtitle)
        header.append(titles)
        create = icon_button('list-add-symbolic', 'Nuevo tema')
        create.set_valign(Gtk.Align.CENTER)
        create.connect('clicked', lambda *_: self.open_editor(None))
        header.append(create)
        close = Gtk.Button.new_from_icon_name('window-close-symbolic')
        close.add_css_class('circular')
        close.add_css_class('flat')
        close.set_valign(Gtk.Align.CENTER)
        close.set_tooltip_text('Cerrar · Esc')
        label_for(close, 'Cerrar')
        close.connect('clicked', lambda *_: self.window.close())
        header.append(close)
        self.panel.append(header)
        self.recovery = self.recovery_banner()
        if self.recovery is not None:
            self.panel.append(self.recovery)
        nav = Gtk.Box(spacing=12)
        self.left = Gtk.Button.new_from_icon_name('go-previous-symbolic')
        self.left.set_tooltip_text('Tema anterior · ←')
        label_for(self.left, 'Tema anterior')
        self.left.set_valign(Gtk.Align.CENTER)
        self.left.add_css_class('circular')
        self.left.connect('clicked', lambda *_: self.move(-1))
        nav.append(self.left)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.NEVER)
        available = self.monitor.get_geometry().width if self.monitor else 1024
        self.scroll.set_propagate_natural_width(True)
        self.scroll.set_max_content_width(min(660, max(220, available - 200)))
        self.scroll.set_propagate_natural_height(True)
        self.track = Gtk.Box(spacing=CARD_SPACING)
        self.track.set_margin_top(4)
        self.track.set_margin_bottom(4)
        self.scroll.set_child(self.track)
        nav.append(self.scroll)
        self.right = Gtk.Button.new_from_icon_name('go-next-symbolic')
        self.right.set_tooltip_text('Tema siguiente · →')
        label_for(self.right, 'Tema siguiente')
        self.right.set_valign(Gtk.Align.CENTER)
        self.right.add_css_class('circular')
        self.right.connect('clicked', lambda *_: self.move(1))
        nav.append(self.right)
        self.panel.append(nav)
        for pid in self.ids:
            self.add_card(pid)
        self.apply_button = Gtk.Button(label='Aplicar')
        self.apply_button.add_css_class('suggested')
        self.apply_button.add_css_class('profile-apply')
        self.apply_button.connect('clicked', lambda *_: self.select(self.index))
        self.panel.append(self.apply_button)
        self.status_line = Gtk.Box(spacing=8)
        self.status_line.set_halign(Gtk.Align.CENTER)
        self.spinner = Gtk.Spinner()
        self.spinner.set_visible(False)
        self.status_line.append(self.spinner)
        self.status = Gtk.Label(label='', xalign=0.5, justify=Gtk.Justification.CENTER)
        self.status.set_wrap(True)
        self.status.set_max_width_chars(60)
        self.status.add_css_class('profile-hint')
        self.status_line.append(self.status)
        hide_when_empty(self.status, self.status_line)
        self.panel.append(self.status_line)
        footer = Gtk.Box(spacing=6)
        footer.add_css_class('profile-footer')
        self.position = Gtk.Label(xalign=0)
        self.position.add_css_class('kbd-text')
        self.position.set_hexpand(True)
        footer.append(self.position)
        for keys, action in ((('←', '→'), 'elegir'), (('Enter',), 'aplicar'), (('Esc',), 'cerrar')):
            for name in keys:
                footer.append(keycap(name))
            hint = Gtk.Label(label=action)
            hint.add_css_class('kbd-text')
            hint.set_margin_end(8)
            footer.append(hint)
        self.panel.append(footer)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', self.key_pressed)
        self.window.add_controller(keys)
        self.key_controller = keys
        self.close_handler = self.window.connect('close-request', self.on_close)
        self.update_selection()
        self.scroll.add_tick_callback(self.center_after_layout)

    def install_style(self):
        palette = configparser.ConfigParser(interpolation=None)
        palette.read(self.backend['HOME_DIR'] / '.config/niri-session/fuzzel/ricing-palette.ini')
        colors = palette['colors'] if palette.has_section('colors') else {}
        def hex6(name, default):
            value = colors.get(name, default).strip().removeprefix('#')[:6]
            try:
                rgba('#' + value)
                return value
            except ValueError:
                return default.removeprefix('#')[:6]
        bg = rgba(colors.get('background', '#1b221bd9'))
        text = rgba(colors.get('text', '#f2f3f2ff'))
        accent_hex = hex6('match', '#67e472')
        accent = rgba(accent_hex)
        accent_soft = rgba(accent_hex + '2e')
        accent_ring = rgba(accent_hex + '59')
        r, g, b = (int(accent_hex[i:i+2], 16) / 255 for i in (0, 2, 4))
        light = 0.2126 * r ** 2.2 + 0.7152 * g ** 2.2 + 0.0722 * b ** 2.2 > 0.30
        on_accent = 'rgba(10,14,12,0.92)' if light else '#ffffff'
        font = theme_font(self.backend['HOME_DIR'])
        css = f'''
        window.profile-backdrop {{ background: rgba(0,0,0,0.16); color: {text}; font-family: "{font}"; font-size: 15px; }}
        .profile-panel {{ background: {bg}; border-radius: 24px; padding: 22px 24px 18px; border: 1px solid rgba(255,255,255,0.08);
                          box-shadow: 0 24px 64px rgba(0,0,0,0.32); }}
        .profile-title {{ font-size: 21px; font-weight: 700; }}
        .profile-subtitle {{ font-size: 13px; opacity: 0.62; }}
        .profile-section {{ font-size: 12px; font-weight: 700; opacity: 0.55; margin: 6px 4px 0; }}
        .profile-hint {{ font-size: 13px; opacity: 0.68; }}
        .profile-panel button {{ color: {text}; background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.07);
                                 box-shadow: none; border-radius: 11px; padding: 6px 14px; min-height: 22px; outline-color: transparent;
                                 transition: background-color 120ms ease, border-color 120ms ease, opacity 120ms ease; }}
        .profile-panel button:hover {{ background: rgba(255,255,255,0.12); }}
        .profile-panel button:active {{ background: rgba(255,255,255,0.17); }}
        .profile-panel button:disabled {{ opacity: 0.38; }}
        .profile-panel button.flat {{ background: transparent; border-color: transparent; }}
        .profile-panel button.flat:hover {{ background: rgba(255,255,255,0.09); }}
        .profile-panel button.circular {{ border-radius: 999px; padding: 7px; min-width: 22px; }}
        .profile-panel button.suggested {{ background: {accent}; color: {on_accent}; border-color: transparent; font-weight: 700; }}
        .profile-panel button.suggested:hover {{ filter: brightness(1.08); }}
        .profile-panel button.suggested:disabled {{ background: rgba(255,255,255,0.07); color: {text}; filter: none; opacity: 0.5; }}
        .profile-panel button.profile-apply {{ padding: 9px 14px; border-radius: 13px; font-size: 15px; }}
        .profile-panel button.destructive {{ color: #ff8f85; }}
        .profile-panel button.destructive-fill {{ background: rgba(235,87,77,0.92); color: #ffffff; border-color: transparent; font-weight: 700; }}
        .profile-panel button:focus-visible {{ outline: 2px solid {accent}; outline-offset: 2px; }}
        .profile-panel entry {{ background: rgba(0,0,0,0.24); color: {text}; border: 1px solid rgba(255,255,255,0.10);
                                border-radius: 11px; padding: 4px 12px; min-height: 30px; box-shadow: none; outline: none; }}
        .profile-panel entry > text > placeholder {{ opacity: 0.42; }}
        .profile-panel entry:focus-within {{ border-color: {accent}; box-shadow: 0 0 0 3px {accent_soft}; }}
        .profile-panel entry.error {{ border-color: #ff8f85; box-shadow: 0 0 0 3px rgba(255,143,133,0.18); }}
        .profile-panel entry.hex {{ font-family: "Ubuntu Sans Mono", monospace; font-size: 14px; min-width: 92px;
                                    min-height: 26px; padding: 2px 10px; }}
        .profile-files {{ background: rgba(0,0,0,0.16); border: 1px solid rgba(255,255,255,0.06); border-radius: 14px; padding: 6px; }}
        .profile-panel list row:hover {{ background: rgba(255,255,255,0.06); }}
        .profile-placeholder {{ opacity: 0.35; }}
        .profile-panel .profile-group {{ background: rgba(255,255,255,0.045); border: 1px solid rgba(255,255,255,0.07); border-radius: 15px; }}
        .profile-panel .profile-group > button {{ background: transparent; border: none; border-radius: 0; padding: 11px 14px; }}
        .profile-panel .profile-group > button:first-child {{ border-top-left-radius: 14px; border-top-right-radius: 14px; }}
        .profile-panel .profile-group > button:last-child {{ border-bottom-left-radius: 14px; border-bottom-right-radius: 14px; }}
        .profile-panel .profile-group > button:hover {{ background: rgba(255,255,255,0.07); }}
        .profile-panel .profile-group > separator {{ background: rgba(255,255,255,0.07); min-height: 1px; margin: 0 14px; }}
        .profile-row-icon {{ opacity: 0.8; }}
        .profile-row-chevron {{ opacity: 0.4; }}
        .profile-panel .segmented {{ background: rgba(0,0,0,0.24); border-radius: 11px; padding: 3px; }}
        .profile-panel .segmented button {{ background: transparent; border: none; border-radius: 8px; padding: 4px 16px; min-height: 20px; }}
        .profile-panel .segmented button:hover {{ background: rgba(255,255,255,0.07); }}
        .profile-panel .segmented button:checked {{ background: rgba(255,255,255,0.16); font-weight: 700;
                                                    box-shadow: 0 1px 3px rgba(0,0,0,0.28); }}
        .profile-panel .swatch-button {{ padding: 2px; border-radius: 9px; min-height: 0; min-width: 0; background: transparent; border-color: transparent; }}
        .profile-color-row {{ padding: 4px 2px; }}
        .profile-card {{ background: rgba(255,255,255,0.045); border: 2px solid transparent; border-radius: 20px; padding: 10px 12px 14px;
                         transition: border-color 160ms ease, background-color 160ms ease; }}
        .profile-card:hover {{ background: rgba(255,255,255,0.07); }}
        .profile-card.selected {{ border-color: {accent}; background: rgba(255,255,255,0.08); }}
        .profile-avatar-ring {{ border-radius: 999px; padding: 3px; border: 2px solid transparent; }}
        .profile-card.active .profile-avatar-ring {{ border-color: {accent_ring}; }}
        .profile-badge {{ background: {accent_soft}; color: {accent}; border-radius: 999px; padding: 1px 9px; font-size: 11px; font-weight: 700; }}
        .profile-name {{ font-size: 16px; font-weight: 600; }}
        .profile-meta {{ font-size: 12px; opacity: 0.6; }}
        .profile-panel .profile-card button.profile-edit-button {{ background: transparent; border: none; padding: 5px; min-width: 0; min-height: 0;
                                                                  border-radius: 999px; opacity: 0.65; }}
        .profile-panel .profile-card button.profile-edit-button:hover {{ opacity: 1; background: rgba(255,255,255,0.12); }}
        .profile-panel .profile-card button.profile-picture-button {{ padding: 0; background: transparent; border: none; border-radius: 999px; }}
        .kbd {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); border-bottom-width: 2px;
                border-radius: 6px; padding: 0 6px; font-size: 11px; font-weight: 700; }}
        .kbd-text {{ font-size: 12px; opacity: 0.6; }}
        .profile-footer {{ margin-top: 2px; }}
        .profile-recovery {{ background: rgba(255,180,60,0.14); border: 1px solid rgba(255,180,60,0.30); border-radius: 14px; padding: 10px 12px; }}
        .profile-panel list {{ background: transparent; }}
        .profile-panel list row {{ border-radius: 9px; padding: 5px 8px; }}
        .profile-panel list row:selected {{ background: {accent_soft}; color: {text}; }}
        .profile-preview {{ background: rgba(0,0,0,0.18); border-radius: 16px; padding: 16px; }}
        '''
        active_profile = getattr(self, 'catalog', {}).get('profiles', {}).get(
            getattr(self, 'catalog', {}).get('active'), {})
        if active_profile.get('material') == 'liquid-glass':
            css += """
            .profile-panel {
                background-color: rgba(22,25,32,0.54);
                background-image: linear-gradient(155deg, rgba(255,255,255,0.22), rgba(255,255,255,0.055) 48%, rgba(255,255,255,0.11));
                border: 1px solid rgba(255,255,255,0.30);
                border-radius: 28px;
                box-shadow: 0 18px 48px rgba(0,0,0,0.26), inset 0 1px 0 rgba(255,255,255,0.40);
            }
            .profile-card {
                background-color: rgba(255,255,255,0.035);
                background-image: linear-gradient(to bottom, rgba(255,255,255,0.10), rgba(255,255,255,0.01));
                border-radius: 22px;
                box-shadow: inset 0 1px 0 rgba(255,255,255,0.20), 0 6px 18px rgba(0,0,0,0.10);
            }
            .profile-card.selected { background-color: rgba(255,255,255,0.10); }
            .profile-panel button {
                background-color: rgba(255,255,255,0.08);
                background-image: linear-gradient(to bottom, rgba(255,255,255,0.10), rgba(255,255,255,0.01));
                border: 1px solid rgba(255,255,255,0.18);
                border-radius: 999px;
                box-shadow: inset 0 1px 0 rgba(255,255,255,0.18);
            }
            .profile-panel button:hover { background-color: rgba(255,255,255,0.16); }
            .profile-panel button:active { background-color: rgba(255,255,255,0.22); }
            .profile-panel button.flat, .profile-panel .profile-group > button, .profile-panel .segmented button,
            .profile-panel .profile-card button.profile-picture-button,
            .profile-panel .profile-card button.profile-edit-button, .profile-panel .swatch-button {
                background-image: none; box-shadow: none; border-color: transparent; }
            .profile-panel .swatch-button { border-radius: 10px; background-color: transparent; }
            .profile-panel .profile-group > button { border-radius: 0; }
            .profile-panel .segmented button { border-radius: 999px; }
            .profile-panel .segmented { border-radius: 999px; }
            .profile-panel .segmented button:checked { background-color: rgba(255,255,255,0.22); }
            .profile-panel .profile-group { border-radius: 20px; background-color: rgba(255,255,255,0.06); border-color: rgba(255,255,255,0.14); }
            .profile-panel .profile-group > button:first-child { border-top-left-radius: 19px; border-top-right-radius: 19px; }
            .profile-panel .profile-group > button:last-child { border-bottom-left-radius: 19px; border-bottom-right-radius: 19px; }
            .profile-panel entry { border-radius: 999px; background-color: rgba(0,0,0,0.20); border-color: rgba(255,255,255,0.16); }
            .profile-name { font-weight: 500; }
            """
        self.provider = Gtk.CssProvider()
        self.provider.load_from_string(css)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def add_card(self, pid):
        profile = self.catalog['profiles'][pid]
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class('profile-card')
        card.set_valign(Gtk.Align.CENTER)
        card.set_size_request(CARD_WIDTH, -1)
        self.track.append(card)
        tools = Gtk.Box(spacing=6)
        indicator = Gtk.Label(label='Actual')
        indicator.add_css_class('profile-badge')
        indicator.set_valign(Gtk.Align.CENTER)
        badge_slot = Gtk.Box()
        badge_slot.set_hexpand(True)
        badge_slot.append(indicator)
        indicator.set_visible(pid == self.catalog['active'])
        tools.append(badge_slot)
        edit = Gtk.Button.new_from_icon_name('document-edit-symbolic')
        edit.add_css_class('profile-edit-button')
        edit.set_tooltip_text('Editar tema')
        label_for(edit, 'Editar ' + profile['name'])
        edit.connect('clicked', lambda *_: self.open_editor(pid))
        tools.append(edit)
        card.append(tools)
        choose = Gtk.Button()
        choose.add_css_class('profile-picture-button')
        choose.set_halign(Gtk.Align.CENTER)
        ring = Gtk.Box()
        ring.add_css_class('profile-avatar-ring')
        image = Gtk.Image()
        image.set_pixel_size(AVATAR_SIZE)
        self.set_image(image, profile)
        ring.append(image)
        choose.set_child(ring)
        choose.set_tooltip_text('Clic: elegir · Clic otra vez: aplicar')
        label_for(choose, 'Tema ' + profile['name'])
        choose.connect('clicked', lambda *_: self.card_clicked(self.ids.index(pid)))
        card.append(choose)
        name = Gtk.Label(label=profile['name'])
        name.add_css_class('profile-name')
        name.set_ellipsize(Pango.EllipsizeMode.END)
        name.set_max_width_chars(14)
        name.set_tooltip_text(profile['name'])
        name.set_margin_top(4)
        card.append(name)
        card.append(self.palette_preview(profile))
        self.cards.append(card)
        self.names.append(name)
        self.images.append(image)
        self.indicators.append(indicator)

    def palette_preview(self, profile):
        """Muestras de la paleta guardada y el modo, para comparar antes de aplicar."""
        box = Gtk.Box(spacing=4)
        box.set_halign(Gtk.Align.CENTER)
        mode = self.backend['profile_mode'](profile)
        palette = profile.get('snapshot', {}).get('palette', {}).get(mode, {})
        colors = [palette.get(key) for key in ('mSurface', 'mPrimary', 'mSecondary', 'mTertiary', 'mOnSurface')]
        colors = [value for value in colors if value]
        for value in colors:
            swatch = Gtk.DrawingArea()
            swatch.set_content_width(14)
            swatch.set_content_height(14)
            def draw(area, context, width, height, value=value):
                color = Gdk.RGBA()
                if color.parse(value):
                    context.arc(width / 2, height / 2, min(width, height) / 2 - 0.5, 0, 6.2832)
                    context.set_source_rgba(color.red, color.green, color.blue, 1)
                    context.fill_preserve()
                    context.set_source_rgba(1, 1, 1, 0.28)
                    context.set_line_width(1)
                    context.stroke()
            swatch.set_draw_func(draw)
            box.append(swatch)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        outer.append(box)
        meta = Gtk.Label(label=('Modo claro' if mode == 'light' else 'Modo oscuro'))
        meta.add_css_class('profile-meta')
        outer.append(meta)
        return outer

    def recovery_banner(self):
        pending = self.backend.get('pending_transaction', lambda: None)()
        if pending is None:
            return None
        box = Gtk.Box(spacing=10)
        box.add_css_class('profile-recovery')
        text = Gtk.Label(label='Un cambio de tema anterior quedó a medias.', xalign=0, wrap=True)
        text.set_hexpand(True)
        box.append(text)
        if not pending.get('invalid'):
            restore = Gtk.Button(label='Restaurar apariencia previa')
            restore.add_css_class('suggested')
            restore.connect('clicked', lambda *_: self.recover(True))
            box.append(restore)
        discard = Gtk.Button(label='Ignorar')
        discard.add_css_class('flat')
        discard.connect('clicked', lambda *_: self.recover(False))
        box.append(discard)
        return box

    def recover(self, restore):
        if self.busy:
            return
        def job():
            if restore:
                self.backend['restore_transaction'](self.catalog)
            else:
                self.backend['discard_transaction']()
        def done(error):
            if error:
                self.status.set_text(error)
                return
            self.recovery.set_visible(False)
            self.refresh_cards(self.catalog['active'])
            self.status.set_text('Apariencia previa restaurada.' if restore else 'Aviso descartado.')
        self.run_busy('Restaurando…' if restore else 'Descartando…', job, done)

    def card_clicked(self, index):
        if self.busy:
            return
        if index == self.index:
            self.select(index)
            return
        self.index = index
        self.update_selection()
        self.center_selected(True)

    def set_image(self, widget, profile):
        widget.add_css_class('profile-avatar')
        icon = self.backend['profile_icon'](profile)
        if Path(icon).is_absolute():
            try:
                pixels = GdkPixbuf.Pixbuf.new_from_file_at_scale(icon, AVATAR_SIZE * 2, AVATAR_SIZE * 2, True)
                widget.set_from_paintable(Gdk.Texture.new_for_pixbuf(pixels))
            except GLib.Error:
                widget.set_from_icon_name(self.backend['DEFAULT_ICON'])
        else:
            widget.set_from_icon_name(icon)

    def refresh_cards(self, selected=None):
        if self.animation:
            GLib.source_remove(self.animation)
            self.animation = None
        child = self.track.get_first_child()
        while child is not None:
            following = child.get_next_sibling()
            self.track.remove(child)
            child = following
        self.ids = list(self.catalog['profiles'])
        self.cards, self.names, self.images, self.indicators = [], [], [], []
        self.index = self.ids.index(selected) if selected in self.ids else min(self.index, len(self.ids) - 1)
        for pid in self.ids:
            self.add_card(pid)
        self.update_selection()
        self.scroll.add_tick_callback(self.center_after_layout)

    def page(self, width):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        page.add_css_class('profile-panel')
        page.set_size_request(width, -1)
        return page

    def page_header(self, page, title, subtitle=None, back=None):
        header = Gtk.Box(spacing=10)
        if back is not None:
            button = Gtk.Button.new_from_icon_name('go-previous-symbolic')
            button.add_css_class('circular')
            button.add_css_class('flat')
            button.set_valign(Gtk.Align.CENTER)
            button.set_tooltip_text('Volver · Esc')
            label_for(button, 'Volver')
            button.connect('clicked', lambda *_: back())
            header.append(button)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        titles.set_valign(Gtk.Align.CENTER)
        heading = Gtk.Label(label=title, xalign=0)
        heading.add_css_class('profile-title')
        titles.append(heading)
        if subtitle:
            sub = Gtk.Label(label=subtitle, xalign=0, wrap=True, max_width_chars=60)
            sub.add_css_class('profile-subtitle')
            titles.append(sub)
        header.append(titles)
        page.append(header)
        return header

    def open_editor(self, pid):
        if self.edit_page is not None:
            self.pages.remove(self.edit_page)
        self.editing = pid if pid is not None else '__new__'
        creating = pid is None
        self.edit_page = self.page(520)
        if creating:
            self.page_header(self.edit_page, 'Nuevo tema',
                             'Guarda una copia de la apariencia y los fondos actuales.')
        else:
            self.page_header(self.edit_page, 'Editar tema', back=lambda: self.finish_editor(pid))
        identity = Gtk.Box(spacing=14)
        identity.set_margin_top(4)
        if not creating:
            avatar = Gtk.Image()
            avatar.set_pixel_size(56)
            self.set_image(avatar, self.catalog['profiles'][pid])
            identity.append(avatar)
        fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        fields.set_hexpand(True)
        fields.set_valign(Gtk.Align.CENTER)
        caption = Gtk.Label(label='Nombre', xalign=0)
        caption.add_css_class('profile-meta')
        fields.append(caption)
        self.name_entry = Gtk.Entry()
        self.name_entry.set_text('' if creating else self.catalog['profiles'][pid]['name'])
        self.name_entry.set_placeholder_text('Nombre del tema')
        self.name_entry.connect('activate', lambda *_: self.finish_editor(pid))
        fields.append(self.name_entry)
        identity.append(fields)
        self.edit_page.append(identity)
        if not creating:
            self.edit_page.append(section('Apariencia'))
            self.edit_page.append(group(
                setting_row('preferences-desktop-wallpaper-symbolic', 'Fondo de pantalla',
                            lambda: self.choose_image(pid, 'wallpaper')),
                setting_row('preferences-color-symbolic', 'Colores y modo', lambda: self.open_colors(pid)),
                setting_row('image-x-generic-symbolic', 'Icono personalizado',
                            lambda: self.choose_image(pid, 'custom')),
                setting_row('view-refresh-symbolic', 'Usar el fondo como icono',
                            lambda: self.reset_icon(pid), chevron=False)))
            self.edit_page.append(section('Tema'))
            rows = []
            if pid == self.catalog['active']:
                rows.append(setting_row('document-save-symbolic', 'Guardar apariencia actual en este tema',
                                        lambda: self.capture_current(pid), chevron=False))
            rows.append(setting_row('edit-copy-symbolic', 'Duplicar tema',
                                    lambda: self.duplicate_theme(pid), chevron=False))
            confirmation = Gtk.Box(spacing=10)
            confirmation.add_css_class('profile-recovery')
            confirmation.set_visible(False)
            question = Gtk.Label(label='¿Eliminar este tema? Se guarda en la papelera 30 días.',
                                 xalign=0, wrap=True, hexpand=True)
            confirmation.append(question)
            cancel_delete = Gtk.Button(label='Conservar')
            cancel_delete.add_css_class('flat')
            cancel_delete.connect('clicked', lambda *_: confirmation.set_visible(False))
            confirm = Gtk.Button(label='Eliminar')
            confirm.add_css_class('destructive-fill')
            confirm.connect('clicked', lambda *_: self.delete_theme(pid))
            confirmation.append(cancel_delete)
            confirmation.append(confirm)
            remove = setting_row('user-trash-symbolic', 'Eliminar tema…',
                                 lambda: confirmation.set_visible(True), destructive=True, chevron=False)
            if pid == self.catalog['active']:
                remove.set_sensitive(False)
                remove.set_tooltip_text('Aplica otro tema antes de eliminar el actual')
            rows.append(remove)
            self.edit_page.append(group(*rows))
            self.edit_page.append(confirmation)
        self.edit_status = Gtk.Label(label='', xalign=0)
        self.edit_status.set_wrap(True)
        self.edit_status.set_max_width_chars(60)
        self.edit_status.add_css_class('profile-hint')
        hide_when_empty(self.edit_status)
        self.edit_page.append(self.edit_status)
        save = Gtk.Button(label='Crear tema' if creating else 'Listo')
        save.add_css_class('suggested')
        save.connect('clicked', lambda *_: self.finish_editor(pid))
        if creating:
            cancel = Gtk.Button(label='Cancelar')
            cancel.add_css_class('flat')
            cancel.connect('clicked', lambda *_: self.close_editor())
            self.edit_page.append(action_bar(cancel, save))
        else:
            note = Gtk.Label(label='Los cambios de apariencia se guardan al momento.', xalign=0, wrap=True)
            note.add_css_class('profile-hint')
            self.edit_page.append(action_bar(save, note=note))
        self.pages.add_named(self.edit_page, 'editor')
        self.pages.set_visible_child_name('editor')
        self.name_entry.grab_focus()
        self.name_entry.select_region(0, -1)

    def open_colors(self, pid):
        try:
            palette = self.backend['profile_colors'](self.catalog['profiles'][pid], active=pid == self.catalog['active'])
        except Exception as error:
            self.edit_status.set_text(str(error))
            return
        if getattr(self, 'colors_page', None) is not None:
            self.pages.remove(self.colors_page)
        self.colors_page = self.page(600)
        profile = self.catalog['profiles'][pid]
        self.page_header(self.colors_page, 'Colores', profile['name'] + ' · se aplican al pulsar Aplicar en el carrusel',
                         back=self.close_colors)
        mode_line = Gtk.Box(spacing=10)
        mode_line.set_margin_top(4)
        mode_label = Gtk.Label(label='Modo del tema', xalign=0, hexpand=True)
        mode_line.append(mode_label)
        switch = Gtk.Box()
        switch.add_css_class('segmented')
        self.mode_dark = Gtk.ToggleButton(label='Oscuro')
        self.mode_light = Gtk.ToggleButton(label='Claro')
        self.mode_light.set_group(self.mode_dark)
        (self.mode_light if self.backend['profile_mode'](profile) == 'light' else self.mode_dark).set_active(True)
        switch.append(self.mode_dark)
        switch.append(self.mode_light)
        mode_line.append(switch)
        self.colors_page.append(mode_line)
        self.color_entries = {}
        tabs = Gtk.Stack()
        tabs.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        tabs.set_vhomogeneous(True)
        switcher = Gtk.StackSwitcher(stack=tabs)
        switcher.add_css_class('segmented')
        switcher.set_halign(Gtk.Align.START)
        self.colors_page.append(switcher)
        def row(box, label, value, key, automatic=None):
            line = Gtk.Box(spacing=10)
            line.add_css_class('profile-color-row')
            text = Gtk.Label(label=label, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            line.append(text)
            entry = Gtk.Entry(width_chars=8, max_width_chars=8)
            entry.add_css_class('hex')
            entry.set_text(value)
            entry.automatic = automatic
            if automatic is not None:
                entry.set_placeholder_text('Auto')
                entry.set_tooltip_text('Vacío = automático: sigue la paleta (' + automatic + ')')
            picker = Gtk.Button()
            picker.add_css_class('swatch-button')
            picker.set_valign(Gtk.Align.CENTER)
            picker.set_tooltip_text('Elegir color: ' + label)
            label_for(picker, 'Elegir color: ' + label)
            swatch = Gtk.DrawingArea()
            swatch.set_content_width(34)
            swatch.set_content_height(24)
            def draw_swatch(area, context, width, height):
                color = Gdk.RGBA()
                if color.parse(entry.get_text() or entry.automatic or ''):
                    radius = 6
                    context.new_sub_path()
                    for x, y, start in ((width - radius, radius, -1.5708), (width - radius, height - radius, 0),
                                        (radius, height - radius, 1.5708), (radius, radius, 3.1416)):
                        context.arc(x, y, radius, start, start + 1.5708)
                    context.close_path()
                    context.set_source_rgba(color.red, color.green, color.blue, 0.55 if not entry.get_text() else 1)
                    context.fill_preserve()
                    context.set_source_rgba(1, 1, 1, 0.22)
                    context.set_line_width(1)
                    context.stroke()
            swatch.set_draw_func(draw_swatch)
            picker.set_child(swatch)
            picker.connect('clicked', lambda *_: self.open_color_picker(label, entry))
            def typed(field):
                try:
                    if field.get_text() or field.automatic is None:
                        self.backend['normalize_color'](field.get_text())
                    field.remove_css_class('error')
                    swatch.queue_draw()
                except ValueError:
                    field.add_css_class('error')
            entry.connect('changed', typed)
            line.append(picker)
            line.append(entry)
            if automatic is not None:
                reset = Gtk.Button.new_from_icon_name('edit-undo-symbolic')
                reset.add_css_class('flat')
                reset.add_css_class('circular')
                reset.set_valign(Gtk.Align.CENTER)
                reset.set_tooltip_text('Volver a automático')
                label_for(reset, 'Volver a automático: ' + label)
                reset.connect('clicked', lambda *_: entry.set_text(''))
                line.append(reset)
            box.append(line)
            self.color_entries[key] = entry
        def scrolled(box):
            view = Gtk.ScrolledWindow()
            view.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            view.set_min_content_height(330)
            view.set_max_content_height(330)
            box.set_margin_end(12)
            view.set_child(box)
            return view
        for mode, label in [('dark', 'Paleta oscura'), ('light', 'Paleta clara')]:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            for key, name in self.backend['COLOR_ROLES']:
                row(box, name, palette[mode][key], (mode, key))
            tabs.add_titled(scrolled(box), mode, label)
        bar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        bar_note = Gtk.Label(label='Deja un campo vacío para que siga la paleta automáticamente.',
                             xalign=0, wrap=True)
        bar_note.add_css_class('profile-hint')
        bar_note.set_margin_bottom(6)
        bar_box.append(bar_note)
        settings = profile['snapshot']['noctalia']
        if pid == self.catalog['active'] and not profile.get('colors_pending'):
            settings = self.backend['read_effective_settings']()
        bars = settings.get('bar', {})
        current = next((value for value in bars.values() if isinstance(value, dict)), {})
        mode = settings.get('theme', {}).get('mode', 'dark')
        mode = 'light' if mode == 'light' else 'dark'
        for key, label, role in [('color', 'Texto de barra', 'mOnSurface'),
                                 ('icon_color', 'Iconos de barra', 'mOnSurface'),
                                 ('border', 'Borde de barra', 'mOutline')]:
            value = current.get(key, '')
            token = 'm' + ''.join(part.title() for part in value.split('_')) if value else role
            # Solo un color fijo se muestra escrito; lo demás queda en automático y sigue la paleta.
            row(bar_box, label, value if value.startswith('#') else '', ('bar', key),
                automatic=palette[mode].get(token, palette[mode][role]))
        tabs.add_titled(scrolled(bar_box), 'bar', 'Barra')
        tabs.set_visible_child_name(self.backend['profile_mode'](profile))
        self.colors_page.append(tabs)
        self.colors_status = Gtk.Label(xalign=0, wrap=True, max_width_chars=65)
        self.colors_status.add_css_class('profile-hint')
        hide_when_empty(self.colors_status)
        self.colors_page.append(self.colors_status)
        back = Gtk.Button(label='Descartar')
        back.add_css_class('flat')
        back.connect('clicked', lambda *_: self.close_colors())
        save = Gtk.Button(label='Guardar colores')
        save.add_css_class('suggested')
        save.connect('clicked', lambda *_: self.save_colors(pid))
        self.colors_page.append(action_bar(back, save))
        self.pages.add_named(self.colors_page, 'colors')
        self.pages.set_visible_child_name('colors')

    def open_color_picker(self, label, entry):
        # Stay on the same layer-shell surface: regular dialogs appear behind its overlay.
        color = Gdk.RGBA()
        if not color.parse(entry.get_text() or getattr(entry, 'automatic', None) or ''):
            self.colors_status.set_text('Escribe un color válido #RRGGBB antes de abrir el selector.')
            return
        if getattr(self, 'picker_page', None) is not None:
            self.pages.remove(self.picker_page)
        self.picker_page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.picker_page.add_css_class('profile-panel')
        self.picker_page.set_size_request(600, -1)
        heading = Gtk.Label(label=label, xalign=0)
        heading.add_css_class('profile-title')
        self.picker_page.append(heading)
        chooser = Gtk.ColorChooserWidget()
        chooser.set_use_alpha(False)
        chooser.set_rgba(color)
        chooser.set_property('show-editor', True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(320)
        scroll.set_max_content_height(380)
        scroll.set_propagate_natural_height(True)
        scroll.set_child(chooser)
        self.picker_page.append(scroll)
        actions = Gtk.Box(spacing=10)
        actions.set_halign(Gtk.Align.END)
        cancel = Gtk.Button(label='Cancelar')
        cancel.add_css_class('flat')
        cancel.connect('clicked', lambda *_: self.pages.set_visible_child_name('colors'))
        accept = Gtk.Button(label='Usar este color')
        accept.add_css_class('suggested')
        def choose(*_):
            selected = chooser.get_rgba()
            entry.set_text('#' + ''.join(f'{round(value * 255):02X}' for value in
                                        (selected.red, selected.green, selected.blue)))
            self.pages.set_visible_child_name('colors')
            entry.grab_focus()
        accept.connect('clicked', choose)
        actions.append(cancel)
        actions.append(accept)
        self.picker_page.append(actions)
        self.pages.add_named(self.picker_page, 'color-picker')
        self.pages.set_visible_child_name('color-picker')
        chooser.grab_focus()

    def close_colors(self):
        self.pages.set_visible_child_name('editor')

    def save_colors(self, pid):
        try:
            palette = {mode: {key: self.color_entries[(mode, key)].get_text()
                              for key, _ in self.backend['COLOR_ROLES']}
                       for mode in ('dark', 'light')}
            bars = {key: self.color_entries[('bar', key)].get_text()
                    for key in ('color', 'icon_color', 'border')}
            mode = 'light' if self.mode_light.get_active() else 'dark'
            self.backend['save_profile_colors'](self.catalog, pid, palette, bars, mode)
            self.refresh_cards(self.ids[self.index])
            self.edit_status.set_text('Colores guardados en este tema. Vuelve al carrusel y pulsa Aplicar.')
            self.close_colors()
        except Exception as error:
            self.colors_status.set_text(str(error))

    def finish_editor(self, pid):
        """Un solo cierre coherente: crea el tema o guarda el nombre si cambió."""
        if pid is not None and self.name_entry.get_text().strip() == self.catalog['profiles'][pid]['name']:
            self.close_editor()
        else:
            self.rename(pid)

    def duplicate_theme(self, pid):
        try:
            new = self.backend['duplicate_profile'](self.catalog, pid)
            self.refresh_cards(new)
            self.close_editor()
            self.status.set_text('Tema duplicado como «' + self.catalog['profiles'][new]['name'] + '».')
        except Exception as error:
            self.edit_status.set_text(str(error))

    def close_editor(self):
        self.editing = None
        self.pages.set_visible_child_name('carousel')
        # Las páginas secundarias se rehacen al abrirlas: no dejarlas acumuladas en la pila.
        for attribute in ('picker_page', 'colors_page', 'edit_page'):
            page = getattr(self, attribute, None)
            if page is not None:
                self.pages.remove(page)
                setattr(self, attribute, None)
        self.apply_button.grab_focus()
        self.on_idle()

    def rename(self, pid):
        try:
            name = self.backend['valid_name'](self.name_entry.get_text(), self.catalog, pid)
            if pid is None:
                pid = self.backend['create_profile'](self.catalog, name)
                self.status.set_text('Tema creado con la apariencia actual. Puedes editar su fondo con el lápiz.')
            else:
                profile = self.catalog['profiles'][pid]
                previous = profile['name']
                profile['name'] = name
                try:
                    self.backend['save_catalog'](self.catalog)
                except Exception:
                    profile['name'] = previous
                    raise
                self.status.set_text('Nombre guardado.')
            self.refresh_cards(pid)
            self.close_editor()
        except Exception as error:
            self.edit_status.set_text(str(error))

    def capture_current(self, pid):
        try:
            self.backend['save_current_style'](self.catalog, pid)
            self.set_image(self.images[self.ids.index(pid)], self.catalog['profiles'][pid])
            self.edit_status.set_text('Apariencia y fondos actuales guardados.')
        except Exception as error:
            self.edit_status.set_text(str(error))

    def delete_theme(self, pid):
        try:
            self.backend['delete_profile'](self.catalog, pid)
            self.refresh_cards(self.catalog['active'])
            self.close_editor()
            self.status.set_text('Tema eliminado del gestor. Sus recursos originales se conservan.')
        except Exception as error:
            self.edit_status.set_text(str(error))

    def reset_icon(self, pid):
        try:
            self.backend['use_wallpaper_icon'](self.catalog, pid)
            self.set_image(self.images[self.ids.index(pid)], self.catalog['profiles'][pid])
            self.edit_status.set_text('Icono circular basado en el fondo del tema.')
        except Exception as error:
            self.edit_status.set_text(str(error))

    def choose_image(self, pid, kind='wallpaper'):
        self.file_pid, self.file_kind = pid, kind
        self.selected_file = None
        self.file_page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.file_page.add_css_class('profile-panel')
        self.page_header(self.file_page, 'Fondo de pantalla' if kind == 'wallpaper' else 'Icono personalizado',
                         self.catalog['profiles'][pid]['name'], back=self.close_file_picker)
        paths = Gtk.Box(spacing=8)
        up = Gtk.Button.new_from_icon_name('go-up-symbolic')
        up.add_css_class('circular')
        up.set_tooltip_text('Subir una carpeta')
        up.connect('clicked', lambda *_: self.browse_directory(self.current_directory.parent))
        paths.append(up)
        home = Gtk.Button(label='Inicio')
        home.connect('clicked', lambda *_: self.browse_directory(self.backend['HOME_DIR']))
        paths.append(home)
        self.path_entry = Gtk.Entry()
        self.path_entry.set_hexpand(True)
        self.path_entry.set_placeholder_text('Ruta de carpeta o imagen')
        self.path_entry.connect('activate', lambda *_: self.open_image_path())
        paths.append(self.path_entry)
        self.file_page.append(paths)
        content = Gtk.Box(spacing=16)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        monitor = getattr(self, 'monitor', None)
        geometry = monitor.get_geometry() if monitor else None
        scroll.set_size_request(min(500, geometry.width - 340) if geometry else 460,
                                min(340, geometry.height - 300) if geometry else 320)
        self.files_list = Gtk.ListBox()
        self.files_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.files_list.set_activate_on_single_click(False)
        self.files_list.connect('row-selected', self.file_selected)
        self.files_list.connect('row-activated', self.file_activated)
        scroll.set_child(self.files_list)
        scroll.add_css_class('profile-files')
        content.append(scroll)
        preview = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        preview.add_css_class('profile-preview')
        preview.set_size_request(180, -1)
        preview.set_valign(Gtk.Align.START)
        self.preview_image = Gtk.Image.new_from_icon_name('image-x-generic-symbolic')
        self.preview_image.set_pixel_size(128)
        self.preview_image.add_css_class('profile-placeholder')
        preview.append(self.preview_image)
        self.preview_name = Gtk.Label(label='Selecciona una imagen')
        self.preview_name.add_css_class('profile-hint')
        self.preview_name.set_wrap(True)
        self.preview_name.set_max_width_chars(22)
        preview.append(self.preview_name)
        content.append(preview)
        self.file_page.append(content)
        self.file_status = Gtk.Label(label='', xalign=0)
        self.file_status.set_wrap(True)
        self.file_status.set_max_width_chars(70)
        self.file_status.add_css_class('profile-hint')
        cancel = Gtk.Button(label='Cancelar')
        cancel.add_css_class('flat')
        cancel.connect('clicked', lambda *_: self.close_file_picker())
        self.choose_file_button = Gtk.Button(label='Usar imagen')
        self.choose_file_button.add_css_class('suggested')
        self.choose_file_button.set_sensitive(False)
        self.choose_file_button.connect('clicked', lambda *_: self.image_chosen())
        self.file_page.append(action_bar(cancel, self.choose_file_button, note=self.file_status))
        self.pages.add_named(self.file_page, 'images')
        self.pages.set_visible_child_name('images')
        current = self.catalog['profiles'][pid].get('wallpaper', '')
        folder = Path(current).parent if current and Path(current).is_file() else self.backend['HOME_DIR'] / 'Imágenes'
        if not folder.is_dir() or folder == self.backend['STATE'].parent / 'assets':
            folder = self.backend['HOME_DIR'] / 'Imágenes'
        self.browse_directory(folder if folder.is_dir() else self.backend['HOME_DIR'])
        self.path_entry.grab_focus()

    def browse_directory(self, directory):
        try:
            directory = Path(directory).expanduser().resolve()
            if not directory.is_dir():
                raise ValueError('La ruta no es una carpeta.')
            # Enumerate only this folder, never recursively. No image decoding here.
            entries = sorted((p for p in directory.iterdir() if not p.name.startswith('.') and
                              (p.is_dir() or p.suffix.lower() in self.backend['IMAGE_SUFFIXES'])),
                             key=lambda p: (not p.is_dir(), p.name.casefold()))
            self.current_directory = directory
            self.path_entry.set_text(str(directory))
            self.selected_file = None
            self.choose_file_button.set_sensitive(False)
            child = self.files_list.get_first_child()
            while child is not None:
                following = child.get_next_sibling()
                self.files_list.remove(child)
                child = following
            for path in entries[:1500]:
                item = Gtk.ListBoxRow()
                item.file_path = path
                line = Gtk.Box(spacing=10)
                line.append(Gtk.Image.new_from_icon_name('folder-symbolic' if path.is_dir() else 'image-x-generic-symbolic'))
                label = Gtk.Label(label=path.name, xalign=0)
                label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
                label.set_max_width_chars(48)
                line.append(label)
                item.set_child(line)
                self.files_list.append(item)
            self.preview_image.set_from_icon_name('image-x-generic-symbolic')
            self.preview_image.add_css_class('profile-placeholder')
            self.preview_name.set_text('Selecciona una imagen')
            self.file_status.set_text('Doble clic o Enter abre una carpeta. También puedes pegar una ruta arriba.'
                if len(entries) <= 1500 else 'Se muestran 1500 entradas. Usa la ruta para acceder a las demás.')
        except Exception as error:
            self.file_status.set_text('No se pudo abrir la carpeta: ' + str(error))

    def open_image_path(self):
        text = self.path_entry.get_text().strip()
        local = Gio.File.new_for_uri(text).get_path() if text.startswith('file://') else text
        if local is None:
            self.file_status.set_text('Elige una ruta local.')
            return
        path = Path(local).expanduser()
        if not path.is_absolute():
            path = self.current_directory / path
        if path.is_dir():
            self.browse_directory(path)
        else:
            self.preview_file(path)

    def file_selected(self, listing, row):
        if row is None:
            return
        path = row.file_path
        if path.is_file():
            self.preview_file(path)
        else:
            self.selected_file = None
            self.choose_file_button.set_sensitive(False)

    def file_activated(self, listing, row):
        if row.file_path.is_dir():
            self.browse_directory(row.file_path)
        else:
            self.preview_file(row.file_path)

    def preview_file(self, path):
        try:
            path = Path(path).expanduser().resolve()
            thumbnail = self.backend['circular_icon'](path)
            pixels = GdkPixbuf.Pixbuf.new_from_file_at_scale(thumbnail, 128, 128, True)
            self.preview_image.set_from_paintable(Gdk.Texture.new_for_pixbuf(pixels))
            self.preview_image.remove_css_class('profile-placeholder')
            self.preview_name.set_text(path.name)
            self.selected_file = path
            self.choose_file_button.set_sensitive(True)
            self.file_status.set_text('Imagen lista. Pulsa «Usar imagen».')
        except Exception as error:
            self.selected_file = None
            self.choose_file_button.set_sensitive(False)
            self.file_status.set_text('No se puede leer esta imagen: ' + str(error))

    def close_file_picker(self):
        self.pages.set_visible_child_name('editor')
        if self.file_page is not None:
            self.pages.remove(self.file_page)
            self.file_page = None
        self.name_entry.grab_focus()

    def image_chosen(self):
        if self.selected_file is None:
            self.file_status.set_text('Selecciona una imagen primero.')
            return
        try:
            self.backend['update_image'](self.catalog, self.file_pid, self.selected_file, self.file_kind)
            profile = self.catalog['profiles'][self.file_pid]
            self.set_image(self.images[self.ids.index(self.file_pid)], profile)
            self.edit_status.set_text('Imagen guardada en el tema. Pulsa Aplicar para cambiar el escritorio.'
                                     if self.file_kind == 'wallpaper' else 'Icono guardado.')
            self.close_file_picker()
        except Exception as error:
            self.file_status.set_text('No se pudo guardar la imagen: ' + str(error))

    def move(self, delta):
        index = min(max(self.index + delta, 0), len(self.ids) - 1)
        if index == self.index:
            return
        self.index = index
        self.update_selection()
        self.center_selected(True)

    def update_selection(self):
        for i, card in enumerate(self.cards):
            if i == self.index:
                card.add_css_class('selected')
            else:
                card.remove_css_class('selected')
        for i, pid in enumerate(self.ids):
            active = pid == self.catalog['active']
            self.indicators[i].set_visible(active)
            if active:
                self.cards[i].add_css_class('active')
            else:
                self.cards[i].remove_css_class('active')
        self.left.set_sensitive(self.index > 0)
        self.right.set_sensitive(self.index < len(self.ids) - 1)
        self.position.set_text(f'{self.index + 1} de {len(self.ids)}')
        active = self.catalog['profiles'][self.catalog['active']]['name']
        self.subtitle.set_text('Tema actual: ' + active)
        pid = self.ids[self.index]
        profile = self.catalog['profiles'][pid]
        pending = profile.get('colors_pending') or profile.get('wallpaper_pending')
        if pid == self.catalog['active'] and not pending:
            self.apply_button.set_label('Este es el tema actual')
            self.apply_button.set_sensitive(False)
        else:
            verb = 'Aplicar cambios de «' if pid == self.catalog['active'] else 'Aplicar «'
            self.apply_button.set_label(verb + profile['name'] + '»')
            self.apply_button.set_sensitive(True)

    def center_after_layout(self, widget, clock):
        if self.cards[self.index].get_width() == 0:
            return True
        self.center_selected(False)
        return False

    def center_selected(self, animated=False):
        adjustment = self.scroll.get_hadjustment()
        card_width = self.cards[self.index].get_width()
        center = sum(card.get_width() + CARD_SPACING for card in self.cards[:self.index]) + card_width / 2
        target = max(0, min(center - adjustment.get_page_size() / 2,
                            adjustment.get_upper() - adjustment.get_page_size()))
        if self.animation:
            GLib.source_remove(self.animation)
            self.animation = None
        if not animated or not Gtk.Settings.get_default().get_property('gtk-enable-animations'):
            adjustment.set_value(target)
            return False
        start, began = adjustment.get_value(), time.monotonic()
        def tick():
            fraction = min(1, (time.monotonic() - began) / 0.14)
            adjustment.set_value(start + (target - start) * (1 - (1 - fraction)**3))
            if fraction >= 1:
                self.animation = None
                return False
            return True
        self.animation = GLib.timeout_add(16, tick)
        return False

    def run_busy(self, message, job, done):
        """Ejecuta job fuera del hilo de GTK con la interfaz bloqueada y un indicador visible."""
        self.busy = True
        self.pages.set_sensitive(False)
        self.spinner.set_visible(True)
        self.spinner.start()
        self.status.set_text(message)
        result = {}
        def work():
            error = None
            try:
                result['value'] = job()
            except Exception as exception:
                error = str(exception)
            GLib.idle_add(finished, error)
        def finished(error):
            self.busy = False
            self.spinner.stop()
            self.spinner.set_visible(False)
            self.pages.set_sensitive(True)
            done(error)
            self.on_idle()
            return False
        threading.Thread(target=work, daemon=True).start()

    def select(self, index):
        if self.busy:
            return
        self.index = index
        self.update_selection()
        self.center_selected(True)
        pid = self.ids[index]
        profile = self.catalog['profiles'][pid]
        if pid == self.catalog['active'] and not profile.get('colors_pending') and not profile.get('wallpaper_pending'):
            self.status.set_text('Ya es el tema actual.')
            return
        def done(error):
            if error:
                self.status.set_text(error)
            else:
                self.refresh_cards(pid)
                self.status.set_text('Tema aplicado. Los ajustes funcionales y el bloqueo se conservan.')
        self.run_busy('Aplicando tema…', lambda: self.backend['apply_profile'](self.catalog, pid), done)

    def key_pressed(self, controller, key, code, state):
        if self.busy:
            return True
        if self.file_page is not None:
            if key == Gdk.KEY_Escape:
                self.close_file_picker()
                return True
            return False
        if self.pages.get_visible_child_name() == 'color-picker':
            if key == Gdk.KEY_Escape:
                self.pages.set_visible_child_name('colors')
                return True
            return False
        if self.pages.get_visible_child_name() == 'colors':
            if key == Gdk.KEY_Escape:
                self.close_colors()
                return True
            return False
        if self.editing is not None:
            if key == Gdk.KEY_Escape:
                if self.editing == '__new__':
                    self.close_editor()
                else:
                    self.finish_editor(self.editing)
                return True
            return False
        if key == Gdk.KEY_Escape:
            self.window.close()
        elif key == Gdk.KEY_Right:
            self.move(1)
        elif key == Gdk.KEY_Left:
            self.move(-1)
        elif key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.select(self.index)
        elif key in (Gdk.KEY_Home, Gdk.KEY_End):
            self.move((-1 if key == Gdk.KEY_Home else 1) * len(self.ids))
        elif Gdk.KEY_1 <= key <= Gdk.KEY_9 and key - Gdk.KEY_1 < len(self.ids):
            self.move(key - Gdk.KEY_1 - self.index)
        else:
            return False
        return True

    def on_close(self, *_):
        if self.busy:
            return True
        if self.animation:
            GLib.source_remove(self.animation)
            self.animation = None
        return False



class LiveReload:
    """Event-driven watches, active only for the lifetime of the selector."""
    def __init__(self, application, backend):
        self.application = application
        self.backend = backend
        self.pending = False
        self.source = 0
        self.monitors = []
        self.closed = False
        self.ui_path = backend['HOME_DIR'] / '.local/share/ricing-profiles/carousel.py'
        self.backend_path = backend['HOME_DIR'] / '.local/bin/ricing-profiles'
        self.paths = {self.ui_path, self.backend_path, backend['STATE'],
                      backend['HOME_DIR'] / '.config/niri-session/fuzzel/ricing-palette.ini'}
        # Watch parents: editors and atomic state saves replace the file inode.
        for parent in {path.parent for path in self.paths}:
            monitor = Gio.File.new_for_path(str(parent)).monitor_directory(
                Gio.FileMonitorFlags.WATCH_MOVES, None)
            monitor.connect('changed', self.changed)
            self.monitors.append(monitor)
        application.connect('shutdown', lambda *_: self.close())
        application.carousel.on_idle = self.when_idle

    def changed(self, monitor, file, other_file, event):
        if self.closed:
            return
        for candidate in (file, other_file):
            if candidate is not None and candidate.get_path() is not None:
                if Path(candidate.get_path()) in self.paths:
                    self.pending = True
                    self.schedule()
                    return

    def schedule(self):
        if self.closed:
            return
        if self.source:
            GLib.source_remove(self.source)
        self.source = GLib.timeout_add(300, self.flush)

    def when_idle(self):
        if self.pending:
            self.schedule()

    def flush(self):
        self.source = 0
        view = self.application.carousel
        if self.closed or not self.pending:
            return False
        # Never replace a name draft, file picker or a transaction in progress.
        if view.busy or view.editing is not None or view.file_page is not None:
            return False
        self.pending = False
        try:
            self.reload()
        except Exception as error:
            view.status.set_text('No se pudo actualizar la vista: ' + str(error))
        return False

    def reload(self):
        backend = runpy.run_path(str(self.backend_path))['main'].__globals__
        module = runpy.run_path(str(self.ui_path))
        previous = self.application.carousel
        selected = previous.ids[previous.index]
        message = previous.status.get_text()
        # Build offscreen first so syntax/data errors leave the old UI usable.
        candidate = None
        before_windows = list(self.application.get_windows())
        try:
            candidate = module['Carousel'].__new__(module['Carousel'])
            module['Carousel'].__init__(candidate, backend, self.application, use_layer=False)
        except Exception:
            if candidate is not None and hasattr(candidate, 'provider'):
                Gtk.StyleContext.remove_provider_for_display(Gdk.Display.get_default(), candidate.provider)
            for window in self.application.get_windows():
                if window not in before_windows:
                    window.destroy()
            raise
        staging = candidate.window
        staging.remove_controller(candidate.key_controller)
        staging.disconnect(candidate.close_handler)
        root = staging.get_child()
        staging.set_child(None)
        window = previous.window
        if previous.animation:
            GLib.source_remove(previous.animation)
            previous.animation = None
        window.remove_controller(previous.key_controller)
        window.disconnect(previous.close_handler)
        Gtk.StyleContext.remove_provider_for_display(Gdk.Display.get_default(), previous.provider)
        window.set_child(root)
        candidate.window = window
        window.add_controller(candidate.key_controller)
        candidate.close_handler = window.connect('close-request', candidate.on_close)
        candidate.on_idle = self.when_idle
        candidate.index = candidate.ids.index(selected) if selected in candidate.ids else candidate.index
        candidate.update_selection()
        candidate.status.set_text(message)
        self.application.carousel = candidate
        self.backend = backend
        staging.destroy()
        candidate.apply_button.grab_focus()

    def close(self):
        self.closed = True
        if self.source:
            GLib.source_remove(self.source)
            self.source = 0
        for monitor in self.monitors:
            monitor.cancel()
        self.monitors.clear()


def run(backend):
    Gtk.init()
    if Gdk.Display.get_default() is None:
        raise RuntimeError('No se puede acceder a la pantalla Wayland de la sesión')
    application = Gtk.Application(application_id='org.scoria.RicingProfiles',
                                  flags=Gio.ApplicationFlags.NON_UNIQUE)
    def activate(app):
        try:
            view = Carousel(backend, app)
            app.carousel = view
            app.live_reload = LiveReload(app, backend)
            view.window.present()
        except Exception as error:
            backend['notify']('No se pudo abrir el selector: ' + str(error))
            app.quit()
    application.connect('activate', activate)
    return application.run([])
