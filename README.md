# Niri + Noctalia · mi escritorio

Mis dotfiles de Niri y Noctalia para Linux Mint 22.3 (Wayland): un escritorio de cristal cuyos colores salen del fondo, con temas que se cambian con un atajo. En español.

![Escritorio con barra, dock y widgets de música, clima, sistema y calendario sobre un fondo de montañas nevadas](docs/captura-escritorio.jpg)

El fondo de la captura no se incluye en el repositorio.

## Qué trae

- **Gestor de temas (Super+P):** un carrusel para crear, editar, guardar y aplicar temas completos. [Cómo funciona](docs/PERFILES.md).
- **Un mismo acabado:** ventanas con esquinas de 20 px, 10 px de separación y desenfoque; GTK, Alacritty y Fuzzel siguen la paleta.
- **Carpetas del color de acento**, que se tiñen al cambiar de fondo.
- **Tema Y2K:** cromo, lava y sonidos propios. [Detalles](extras/y2k/README.md).
- **Extras:** panel de atajos, menú radial, pantalla de arranque y widgets para [Petra](extras/petra/README.md).

## Pruébalo sin riesgo

Mira primero qué cambiaría; no escribe nada:

```sh
git clone https://github.com/p-poblete/niri-noctalia-dotfiles.git
cd niri-noctalia-dotfiles
python3 scripts/install.py
```

Con `--apply` **reemplaza archivos enteros** de tu configuración, con respaldo previo. Antes de usarlo, lee [la guía de instalación y reversión](docs/INSTALACION.md) y [las dependencias](docs/DEPENDENCIAS.md).

## Antes de instalar

- Uso una versión modificada de Noctalia 5.7.0 que no está publicada: con la oficial, parte del acabado de cristal puede no verse igual.
- La instalación está probada en carpetas temporales, no en otra máquina. No se han comprobado allí el aspecto, el bloqueo ni el inicio de sesión.
- Los widgets usan los monitores `eDP-1` y `HDMI-A-1`: [ajústalos a tu equipo](docs/PORTABILIDAD.md).
- Al cerrar Niri, `niri-session-environment` restaura variables pensadas para Cinnamon.
- Las plantillas `adaptive_icons` y `brave_local` están desactivadas y sus archivos de entrada no se incluyen.
- No se incluyen fondos de terceros, cuentas, claves ni plugins descargados.

## Cómo está hecho

Python, shell, KDL, Luau y un auxiliar en C con GTK4. Las pruebas usan siempre un HOME temporal: `python3 -m unittest discover -s tests`.

## Autoría y licencia

Piero Poblete. Lo propio se publica bajo [MIT](LICENSE). La licencia MIT no cubre lo derivado de terceros. Aquí lo principal; el resto (NemoPreview, fzf, plugins y fuente) está en [avisos de terceros](docs/TERCEROS.md):

| Recurso | Origen | Licencia |
| --- | --- | --- |
| `home/.config/niri/config.kdl` | Adaptado de la configuración por defecto de [Niri](https://github.com/niri-wm/niri) | GPL-3.0 |
| Iconos Liquid Clear (se generan, no se redistribuyen) | [Mint-Y](https://github.com/linuxmint/mint-y-icons) | GPL-3+ y CC-BY-SA-4 según su archivo `copyright`, que el generador copia junto a los iconos |
| Colores, CSS y ajustes generados por las plantillas y la interfaz de [Noctalia](https://github.com/noctalia-dev/noctalia) | Noctalia y su paleta | Noctalia: MIT; no consta licencia propia de la paleta |

Ver [referencias consultadas](docs/REFERENCIAS.md).
