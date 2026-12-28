# Validación del snapshot inicial

Fecha: 2026-10-23. Pruebas locales, sin sustituir la configuración activa.

- Instalación de 47 archivos en `/tmp/ricing-replica-check`, con usuario y home distintos.
- Ausencia de rutas originales y marcadores pendientes en los archivos instalados.
- `niri validate` correcto sobre la réplica.
- `noctalia config validate` correcto sobre estado y plantillas de la réplica.
- Validación combinada con `XDG_CONFIG_HOME` y `XDG_STATE_HOME` de la réplica: válida, con 12 advertencias por plugins todavía no descargados en ese destino limpio. Hay que instalarlos/activarlos mediante Noctalia para completar la barra.
- Sintaxis Python, shell, TOML y JSON comprobada.
- Compilación del auxiliar GTK4/Fuzzel correcta con las bibliotecas instaladas.
- Generación del tema Brave Graphite y su fondo correcta en el destino temporal.
- Renderizado de una muestra Liquid Clear correcto. No se repitió la generación de los 185 MB del tema completo.
- Segunda instalación: respaldo de los 47 archivos anteriores idéntico byte a byte.
- Revisión de la selección exportada: sin credenciales conocidas, ubicación personal, historial de fondos, notas ni perfiles de aplicaciones.

Pendiente en la validación inicial: prueba visual, autenticación del bloqueo e inicio completo en otra máquina. Véase la actualización inferior. Instalar la configuración no instala ni garantiza las dependencias del sistema.

## Actualización · 2026-10-24

- [x] Revisión visual y cambio Base → Liquid Glass marcados por indicación del usuario; no observados por el agente, cuyo acceso IPC sigue bloqueado.
- [x] 16 pruebas del gestor correctas.
- [x] Instalación actual de 50 archivos en `/tmp/ricing-validacion-wqgwtesx`, sin rutas personales ni marcadores sin sustituir.
- [x] Niri y Noctalia válidos en esa réplica; Noctalia avisa de 12 referencias a plugins no instalados en el destino limpio.
- [ ] Persistencia al salir y volver a entrar en Niri.
- [ ] Autenticación del bloqueo e inicio completo en otra máquina.

No se aplicó el instalador al escritorio activo ni se cerró la sesión.
