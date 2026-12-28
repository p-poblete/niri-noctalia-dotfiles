#!/bin/sh
# Genera build/gdm.gresource desde el tema Yaru instalado + gdm/ricing.css. No necesita permisos.
set -eu
cd "$(dirname "$0")"
origen=/usr/share/gnome-shell/theme/Yaru/gnome-shell-theme.gresource
raiz=/org/gnome/shell/theme
mkdir -p build/src
{
  echo "<gresources><gresource prefix=\"$raiz\">"
  for r in $(gresource list "$origen"); do
    f=${r#"$raiz"/}
    mkdir -p "build/src/$(dirname "$f")"
    gresource extract "$origen" "$r" > "build/src/$f"
    echo "<file>$f</file>"
  done
  echo '</gresource></gresources>'
} > build/gdm.gresource.xml
# Fuera el naranja de Ubuntu: foco y selección en gris neutro.
sed -i -e 's/#ef8661/#8e8e93/g; s/#E95420/#636366/g; s/#e95c2a/#6c6c70/g; s/#d34615/#48484a/g' \
  -e 's/rgba(211, 70, 21,/rgba(99, 99, 102,/g; s/rgba(82, 44, 31,/rgba(60, 60, 62,/g' \
  -e 's/#3d3633/#3a3a3c/g; s/#47403d/#444446/g; s/#393230/#363638/g; s/#433c39/#404042/g; s/#3c3532/#3a3a3c/g' build/src/gdm.css
cat gdm/ricing.css >> build/src/gdm.css
glib-compile-resources --sourcedir=build/src --target=build/gdm.gresource build/gdm.gresource.xml
echo "build/gdm.gresource listo"
