# Gestor de temas · Super+P

## Uso

Super+P abre el carrusel GTK4; Super+D conserva el lanzador de aplicaciones.
←/→ recorren las tarjetas, Enter o Aplicar tema seleccionado aplican la elegida.
Lápiz arriba a la derecha; el activo se distingue por un punto simple a su izquierda,
halo suave alrededor del avatar y tinte aclarado al 14,1%, sin etiquetas de
texto. El borde rectangular indica selección de navegación. El punto y el anillo persisten al navegar por otras tarjetas.
El lápiz edita cada tema dentro del gestor. Enter se captura antes de los
botones del carrusel y no activa Nuevo tema por tener foco. En edición mantiene
su función dentro de los campos de texto. Las tarjetas usan tamaño natural con
márgenes compactos y las imágenes no muestran el tooltip «Seleccionar …». Escape retrocede por páginas y cierra
al llegar al carrusel. El selector solo se ejecuta mientras está abierto.

- + Nuevo tema: nombre libre; captura la apariencia y los fondos actuales.
- Editar: guardar nombre, cambiar fondo, elegir icono personalizado o volver al
  icono automático basado en el fondo. Los nombres no se utilizan como rutas.
- Guardar apariencia actual: disponible en el tema activo; captura ajustes hechos
  en Noctalia y archivos estéticos, incluido el fondo efectivo actual.
- Eliminar: confirmación integrada y retirada del carrusel. Primero se aplica otro
  tema si el seleccionado es el activo. Se conserva un archivo de recuperación y
  los recursos propios; nunca se eliminan fotos originales.

Cambiar el fondo lo guarda en el tema; se lleva al escritorio al pulsar Aplicar.
Los cambios de imagen se guardan independientemente del borrador del nombre.
Crear un tema también conserva la distribución de fondos por monitor existente;
elegir un fondo nuevo lo usa en todos los monitores para ese tema.

## Imágenes e iconos

Explorador propio integrado: carpetas, selección con vista previa circular y
botón Usar imagen seleccionada. Doble clic/Enter abre carpetas. Admite ruta
absoluta, relativa a la carpeta actual, ~ y URI file:// local. No usa portales ni
Gtk.FileChooserWidget, que falló en la sesión del usuario. Una selección ilegible
muestra el error y mantiene el tema anterior. Solo se enumera la carpeta visible,
sin recursión; se limitan a 1500 las entradas visibles (ruta manual disponible).

La miniatura se genera por defecto desde el fondo del tema: recorte central circular nítido, sin halo ambiental ni desvanecimiento de la foto.
Las fotos originales se conservan. Solo el activo mantiene su sombra difuminada. Se puede usar otra foto circular
como excepción y restablecer el fondo como icono. El icono anterior del catálogo
se conserva como alternativa al migrar. Nombre «Base» y demás datos previos se
conservan. Los originales de fondos elegidos se copian a assets/ con IDs propios;
Pillow verifica el archivo antes de guardar. El círculo se dibuja a 112 px y se reutiliza desde caché, sin trabajo continuo
en reposo.

## Alcance de la captura

Lista cerrada de archivos: ricing-windows.kdl, ricing-shadow.kdl, INI base/paleta
de Fuzzel, tema de colores de Alacritty, settings.ini/gtk.css/noctalia.css GTK3/4.
Noctalia: selección de paleta y modo, fuente/recoloreado de iconos de shell,
blur/tinte de backdrop, estilo, posición y distribución del dock y las barras existentes, según el alcance
ampliado autorizado para los perfiles.
Solo se cambian claves permitidas; no se sustituye la configuración completa de
Noctalia por la de otro tema. Los valores ajenos se conservan al serializar TOML.

Atajos, monitores, disposición manual del bloqueo, widgets, cuentas, ubicación,
plugins y aplicaciones fijadas permanecen fuera de la captura. Brave Graphite
estático no se modifica. Algunas aplicaciones abiertas pueden necesitar reabrirse
para reflejar cambios de GTK. El alcance todavía no cubre todo ajuste estético
posible (por ejemplo, fuentes de Alacritty fuera del archivo de colores).

## Aplicación y recuperación

Se detectan las pantallas activas por Niri (fallback sysfs). Los fondos de
salidas desconectadas se conservan en el tema sin enviarlos por IPC ni exigir
que estén disponibles para aplicar al resto.
Se comprueban recursos activos y lista de archivos, integridad TOML y configuración Niri
en un destino temporal. No se escribe antes de comprobar que Noctalia responde.
Se conserva recovery.json con el estado estético previo y se aplican archivos,
config-reload y fondos por IPC. La aplicación corre en un hilo para mantener la
interfaz; no permite lanzar otra transacción simultánea ni cerrar a mitad.
El tema saliente conserva los ajustes estéticos hechos manualmente. Si falla,
se restauran archivos/valores anteriores y se intenta recargar la recuperación;
si esta recarga falla también, la interfaz informa del error explícitamente.

