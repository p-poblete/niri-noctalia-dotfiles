# Arranque e inicio de sesión

Neutros (#0e0e10, grises), válidos para cualquier tema. El bloqueo sí es por tema y lo guarda `ricing-profiles`.

**Cuidado:** cambia como root la pantalla de acceso (GDM), el arranque (Plymouth) y el initramfs. Pensado para Ubuntu o Mint con GDM y `yaru-theme-gnome-shell`; probado solo en mi equipo. Ten a mano una consola (Ctrl+Alt+F3) para volver atrás.

1. `./construir.sh` genera `build/gdm.gresource` desde el Yaru instalado y `gdm/ricing.css`. Repetir si se actualiza `yaru-theme-gnome-shell`.
2. `pkexec env CURSOR=$HOME/.local/share/icons/phinger-cursors-light "$PWD/instalar.sh" todo` (o `acceso` / `arranque`) y reiniciar.
3. Volver atrás, también desde Ctrl+Alt+F3: `sudo ricing-arranque-volver`.

Volver atrás restaura GDM, Plymouth y el initramfs; si ya había un cursor en `/usr/share/icons/phinger-cursors-light`, también lo recupera; si no lo había, el copiado se queda.
