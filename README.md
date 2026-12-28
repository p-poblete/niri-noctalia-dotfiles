# Niri + Noctalia · Liquid Clear

Dotfiles de Niri y Noctalia v5 para quien quiera reproducir este escritorio en Linux Mint 22.3 (Wayland), con un instalador en Python que respalda lo que sustituye. Idioma y teclado: español.

<!-- Captura pendiente: docs/captura-escritorio.png -->

## Funciones principales

- Ventanas: gaps de 12 px, esquinas de 14 px, sin borde, sombra que sigue la paleta.
- Animaciones: apertura 240 ms, cierre 180 ms, desplazamiento con resortes.
- Fuzzel con fondo del escritorio desenfocado mientras está abierto.
- Ubuntu Sans y Ubuntu Sans Mono; cursor Yaru 24.
- Iconos Liquid Clear generados desde Mint-Y, sin recoloreado de aplicaciones en Noctalia.
- Dock a la izquierda con autoocultamiento; se conserva el ajuste manual exportado.
- Bloqueo con disposición manual, reloj vertical y fundido de 650 ms; notificaciones adaptables.
- Tema fijo Liquid Clear Graphite para Brave e integración de paleta con GTK y Alacritty.

## Tecnologías

Niri, Noctalia, Alacritty, Fuzzel, GTK 3/4, unidades de usuario de systemd, Python 3, shell y un auxiliar en C (GTK4 layer shell).

## Requisitos

Instala antes las [dependencias y versiones compatibles](docs/DEPENDENCIAS.md). El instalador no instala paquetes, Niri ni Noctalia. Noctalia debe estar en `~/.local/bin/noctalia`.

## Qué se instala y qué se sobrescribe

`scripts/install.py` copia bajo tu HOME los archivos listados en [`manifest.json`](manifest.json), sustituyendo `__HOME__` y `__USER__`. **Los que ya existan se reemplazan enteros**, sin fusionar:

| Destino | Contenido |
| --- | --- |
| `~/.config/niri/` | Configuración principal de Niri y perfil dconf |
| `~/.config/niri-session/` | Alacritty, Fuzzel, GTK, Noctalia y systemd de la sesión |
| `~/.config/systemd/user/` | Sincronizadores de tema y ajustes de `niri.service` |
| `~/.local/bin/` | Cinco scripts; `alacritty` tiene prioridad sobre el del sistema si `~/.local/bin` va antes en `PATH` |
| `~/.local/share/` | Generadores de iconos, tema de Brave y fondo de Fuzzel |
| `~/.local/state/noctalia/settings.toml` | **Todos tus ajustes de Noctalia** |

Después, `scripts/build-assets.sh` crea o sobrescribe **sin respaldo**: `~/.local/share/icons/Mint-Y-Liquid-Clear-v1`, `~/.local/share/noctalia/brave-theme/`, `~/Imágenes/Brave-Liquid-Graphite.png`, el binario `~/.local/share/ricing-fuzzel/backdrop` y `~/.config/niri-session/fuzzel/fuzzel-combinado.ini`.

## Instalación

```sh
git clone https://github.com/p-poblete/niri-noctalia-dotfiles.git
cd niri-noctalia-dotfiles
```

### 1. Ver qué cambiaría

Sin `--apply` no escribe nada; marca cada archivo como `CREATE` o `REPLACE`.

```sh
python3 scripts/install.py
```

### 2. Probar sin tocar tu HOME

```sh
prueba="$(mktemp -d)"
python3 scripts/install.py --target "$prueba" --apply
niri validate --config "$prueba/.config/niri/config.kdl"
HOME="$prueba" sh scripts/build-assets.sh   # opcional; requiere dependencias y los iconos tardan varios minutos
```

Los archivos instalados así apuntan a la carpeta de prueba: no los copies a tu HOME.

### 3. Copia previa (recomendada)

El instalador ya respalda lo que reemplaza. Para tener además un archivo aparte:

```sh
python3 -c 'import json,os;print("\n".join(p for p in json.load(open("manifest.json")) if os.path.lexists(os.path.expanduser("~/"+p))))' |
  tar -C "$HOME" -czf "$HOME/dotfiles-previos.tar.gz" -T -
```

Si ya tienes alguno de los recursos que genera `build-assets.sh`, cópialo también.

### 4. Aplicar

Hazlo fuera de la sesión Niri, como tu usuario y sin `sudo`:

```sh
python3 scripts/install.py --apply
sh scripts/build-assets.sh
niri validate --config "$HOME/.config/niri/config.kdl"
XDG_CONFIG_HOME="$HOME/.config/niri-session" "$HOME/.local/bin/noctalia" config validate
systemctl --user daemon-reload
```

