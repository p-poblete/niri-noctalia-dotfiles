--!nonstrict
-- Orbe de P.E.T.R.A. en la barra: el mismo lenguaje que el orbe del escritorio (núcleo con halo que
-- late y cambia de color con el estado). Clic: hablar · derecho: encender/apagar · central: orb fijo/flotante.
-- La barra no anima: se repinta a ~8 fps solo mientras escucha, piensa o habla; si no, cada 2 s.
local hud = require("./hud.luau")

local runtime = noctalia.getenv("XDG_RUNTIME_DIR") or "/tmp"
local ARCHIVO = runtime .. "/petra-estado.json"
local ARCHIVO_GROQ = runtime .. "/petra-groq.json"
local SERVICIO = "petra.service"

-- rótulo (vacío = solo el orbe), color, velocidad del latido (0 = quieto)
local ESTADOS = {
  espera     = { "",             "primary",            0 },
  cargando   = { "Iniciando",    "on_surface_variant", 0.5 },
  escuchando = { "Escuchando",   "primary",            1 },
  pensando   = { "Pensando",     "tertiary",           1.6 },
  hablando   = { "Respondiendo", "primary",            1.3 },
  aviso      = { "Aviso",        "tertiary",           1 },
  error      = { "Error",        "error",              0 },
  apagado    = { "",             "on_surface_variant", 0 },
}

local activo = false
local consultando = false
local fotograma = 0
local intervalo = 2000

local function json(ruta)
  local crudo = hud.leer(ruta)
  if not crudo then return nil end
  local ok, valor = pcall(noctalia.json.decode, crudo)
  return ok and type(valor) == "table" and valor or nil
end

local function proyecto()
  return noctalia.expandPath(noctalia.getConfig("proyecto") or "~/Proyectos/Personales/Petra")
end

local function comprobarServicio()
  if consultando then return end
  consultando = true
  noctalia.runAsync({ "systemctl", "--user", "is-active", SERVICIO }, function(r)
    consultando = false
    local nuevo = (r.stdout or ""):match("^active") ~= nil
    if nuevo ~= activo then activo = nuevo; render() end
  end)
end

local function estadoActual()
  local datos = json(ARCHIVO) or {}
  local nombre = activo and (ESTADOS[datos.estado] and datos.estado or "espera") or "apagado"
  return nombre, datos
end

local function orbe(info, encendido)
  -- Anillo exterior fijo y núcleo que respira: tamaño y brillo siguen una onda mientras trabaja.
  local fase = info[3] > 0 and (math.sin(fotograma * 0.55 * info[3]) + 1) / 2 or 0.5
  local lado = 18
  local nucleo = 8 + math.floor(fase * 4 + 0.5)
  local color = info[2]
  return ui.column({ width = lado, height = lado, radius = lado / 2, align = "center", justify = "center",
                     fill = color .. "/" .. string.format("%.2f", encendido and (0.10 + fase * 0.20) or 0.04),
                     border = color .. (encendido and "" or "/0.6"), borderWidth = 1.2 }, {
    ui.box({ width = nucleo, height = nucleo, radius = nucleo / 2,
             fill = color .. "/" .. string.format("%.2f", encendido and (0.55 + fase * 0.45) or 0.25) }),
  })
end

local function tooltip(nombre, datos)
  local filas = { { key = datos.nombre or "P.E.T.R.A.",
                    value = nombre == "apagado" and "Apagada" or (ESTADOS[nombre][1] ~= "" and ESTADOS[nombre][1] or "En espera") } }
  local groq = json(ARCHIVO_GROQ)
  if groq and nombre ~= "apagado" then
    table.insert(filas, { key = "Groq hoy", value = `{groq.agente or 0} órdenes · {groq.voz or 0} audios` })
  end
  table.insert(filas, { key = "Clic", value = "hablar" })
  table.insert(filas, { key = "Derecho", value = nombre == "apagado" and "encender" or "apagar" })
  table.insert(filas, { key = "Central", value = "orb fijo / flotante" })
  return filas
end

function render()
  local nombre, datos = estadoActual()
  local info = ESTADOS[nombre]
  local hijos = { orbe(info, nombre ~= "apagado") }
  if info[1] ~= "" then
    table.insert(hijos, ui.label({ text = info[1], fontSize = 12, fontWeight = "bold", color = info[2] }))
  end
  local contenedor = barWidget.isVertical() and ui.column or ui.row
  barWidget.render(contenedor({ gap = 6, align = "center" }, hijos))
  barWidget.setTooltip(tooltip(nombre, datos))
  -- Latido rápido solo mientras trabaja: el resto del tiempo apenas cuesta.
  local deseado = info[3] > 0 and 120 or 2000
  if deseado ~= intervalo then
    intervalo = deseado
    noctalia.setUpdateInterval(intervalo)
  end
end

function update()
  fotograma = fotograma + 1
  if fotograma % math.max(1, math.floor(2000 / intervalo)) == 0 then comprobarServicio() end
  render()
end

function onClick()
  noctalia.runAsync({ "bash", proyecto() .. "/escuchar_petra.sh" })
end

function onRightClick()
  noctalia.runAsync({ "bash", proyecto() .. "/alternar_petra.sh" })
end

function onMiddleClick()
  noctalia.runAsync({ "python3", proyecto() .. "/interfaz/orb.py", "--modo", "alternar" })
end

comprobarServicio()
noctalia.setUpdateInterval(intervalo)
