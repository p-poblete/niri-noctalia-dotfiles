--!nonstrict
-- Sistema: CPU (uso y temperatura), RAM (uso y GB) y GPU integrada (carga por frecuencia y MHz),
-- con etiqueta en cada medidor. Lee /proc y /sys directamente, sin procesos externos.
local hud = require("./hud.luau")

local anterior = nil  -- {total, inactivo} de /proc/stat para calcular el uso entre lecturas
local rutaTemp, rutaGpu = nil, nil

local function numero(ruta)
  local t = hud.leer(ruta)
  return t and tonumber(noctalia.string.trim(t)) or nil
end

local function buscarRutas()
  for i = 0, 15 do
    local base = `/sys/class/hwmon/hwmon{i}`
    local nombre = hud.leer(base .. "/name")
    if nombre and noctalia.string.trim(nombre) == "coretemp" then rutaTemp = base .. "/temp1_input" break end
  end
  if not rutaTemp and noctalia.fileExists("/sys/class/thermal/thermal_zone0/temp") then
    rutaTemp = "/sys/class/thermal/thermal_zone0/temp"
  end
  for i = 0, 3 do
    local base = `/sys/class/drm/card{i}`
    if noctalia.fileExists(base .. "/gt_act_freq_mhz") then rutaGpu = base break end
  end
end

local function cpu()
  local stat = hud.leer("/proc/stat")
  local campos = {}
  for v in (stat and stat:match("^cpu%s+([^\n]+)") or ""):gmatch("%d+") do table.insert(campos, tonumber(v)) end
  if #campos < 5 then return nil end
  local total = 0
  for _, v in campos do total += v end
  local inactivo = campos[4] + (campos[5] or 0)
  local uso = nil
  if anterior and total > anterior[1] then
    uso = 100 * (1 - (inactivo - anterior[2]) / (total - anterior[1]))
  end
  anterior = { total, inactivo }
  return uso
end

local function ram()
  local info = hud.leer("/proc/meminfo") or ""
  local total = tonumber(info:match("MemTotal:%s+(%d+)"))
  local libre = tonumber(info:match("MemAvailable:%s+(%d+)"))
  if not total or not libre then return nil, nil, nil end
  return 100 * (1 - libre / total), (total - libre) / 1048576, total / 1048576
end

local function medidor(titulo, pct, sub)
  local ancho = math.floor((hud.INTERIOR - 20) / 3)
  local valor = pct and string.format("%d%%", math.floor(pct + 0.5)) or "—"
  local color = (pct and pct >= 85) and "error" or "primary"
  return ui.column({ width = ancho, gap = 4 }, {
    ui.label({ text = titulo, fontSize = 11, fontWeight = "bold", color = "on_surface_variant" }),
    ui.label({ text = valor, fontSize = 24, fontWeight = "bold", color = color }),
    ui.progress({ progress = math.max(0, math.min(1, (pct or 0) / 100)), fill = color,
                  track = "on_surface/0.12", radius = 3, width = ancho, height = 5 }),
    ui.label({ text = sub, fontSize = 11, color = "on_surface_variant" }),
  })
end

function render()
  if rutaTemp == nil and rutaGpu == nil then buscarRutas() end
  local usoCpu = cpu()
  local temp = rutaTemp and numero(rutaTemp)
  local usoRam, usada, total = ram()
  local gpuPct, gpuMhz = nil, nil
  if rutaGpu then
    gpuMhz = numero(rutaGpu .. "/gt_act_freq_mhz")
    local maximo = numero(rutaGpu .. "/gt_max_freq_mhz")
    if gpuMhz and maximo and maximo > 0 then gpuPct = 100 * gpuMhz / maximo end
  end
  desktopWidget.render(hud.tarjeta({
    hud.cabecera("cpu", "Sistema", temp and string.format("%d °C", math.floor(temp / 1000 + 0.5)) or ""),
    ui.row({ width = hud.INTERIOR, gap = 10 }, {
      medidor("CPU", usoCpu, temp and string.format("%d °C", math.floor(temp / 1000 + 0.5)) or "sin sensor"),
      medidor("RAM", usoRam, usada and string.format("%.1f / %.0f GB", usada, total) or ""),
      medidor("GPU", gpuPct, gpuMhz and `{gpuMhz} MHz` or "sin datos"),
    }),
  }))
end

function update()
  render()
end

noctalia.setUpdateInterval(2000)
