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
update-initramfs -u
echo "Hecho. Reinicia para verlo."
