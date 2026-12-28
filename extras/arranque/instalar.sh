#!/bin/sh
# Uso (como root): [CURSOR=/ruta/phinger-cursors-light] instalar.sh arranque|acceso|todo
# Para deshacerlo, también desde una consola (Ctrl+Alt+F3): sudo ricing-arranque-volver
set -eu
aqui=$(cd "$(dirname "$0")" && pwd)
plym=/usr/share/plymouth/themes
gdm=/usr/share/gnome-shell/theme/Ricing
resp=/var/backups/ricing-arranque
[ "$(id -u)" = 0 ] || { echo "Hace falta root (pkexec o sudo)" >&2; exit 1; }

guardar_volver() {
  mkdir -p "$resp"
  [ -e "$resp/plymouth" ] || readlink -f "$plym/default.plymouth" > "$resp/plymouth"
  install -D -m755 "$aqui/volver.sh" /usr/local/sbin/ricing-arranque-volver
}
arranque() {
  guardar_volver
  install -d "$plym/ricing"
  install -m644 "$aqui"/plymouth/* "$plym/ricing/"
  update-alternatives --install "$plym/default.plymouth" default.plymouth "$plym/ricing/ricing.plymouth" 50
  update-alternatives --set default.plymouth "$plym/ricing/ricing.plymouth"
  update-initramfs -u
}
acceso() {
  test -s "$aqui/build/gdm.gresource" || { echo "Ejecuta antes construir.sh" >&2; exit 1; }
  guardar_volver
  install -d "$gdm"
  install -m644 "$aqui/build/gdm.gresource" "$gdm/gnome-shell-theme.gresource"
  install -m644 "$aqui/gdm/96-ricing" /usr/share/gdm/dconf/96-ricing
  if [ -n "${CURSOR:-}" ]; then
    # Guarda una sola vez el cursor que hubiera; volver.sh lo restaura.
    if [ -d /usr/share/icons/phinger-cursors-light ] && [ ! -e "$resp/cursor" ]; then
      cp -a /usr/share/icons/phinger-cursors-light "$resp/cursor"
    fi
    cp -rLT --no-preserve=mode,ownership "$CURSOR" /usr/share/icons/phinger-cursors-light
  fi
  update-alternatives --install /usr/share/gnome-shell/gdm-theme.gresource gdm-theme.gresource \
    "$gdm/gnome-shell-theme.gresource" 5
  update-alternatives --set gdm-theme.gresource "$gdm/gnome-shell-theme.gresource"
}
case "${1:-}" in
  arranque) arranque ;;
  acceso) acceso ;;
  todo) acceso; arranque ;;
  *) sed -n '2,3p' "$0"; exit 1 ;;
esac
