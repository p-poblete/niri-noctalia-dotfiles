# Tema Y2K

Cromo líquido, metal y gel (1997–2003), derivado del Liquid Glass guardado.

| Palanca | Liquid Glass | Y2K |
|---|---|---|
| Barra y dock | Barra superior y dock | Una sola consola de cromo flotante, abajo |
| Material | Cristal | Metal en ventanas, gel en botones, pantallas oscuras |
| Forma | R 20 | R 14 |
| Voz | Inter | Open Sans; Michroma en relojes |
| Iconos y cursor | WhiteSur | `Oxygen-Ricing-a/b` (los genera `ricing-carpetas`) y `oxy-chrome` |

**Color:** nada fijo. Todo sale de la paleta de Noctalia; blanco y negro solo como luz y sombra. Excepciones: el fondo y el cursor.

- Crear o actualizar: `python3 extras/y2k/crear_perfil.py` con Super+P cerrado; después `ricing-profiles --aplicar Y2K`.
  Actualizar es seguro: conserva el modo claro/oscuro, el esquema de color, los fondos y el sitio de los widgets;
  el resto de retoques a mano se descarta. Volver: `ricing-profiles --aplicar "Liquid Glass"`.
- Dependencias (apt): `oxygen-icon-theme`, `fonts-open-sans`, `python3-numpy`, `python3-pil`.
  El cursor se baja solo con `apt-get download` de `oxygen-cursor-theme-extra`.
- Barra: los mismos indicadores que Liquid Glass; los secundarios, en una segunda barra vertical a la izquierda (`LATERAL`).
  Los `[widget.*]` son comunes a todos los temas: los de este llevan el prefijo `y2k_`.
- La onda de música va en el escritorio (`audio_visualizer`, solo con música) y no en la barra. Lleva `max_fps` 20, opción del fork:
  sin tope gasta varias veces más.
- Sonidos (`plugin/sonidos`, los genera `generar_sonidos.py`): orbe, botones del reproductor y entrada del tema. Los dos primeros se apagan con el
  ajuste `sonidos` del plugin; el de entrada suena al aplicar Y2K y se quita borrando `sound` del perfil en el catálogo.
- Lámpara: 48 fotogramas ya trazados en `lava_trazos.luau`. Para cambiar la forma, editar y ejecutar `generar_lava.py`.
- `plugin/` (`scoria/y2k`): orbe, reproductor y esferas. Las piezas se dibujan en SVG y se rehacen al cambiar la paleta.
- Terminal oscura: `ricing-window.toml` importa `ricing-pantalla.toml`, y `niri-alacritty-theme-sync` usa esa paleta si la ve importada.
- El brillo de la barra es el token `glass_gloss` del fork de Noctalia (rama `scoria/tokens`); los roles `display` y `on_display`,
  del mismo fork, dan las pantallas oscuras en ambos modos.
  Con `glass_gloss` activo, paneles, menús y avisos son placa de metal, las tarjetas van hundidas y los controles son de gel.
- Widgets nuevos: clima (lee la caché de Noctalia), módem (tráfico real de red), lámpara de lava (su velocidad sigue
  la temperatura de la CPU) y el disco del reproductor, que gira solo al sonar.
- Fondo calculado por `generar_fondo.py`. Fuente Michroma con licencia OFL en `fuentes/`.
- Las ventanas GTK ya abiertas conservan los colores al cambiar de claro a oscuro: hay que cerrarlas y volver a abrirlas.
