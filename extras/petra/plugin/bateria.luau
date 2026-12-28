--!nonstrict
-- Batería: lee /sys/class/power_supply (sin dependencias externas).
local hud = require("./hud.luau")

local function buscar()
  for _, nombre in { "BAT0", "BAT1", "BAT2" } do
    local base = "/sys/class/power_supply/" .. nombre
    if noctalia.fileExists(base .. "/capacity") then return base end
  end
  return nil
end

local BASE = buscar()

local function valor(archivo)
  local t = hud.leer(BASE .. "/" .. archivo)
  return t and noctalia.string.trim(t) or nil
end

function render()
  if not BASE then
    desktopWidget.render(hud.tarjeta({ hud.cabecera("battery", "Energía", "SIN BATERÍA") }))
    return
  end
  local pct = tonumber(valor("capacity")) or 0
  local estado = valor("status") or "Unknown"
  local cargando = estado == "Charging" or estado == "Full"
  local color = pct <= 15 and not cargando and "error" or "primary"
  local etiquetas = { Charging = "Cargando", Discharging = "Con batería", Full = "Completa",
                      ["Not charging"] = "Conectada", Unknown = "—" }

  -- Estimación con energía o carga instantánea, si el núcleo la expone.
  local resto = ""
  local ahora = tonumber(valor("energy_now") or valor("charge_now") or "")
  local lleno = tonumber(valor("energy_full") or valor("charge_full") or "")
  local consumo = tonumber(valor("power_now") or valor("current_now") or "")
  if ahora and consumo and consumo > 0 then
    local horas = estado == "Discharging" and ahora / consumo
      or (estado == "Charging" and lleno and (lleno - ahora) / consumo) or nil
    if horas then
      local h, m = math.floor(horas), math.floor((horas % 1) * 60)
      local duracion = h > 0 and string.format("%d h %02d min", h, m) or string.format("%d min", m)
      resto = duracion .. (estado == "Charging" and " para llenar" or " restantes")
    end
  end

  desktopWidget.render(hud.tarjeta({
    hud.cabecera(cargando and "battery-charging" or "battery", "Energía",
                 etiquetas[estado] or estado, cargando and "primary" or "on_surface_variant"),
    ui.row({ width = hud.INTERIOR, align = "end", gap = 6 }, {
      ui.label({ text = tostring(pct), fontSize = 34, fontWeight = "bold", color = color }),
      ui.label({ text = "%", fontSize = 16, color = "on_surface_variant" }),
      ui.spacer({ flexGrow = 1 }),
      hud.tenue(resto, 11),
    }),
    ui.progress({ progress = math.max(0, math.min(1, pct / 100)), fill = color,
                  track = "on_surface/0.12", radius = 3, width = hud.INTERIOR, height = 6 }),
  }))
end

function update()
  render()
end

noctalia.setUpdateInterval(15000)
