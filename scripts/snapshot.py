#!/usr/bin/env python3
"""Export only the reviewed ricing files; never copy entire app profiles."""
import argparse
import json
import re
import shutil
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FILES = [
    '.local/bin/ricing-radial',
    '.local/bin/ricing-radial-action',
    '.config/niri/ricing-radial.kdl',
    '.config/niri-session/kando/config.json',
    '.config/niri-session/kando/menus.json',
    '.local/share/applications/menu.kando.Kando.desktop',

    '.local/bin/dibujo',

    # Carpetas del color de acento.
    '.local/bin/ricing-carpetas',
    # Gancho de Noctalia al cambiar de fondo.
    '.local/bin/ricing-adaptar-fondo',
    *[f'.config/systemd/user/ricing-carpetas.{s}' for s in ('path', 'service')],
    '.config/bash/ricing-drawing.bash',

    # Tema activo: terminal, fastfetch y prompt propios del tema; dibujos generados.
    '.config/niri-session/alacritty/ricing-window.toml',
    '.config/niri-session/fastfetch/config.jsonc',
    '.config/niri-session/bash/prompt.sh',
    '.local/share/ricing-profiles/art/liquid-glass-gota.py',
    '.local/share/ricing-profiles/art/liquid-glass-revolver.py',

    # Selector de animaciones: efecto activo, comando y preset propio «macos».
    '.config/niri/nirimation.kdl',
    '.local/bin/animacion',
    '.local/share/nirimation/presets/macos.kdl',
    '.local/share/nirimation/presets/crt.kdl',

    '.config/micro/settings.json',
    '.config/bash/ricing-editor.bash',

    '.config/bash/ricing-search.bash',
    '.local/share/ricing-terminal/file-preview.py',

    ".config/bash/ricing-navigation.bash",
    ".config/bash/ricing-files.bash",
    ".config/fontconfig/conf.d/60-ricing-symbols.conf",
    '.config/niri-session/fontconfig/fonts.conf',
    '.local/bin/ricing-vista-previa',
    '.config/niri-session/noctalia/ricing-material.toml',
    '.config/niri-session/noctalia/templates/ricing-material.css',
    '.config/niri-session/gtk-3.0/ricing-material.css',
    '.config/niri-session/gtk-4.0/ricing-material.css',
    '.config/niri-session/gtk-4.0/portal-modern.css',
    '.config/niri-session/noctalia/ricing-xed.toml',
    '.config/niri-session/noctalia/templates/ricing-xed.xml',
    '.local/share/gtksourceview-4/styles/ricing.xml',
    '.local/share/ricing/vista-previa/ui/main.js',
    '.local/share/xviewer/plugins/ricing-cristal/ricing-cristal.plugin',
    '.local/share/xviewer/plugins/ricing-cristal/ricing_cristal.py',
    '.local/share/dbus-1/services/org.nemo.Preview.service',
    '.local/bin/ricing-elegir-archivo',
    '.local/share/dbus-1/services/org.freedesktop.FileManager1.service',
    ".config/bash/ricing-suggestions.bash",
    ".config/bash/ricing-history.bash",
    ".config/bash/ricing-prompt.bash",
    *[f'.local/share/ricing-profiles/templates/{name}' for name in ('gtk3.css', 'gtk4.css', 'alacritty.toml')],
    '.config/niri-session/noctalia/palettes/ricing-liquid-glass.json',
    '.config/niri-session/noctalia/paletas-por-fondo.json',
    '.config/niri-session/noctalia/palettes/ricing-oleo.json',
    '.config/niri-session/noctalia/palettes/ricing-tahoe.json',
    '.local/share/ricing-profiles/carousel.py',
    *[f'.config/niri/{name}' for name in ('config.kdl', 'noctalia.kdl', 'ricing-windows.kdl', 'ricing-shadow.kdl', 'ricing-fuzzel.kdl', 'dconf-profile')],
    *[f'.local/bin/{name}' for name in ('alacritty', 'ricing-fuzzel', 'ricing-profiles', 'niri-session-environment', 'niri-gtk-theme-sync', 'niri-alacritty-theme-sync')],
    *[f'.config/niri-session/noctalia/{name}' for name in ('niri.kdl', 'style.css', 'ricing-fuzzel.toml', 'ricing-shadow.toml', 'brave-theme.toml', 'adaptive-icons.toml', 'templates/ricing-fuzzel.ini', 'templates/ricing-shadow.kdl')],
    '.config/niri-session/alacritty/alacritty.toml',
    '.config/niri-session/alacritty/themes/noctalia.toml',
    '.config/niri-session/fuzzel/fuzzel-base.ini',
    '.config/niri-session/fuzzel/ricing-palette.ini',
    *[f'.config/niri-session/gtk-{v}.0/{name}' for v in (3, 4) for name in ('settings.ini', 'gtk.css', 'noctalia.css')],
    *[f'.config/systemd/user/{name}' for name in ('niri-gtk-theme-sync.service', 'niri-alacritty-theme-sync.service', 'niri.service.d/gtk-theme.conf', 'niri.service.d/session-isolation.conf')],
    '.local/share/ricing-fuzzel/backdrop.c',
    *[f'.local/share/noctalia-icon-sync/{name}' for name in ('build-liquid-clear.py', 'glass_material.py', 'activate-liquid-clear.sh', 'DISABLED')],
    *[f'.local/share/ricing-apps/{name}' for name in ('build-brave-graphite.py', 'build-brave-background.py', 'BRAVE-STATIC')],
]


