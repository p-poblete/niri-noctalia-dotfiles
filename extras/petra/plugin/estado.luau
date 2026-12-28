--!nonstrict
-- Estado de P.E.T.R.A.: lee el JSON de estado_orb.py y la cuota de Groq que publica nube.py.
-- El orbe late mientras escucha, piensa o habla (la API de widgets no anima: se repinta a ~8 fps
-- solo en esos estados; en espera, una vez por segundo).
local hud = require("./hud.luau")

local runtime = noctalia.getenv("XDG_RUNTIME_DIR") or "/tmp"
local ARCHIVO = runtime .. "/petra-estado.json"
local ARCHIVO_GROQ = runtime .. "/petra-groq.json"
local SERVICIO = "petra.service"

-- texto, glifo, color, velocidad del latido (0 = quieto)
local ESTADOS = {
  espera     = { "En espera",      "ear",            "on_surface",         0 },
  cargando   = { "Iniciando",      "loader-2",       "on_surface_variant", 0.5 },
  escuchando = { "Escuchando",     "microphone",     "primary",            1 },
  pensando   = { "Pensando",       "brain",          "tertiary",           1.6 },
  hablando   = { "Respondiendo",   "volume",         "primary",            1.3 },
  aviso      = { "Aviso",          "bell",           "tertiary",           1 },
  error      = { "Error",          "alert-triangle", "error",              0 },
  apagado    = { "Apagado",        "power",          "on_surface_variant", 0 },
}

local activo = false
local consultando = false
local fotograma = 0
local intervalo = 1000

local function json(ruta)
  local crudo = hud.leer(ruta)
  if not crudo then return nil end
  local ok, valor = pcall(noctalia.json.decode, crudo)
  return ok and type(valor) == "table" and valor or nil
end

local function comprobarServicio()
  if consultando then return end
  consultando = true
  noctalia.runAsync(`systemctl --user is-active {SERVICIO}`, function(r)
    consultando = false
    local nuevo = (r.stdout or ""):match("^active") ~= nil
    if nuevo ~= activo then activo = nuevo; render() end
  end)
end

local function orbe(info)
  -- Halo y núcleo: el tamaño del halo y la intensidad del núcleo siguen una onda.
  local fase = info[4] > 0 and (math.sin(fotograma * 0.55 * info[4]) + 1) / 2 or 0.35
  local halo = 40 + math.floor(fase * 12)
  return ui.column({ width = 54, height = 54, align = "center", justify = "center" }, {
    ui.column({ width = halo, height = halo, radius = halo / 2, align = "center", justify = "center",
                fill = info[3] .. "/" .. string.format("%.2f", 0.08 + fase * 0.18),
                border = info[3], borderWidth = 1 + fase * 1.5 }, {
      ui.glyph({ name = info[2], size = 18, color = info[3] }),
    }),
  })
end

local function barra(titulo, fraccion, detalle, color)
  return ui.column({ width = hud.INTERIOR, gap = 4 }, {
    ui.row({ width = hud.INTERIOR }, {
      ui.label({ text = titulo, fontSize = 11, color = "on_surface_variant", flexGrow = 1 }),
      ui.label({ text = detalle, fontSize = 11, color = "on_surface" }),
    }),
    ui.progress({ progress = math.max(0, math.min(1, fraccion)), fill = color or "primary",
                  track = "on_surface/0.12", radius = 3, width = hud.INTERIOR, height = 5 }),
  })
end

local function cuota()
  local uso = json(ARCHIVO_GROQ)
  if not uso then
    return { hud.tenue("Groq: sin datos todavía (se rellenan con la primera orden)", 11) }
  end
  local modelo = uso.ultimo or ""
  local datos = uso.modelos and uso.modelos[modelo]
  local corto = modelo:gsub("^.*/", "")
  local filas = {
    ui.row({ width = hud.INTERIOR, gap = 8, align = "center" }, {
      ui.glyph({ name = uso["local"] and "cpu" or "cloud", size = 14,
                 color = uso["local"] and "tertiary" or "primary" }),
      ui.label({ text = uso["local"] and "RESPALDO LOCAL" or hud.mayus("Groq · " .. corto), fontSize = 11,
                 fontWeight = "bold", color = uso["local"] and "tertiary" or "on_surface_variant", flexGrow = 1 }),
      ui.label({ text = `{uso.agente or 0} órdenes · {uso.voz or 0} audios hoy`, fontSize = 11,
                 color = "on_surface_variant" }),
    }),
  }
  if datos and datos.tokens_limite and datos.peticiones_limite then
    -- La cuota por minuto se recupera sola: pasado un minuto sin uso se muestra llena.
    local reciente = os.time() - math.floor(datos.t or 0) < 60
    local tokens = reciente and (datos.tokens_restantes or datos.tokens_limite) or datos.tokens_limite
    local fraccionTokens = tokens / datos.tokens_limite
    table.insert(filas, barra("Tokens por minuto", fraccionTokens,
      `{tokens} / {datos.tokens_limite}`, fraccionTokens < 0.25 and "error" or "primary"))
    local usadas = datos.peticiones_limite - (datos.peticiones_restantes or datos.peticiones_limite)
    table.insert(filas, barra("Peticiones de hoy", usadas / datos.peticiones_limite,
      `{usadas} / {datos.peticiones_limite}`, usadas / datos.peticiones_limite > 0.8 and "error" or "primary"))
  end
  return filas
end

function render()
  local datos = json(ARCHIVO)
  local clave = (activo and datos and datos.estado) or (activo and "espera" or "apagado")
  local info = ESTADOS[clave] or ESTADOS.espera
  local texto = datos and activo and datos.texto or ""
  local nombre = datos and datos.nombre or "P.E.T.R.A."
  local frase = datos and datos.frase or "hey Jarvis"

  local hijos = {
    hud.cabecera("robot", nombre, activo and "EN LÍNEA" or "FUERA DE LÍNEA",
                 activo and "primary" or "on_surface_variant"),
    ui.row({ width = hud.INTERIOR, gap = 12, align = "center" }, {
      orbe(info),
      ui.column({ gap = 2, flexGrow = 1 }, {
        ui.label({ text = info[1], fontSize = 18, fontWeight = "bold", color = info[3] }),
        hud.tenue(activo and `Di «{frase}» o da dos palmadas`
                  or "Clic derecho en el micrófono de la barra para encender", 11),
      }),
    }),
  }
  if texto ~= "" then
    table.insert(hijos, hud.tenue("› " .. texto, 12))
  end
  if activo then
    table.insert(hijos, ui.separator({ width = hud.INTERIOR }))
    for _, fila in cuota() do table.insert(hijos, fila) end
  end
  desktopWidget.render(hud.tarjeta(hijos))

  -- Repintar rápido solo mientras late.
  local deseado = (activo and info[4] > 0) and 120 or 1000
  if deseado ~= intervalo then
    intervalo = deseado
    noctalia.setUpdateInterval(intervalo)
  end
end

function update()
  fotograma += 1
  if fotograma % math.max(1, math.floor(1000 / intervalo)) == 0 then
    comprobarServicio()  -- una vez por segundo aunque se repinte más rápido
  end
  render()
end

noctalia.setUpdateInterval(1000)