El respaldo queda en `~/.local/share/ricing-backups/<fecha>-dotfiles-install/`, con un `restore-manifest.json` que indica qué archivos existían y cuáles se crearon.

Inicia Niri mediante su sesión instalada. Noctalia arranca desde `config.kdl`; no ejecutes otra instancia. Los sincronizadores de tema dependen de `niri.service`.

### 5. Revertir

Fuera de Niri. Si aplicaste varias veces, usa el respaldo **más antiguo**, que contiene tu estado original.

```sh
ls "$HOME/.local/share/ricing-backups/"
python3 - "$HOME/.local/share/ricing-backups/<fecha>-dotfiles-install" "$HOME" <<'PY'
import json, shutil, sys
from pathlib import Path
backup, home = map(Path, sys.argv[1:])
for entry in json.loads((backup / 'restore-manifest.json').read_text()):
    target = home / entry['path']
    target.unlink(missing_ok=True)
    if entry['previously_existed']:
        shutil.copy2(backup / entry['path'], target, follow_symlinks=False)
PY
systemctl --user daemon-reload
```

Los recursos generados por `build-assets.sh` no figuran en el manifiesto: bórralos a mano si no los quieres.

## Aplicaciones (manual)

- **Brave:** abre `brave://extensions`, activa modo desarrollador y carga `~/.local/share/noctalia/brave-theme`. Para la nueva pestaña elige `~/Imágenes/Brave-Liquid-Graphite.png` en Personalizar. El tema representa cristal mediante imágenes; no refracta el escritorio.
- **Obsidian:** copia o fusiona `extras/obsidian/appearance.json` y sus snippets en `.obsidian` de tu bóveda. `segundo-cerebro-colores` usa los nombres de carpetas del autor: adáptalos. Las notas no forman parte del repositorio.
- **VS Code:** fusiona `extras/vscode-settings.json`. El tema `NoctaliaTheme` necesita la integración de Noctalia.
- **Paleta:** ejecuta `noctalia msg templates-apply` dentro de la sesión. Plugins y plantillas comunitarias se descargan con Noctalia y requieren red.

## Tests

No hay tests automáticos. Las comprobaciones manuales están en [VALIDACION.md](docs/VALIDACION.md).

## Estructura

```text
home/           Archivos que se instalan bajo el directorio personal
extras/         Apariencia de Obsidian y fragmento de VS Code
scripts/        Exportación, instalación con respaldo y generación de recursos
docs/           Dependencias, diferencias de máquina, validación y referencias
manifest.json   Lista exacta de archivos instalables
```

### Actualizar el respaldo (solo mantenimiento)

`python3 scripts/snapshot.py` **borra y regenera `home/`** dentro del repositorio a partir de una lista explícita de archivos de tu HOME, y reescribe `manifest.json` y `extras/`. Elimina ubicación, historial de fondos, fuentes locales de plugins y rutas de stickers. Revisa `git diff` antes de confirmar.

## Estado y limitaciones

- Instalación probada en directorios temporales; no se ha probado el aspecto visual, la autenticación del bloqueo ni el inicio de sesión en otra máquina.
- Los widgets usan los conectores `eDP-1` y `HDMI-A-1`; revisa [los ajustes por máquina](docs/PORTABILIDAD.md).
- Al cerrar Niri, `niri-session-environment` restaura variables pensadas para Cinnamon.
- Las plantillas `adaptive_icons` y `brave_local` están desactivadas y sus archivos de entrada no se incluyen.

## Autoría y licencia

Piero Poblete. Lo propio se publica bajo [MIT](LICENSE). La licencia MIT no cubre lo derivado de terceros:

| Recurso | Origen | Licencia |
| --- | --- | --- |
| `home/.config/niri/config.kdl` | Adaptado de la configuración por defecto de [Niri](https://github.com/niri-wm/niri) | GPL-3.0 |
| Iconos Liquid Clear (se generan, no se redistribuyen) | [Mint-Y](https://github.com/linuxmint/mint-y-icons) | GPL-3+ y CC-BY-SA-4 según su archivo `copyright`, que el generador copia junto a los iconos |
| Colores, CSS y ajustes generados por las plantillas y la interfaz de [Noctalia](https://github.com/noctalia-dev/noctalia) | Noctalia y su paleta | Noctalia: MIT; no consta licencia propia de la paleta |

Ver [referencias consultadas](docs/REFERENCIAS.md).
