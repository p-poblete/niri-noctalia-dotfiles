# Tema Petra

Perfil de `ricing-profiles` para usar con el asistente P.E.T.R.A. (`~/Proyectos/Personales/Petra`).

- Paleta 60-30-10: azul noche `#0F172A`, plata `#CBD5E1`, violeta `#8B5CF6` (solo detalle).
- Fondo HUD generado (`generar_fondo.py`), JetBrains Mono en Noctalia, Inter en GTK,
  iconos Papirus-Dark, cursor Bibata-Modern-Ice, dock abajo autoocultable, esquinas 10 px.
- Widgets: hora y fecha, analógico con segundos, red, música, clima, visualizador en el núcleo del
  fondo y plugin `plugin/` (scoria/petra-hud): estado de Petra con orbe animado y cuota de Groq
  (`$XDG_RUNTIME_DIR/petra-estado.json` y `petra-groq.json`), agenda de avisos, sistema
  (CPU/RAM/GPU con etiqueta y temperatura), batería y tareas de Obsidian.
- Animación de ventanas «holograma» (`home/.local/share/nirimation/presets/holograma.kdl`):
  barrido violeta con retícula al abrir y borrado hacia arriba al cerrar. `crear_perfil.py` la
  fusiona en el `nirimation.kdl` de Base (resto de movimientos iguales). Probar otra: `animacion NOMBRE`.
- Sonido de arranque (`generar_sonido.py`) al aplicar el tema: clave `sound` del catálogo.

## Uso

- Manual: Super+P, o `ricing-profiles --aplicar Petra` (`--activo` muestra el actual).
- Automático: `alternar_petra.sh` / `escuchar_petra.sh` llaman a `ricing-petra-tema entrar`
  al encender y `salir` al apagar; vuelve al tema anterior solo si Petra sigue activo.
  Si el gestor Super+P está abierto, el cambio automático se omite (aviso).

## Regenerar

    cp -r plugin ~/.config/noctalia/plugins/petra-hud   # tras cambiar el plugin
    python3 crear_perfil.py                              # rehace el perfil (Base + ajustes)
    ricing-profiles --aplicar Petra                     # si está activo, para verlo