Catálogo: ~/.local/state/ricing-profiles/catalog.json (versión 2, escritura atómica).
Recursos: assets/, thumbnails/ y trash/ bajo el mismo directorio. No se exportan
catálogos, fotos, capturas de temas ni recuperación personal al repositorio.

## Apariencia y validación

GTK4, paleta Fuzzel, Ubuntu Sans, radio 18 y blur mediante layer-shell. Biblioteca
cargada antes de GI/GTK y backend Wayland explícito. Las páginas ajustan su tamaño
por separado: el explorador no agranda ocultamente todo el carrusel.

`python3 -m unittest discover -s tests -v`: creación/migración, eliminación,
iconos circulares, imagen real y archivo inválido, aplicación que preserva datos
ajenos, validación Niri previa y rollback. No se aplica nada en la sesión del
usuario durante las pruebas. Revisión visual y cambio Base → Liquid Glass marcados por indicación del usuario
el 2026-10-24; el agente no los observó por el bloqueo de IPC/display del sandbox.

## Recarga en vivo

Con el gestor abierto, cambios de su código, backend, catálogo y paleta se recargan
por eventos del sistema de archivos con 300 ms de agrupación. La ventana se
conserva y también la tarjeta seleccionada. Mientras se escribe, se exploran
imágenes o se aplica un tema, la recarga espera al regreso al carrusel. Los
borradores no se descartan. Errores de código/datos mantienen la vista anterior.
No hay servicio ni sondeo permanente: los observadores terminan al cerrar.
La instancia anterior a esta mejora necesita una única reapertura para activarla.

## Material Liquid Glass

Un perfil puede guardar `material: liquid-glass`: el selector incorpora reflejos
estáticos por gradientes, transparencia, bordes iluminados y controles redondos.
La propiedad no depende del nombre y se hereda al crear desde ese tema.
También se capturan por perfil las plantillas ricing-shadow.kdl/ricing-fuzzel.ini:
la regeneración de paleta no debe sustituir la sombra neutra o transparencia
propia del material. Las capturas antiguas se completan antes de cambiar fuentes.

En la sesión actual Liquid Glass usa dock inferior .55, barra superior .12 y
radio de ventana 18, con sombras neutras y regiones de blur nativas de Noctalia.
No se fuerza blur por reglas Niri sobre el dock. Base conserva su
apariencia original. No se sustituye el fondo, bloqueo ni los iconos del usuario.
Los efectos aproximan materiales de Apple mediante blur y reflejos estáticos;
no implementan su refracción dinámica. Referencia: https://developer.apple.com/design/human-interface-guidelines/materials

## Estructura macOS dentro de Liquid Glass (vigente)

El usuario amplió el alcance del perfil a distribución y colores de apps. Dock
inferior centrado autoocultable con apps abiertas e indicadores; barra superior
sin margen ni cápsula, menú de sistema/ventana activa a izquierda y estados/reloj
a derecha. No se simulan menús File/Edit globales que Niri/Noctalia no ofrecen.
GTK usa controles izquierdo rojo/amarillo/verde. Pines, datos de widgets, atajos,
monitores y bloqueo permanecen compartidos y se conservan.

El blur del dock lo controla Noctalia con una región redondeada que se limpia al
ocultarse. Se retiró la regla Niri externa que forzaba blur sobre toda su superficie
y podía dejar el cuadrado incluso con el dock transparente. No reintroducirla.

Paleta custom `ricing-liquid-glass` de grises/azul, con variantes clara/oscura.
Source y custom_palette son por perfil; también lo son el JSON y los archivos
generados GTK3/4/Alacritty. Las plantillas de otras apps ya habilitadas continúan
siguiendo la paleta de Noctalia. Brave Graphite se mantiene. Apps abiertas pueden
necesitar reapertura para cambios de decoración.

La captura SCOPE v2 incluye posición, visibilidad, indicadores y geometría de
dock y distribución de barras. Completa los snapshots antiguos con la configuración
efectiva anterior, sin sobreescribir sus valores existentes, antes de modificarla.
Al volver a Base se restauran su dock lateral, barra original y selección de paleta.
El recurso JSON puede permanecer instalado sin efecto cuando source no lo selecciona.

