#!/bin/sh
# Restaura Plymouth y GDM como estaban. No depende del repositorio ni de la sesión gráfica.
set -u
[ "$(id -u)" = 0 ] || { echo "Ejecuta con sudo" >&2; exit 1; }
update-alternatives --remove gdm-theme.gresource /usr/share/gnome-shell/theme/Ricing/gnome-shell-theme.gresource
update-alternatives --auto gdm-theme.gresource
rm -f /usr/share/gdm/dconf/96-ricing
if [ -s /var/backups/ricing-arranque/plymouth ]; then
  update-alternatives --set default.plymouth "$(cat /var/backups/ricing-arranque/plymouth)"
fi
update-alternatives --remove default.plymouth /usr/share/plymouth/themes/ricing/ricing.plymouth
if [ -d /var/backups/ricing-arranque/cursor ]; then
  rm -rf /usr/share/icons/phinger-cursors-light
  cp -a /var/backups/ricing-arranque/cursor /usr/share/icons/phinger-cursors-light
fi
update-initramfs -u
echo "Hecho. Reinicia para verlo."