def clean_state(text, user):
    # Preserve GUI layouts verbatim, remove local identity, media paths and history.
    parsed = tomllib.loads(text)
    sensitive_keys = {'token', 'api_key', 'apikey', 'password', 'secret', 'client_secret',
                      'access_token', 'refresh_token', 'authorization', 'cookie', 'auth_token'}
    def check_keys(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key.lower() in sensitive_keys and child:
                    raise ValueError('Credential-like setting found; review the snapshot allowlist')
                check_keys(child)
        elif isinstance(value, list):
            for child in value:
                check_keys(child)
    check_keys(parsed)
    allowed_roots = {'accessibility', 'backdrop', 'bar', 'desktop_widgets', 'dock',
                     'lockscreen', 'lockscreen_widgets', 'notification', 'plugin_settings',
                     'plugins', 'shell', 'theme', 'widget'}
    # Split on EVERY table, including array tables, without matching leading newlines.
    sections = re.split(r'(?=^[ \t]*\[)', text, flags=re.M)
    kept = []
    for block in sections:
        header = block.strip().splitlines()[0] if block.strip() else ''
        if header.startswith('['):
            root = header.lstrip('[').split('.')[0].rstrip(']')
            if root not in allowed_roots:
                continue
        if header.startswith(('[location]', '[wallpaper', '[[wallpaper', '[[plugins.source]]')):
            continue
        block = re.sub(rf'^([ \t]*title = )"{re.escape(user)}"$', r'\1"__USER__"', block, flags=re.M)
        block = re.sub(r'^([ \t]*image_path = ).*$', r'\1""', block, flags=re.M)
        if re.search(r'^[ \t]*type = "sticker"$', block, flags=re.M):
            # Third-party stickers are excluded, retained as disabled layout placeholders.
            # Replace any existing «enabled» so the key is never duplicated.
            block = re.sub(r'^[ \t]*enabled = .*\n', '', block, flags=re.M)
            block = re.sub(r'(^[ \t]*type = "sticker"$)', r'\1\n    enabled = false', block, flags=re.M)
        kept.append(block)
    result = ''.join(kept)
    result += '''\n[wallpaper]
directory = "__HOME__/Imágenes"
transition = ["fade"]
transition_on_startup = true
[wallpaper.default]
path = "__HOME__/Imágenes/Brave-Liquid-Graphite.png"
[[plugins.source]]
kind = "git"
location = "https://github.com/noctalia-dev/official-plugins"
name = "official"
[[plugins.source]]
kind = "git"
location = "https://github.com/noctalia-dev/community-plugins"
name = "community"
'''
    tomllib.loads(result)
    return result


def portable(text, home):
    return text.replace(str(home), '__HOME__')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=Path.home())
    args = parser.parse_args()
    home = args.home.resolve()
    payload = REPO / 'home'
    # Only this generated directory is replaced; the live desktop is read-only.
    if payload.exists():
        shutil.rmtree(payload)
    manifest = []
    optional = '.config/niri-session/noctalia/palettes/ricing-manual.json'
    files = [*FILES, *([optional] if (home / optional).is_file() else [])]
    for name in files:
        source = home / name
        text = portable(source.read_text(), home)
        if name.endswith('niri/config.kdl'):
            text = '\n'.join(line for line in text.splitlines() if 'petra' not in line) + '\n'
            text = text.replace('spawn-at-startup "noctalia"', 'spawn-at-startup "__HOME__/.local/bin/noctalia"')
        # Use distribution portals: the original custom portal also depends on a local .so.
        text = '\n'.join(
            line.replace(' XDG_DESKTOP_PORTAL_DIR', '') if line.startswith('dbus-update-activation-environment') else line
            for line in text.splitlines()
            if 'XDG_DESKTOP_PORTAL_DIR' not in line or line.startswith('dbus-update-activation-environment')
        ) + '\n'
        # No accidental dependency on Cinnamon's local session profile when stopping Niri.
        text = text.replace('DCONF_PROFILE=__HOME__/.config/session-profiles/cinnamon', 'DCONF_PROFILE=user')
        text = '\n'.join(line.rstrip() for line in text.splitlines()) + '\n'
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        target.chmod(source.stat().st_mode & 0o777)
        manifest.append(name)
    name = '.local/state/noctalia/settings.toml'
    target = payload / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(portable(clean_state((home / name).read_text(), home.name), home))
    manifest.append(name)
    # Keep the same source for future palette updates, without carrying obsolete templates.
    (payload / '.config/niri-session/noctalia/apply.sh').write_text('''#!/bin/sh
set -eu
case "${1:-apply}" in
  output) printf '%s\\n' "$HOME/.config/niri/noctalia.kdl" ;;
  apply) : ;; # config.kdl already includes noctalia.kdl
  *) exit 2 ;;
esac
''')
    manifest.append('.config/niri-session/noctalia/apply.sh')
    (payload / manifest[-1]).chmod(0o755)
    # systemd can also look under the alternate XDG_CONFIG_HOME of this session.
    for name in list(manifest):
        if name.startswith('.config/systemd/user/'):
            session_name = name.replace('.config/systemd/', '.config/niri-session/systemd/', 1)
            target = payload / session_name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(payload / name, target)
            manifest.append(session_name)
    REPO.joinpath('manifest.json').write_text(json.dumps(sorted(manifest), indent=2) + '\n')
    extras = REPO / 'extras/obsidian'
    vault = home / 'Documentos/Obsidian Vault/.obsidian'
    for name in ('appearance.json', 'snippets/noctalia.css', 'snippets/segundo-cerebro-colores.css'):
        if not (vault / name).is_file():
            continue  # Obsidian extras are optional on other machines.
        target = extras / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((vault / name).read_text())
    # Only visual keys, never VS Code's full settings or account storage.
    (REPO / 'extras/vscode-settings.json').write_text(json.dumps({
        'workbench.colorTheme': 'NoctaliaTheme',
        'editor.fontFamily': "'Ubuntu Sans Mono', monospace",
        'terminal.integrated.fontFamily': 'Ubuntu Sans Mono',
    }, indent=2) + '\n')
    print(f'Exported {len(manifest)} reviewed files into {payload}')


if __name__ == '__main__':
    main()