Referencias primarias:
- [Dock y posiciones](https://support.apple.com/en-ie/guide/mac-help/mchlp1119/27/mac/27).
- [Estructura de la barra de menús](https://support.apple.com/guide/mac-help/whats-in-the-menu-bar-mchlp1446/mac).
- [Materiales y jerarquía](https://developer.apple.com/design/human-interface-guidelines/materials).

Validado con 16 pruebas aisladas y CLI real de configuración/render de Noctalia;
revisión visual marcada por indicación del usuario el 2026-10-24.
La persistencia tras iniciar una sesión nueva sigue pendiente.

## Selector manual de colores

En Super+P → lápiz del tema → **Seleccionar colores del tema…**.
Las pestañas Oscuro y Claro ofrecen muestra con selector GTK y campo #RRGGBB
para fondos, texto, acentos, selección, contornos, errores y sombras de Noctalia.
La pestaña Barra permite fijar texto, iconos y borde de las barras del tema.
Los widgets que tienen su propio color conservan esa prioridad nativa.

Dock, fondo de barra y paneles usan la misma superficie de Noctalia; el selector
lo indica. GTK y Alacritty siguen los roles de la paleta; no son colores
independientes por aplicación. Brave y los iconos de aplicaciones se conservan.
Las sombras de ventanas Niri mantienen su configuración existente.

**Guardar colores** solo guarda el borrador del tema. Volver al carrusel y
pulsar **Aplicar** lo lleva al escritorio mediante la transacción existente.
Volver sin guardar descarta la edición de colores. Cada tema guarda ambas
variantes; cambiar de tema restaura su paleta y colores de barra. Un borrador
del tema activo se conserva aunque se aplique otro tema antes de aplicarlo.

La paleta se instala como ricing-manual.json, con contenido distinto guardado
en cada snapshot; solo está activa cuando el tema la selecciona. GTK3/4 y
Alacritty se generan en temporal mediante render directo de tres plantillas
de Noctalia incluidas en templates/ del gestor (fuente: assets/templates de
Noctalia). El render no ejecuta hooks ni toca aplicaciones abiertas.
No se ejecuta el catálogo global de plantillas al guardar.

20 pruebas aisladas correctas; apertura del selector GTK y aplicación en la
sesión real pendientes de observación porque el sandbox bloquea Wayland/IPC.

### Base real de Noctalia

El tema activo lee la configuración efectiva de Noctalia al abrir el selector,
salvo que tenga un borrador de colores pendiente. Para fuente wallpaper, el
generador nativo usa el fondo y esquema configurados; para custom/community se
lee la paleta seleccionada. Las capturas nuevas conservan los 32 colores nativos.
Los temas inactivos usan su captura o su propia fuente/fondo, nunca la paleta
de Liquid Glass como sustitución. Si falta la fuente, se muestra un error;
no se rellenan colores predeterminados. Los roles de color de barra se resuelven
contra esa paleta y el activo consulta sus ajustes actuales.
Validación: 23 pruebas; los 32 colores del activo coinciden con la exportación
nativa actual (cero diferencias). No se aplicó ni cambió la paleta del usuario.

### Selector accesible dentro del gestor

El botón Elegir de cada muestra abre el editor de color dentro de la misma
ventana/capa Wayland. Usar este color lo lleva al campo; Cancelar o Escape
vuelven a la lista sin cambiar el valor. El editor tiene desplazamiento si
no cabe. Se eliminó Gtk.ColorButton porque abría un diálogo normal detrás
de la capa overlay del gestor y quedaba inaccesible. No se modifica la capa
del escritorio ni el foco de otras aplicaciones para resolverlo.

## Contraste GTK al alternar temas

`niri-gtk-theme-sync` observa las paletas de Noctalia y genera dos temas GTK
reutilizables, `ricing-live-a` y `ricing-live-b`. Alternar su nombre fuerza la
recarga del proveedor de tema y avisa a Chromium/Brave para invalidar sus colores.
El CSS personal conserva sus reglas, pero la paleta y los aliases se cargan desde
el tema: GTK mantiene el proveedor de CSS personal en caché durante toda la app.
GTK3 usa adw-gtk3 como base; GTK4 la base integrada compatible con la versión
instalada. La preferencia clara/oscura sigue a Noctalia, incluido modo auto.

Para migrar desde el sistema anterior, reiniciar una vez el servicio y reabrir
Brave una vez manteniendo GTK seleccionado. La actualización visual en Brave
abierto todavía debe comprobarse en la sesión real. No cerrar Brave
programáticamente ni modificar su perfil.
