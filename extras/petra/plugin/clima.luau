--!nonstrict
-- Clima del tema Petra: el widget nativo de Noctalia tiene ancho fijo y cortaba la condición
-- («Mayormente de…»). Datos de meteorologia.py del asistente (Open-Meteo, ciudad preferida de Petra).
local hud = require("./hud.luau")

local datos = nil  -- nil = aún sin leer
local consultando = false

-- Códigos WMO → glifos de Noctalia.
local function glifo(codigo, dia)
  codigo = tonumber(codigo) or 0
  if codigo == 0 then return dia == false and "moon" or "sun" end
  if codigo <= 2 then return dia == false and "moon" or "cloud-sun" end
  if codigo == 3 then return "cloud" end
  if codigo == 45 or codigo == 48 then return "cloud-fog" end
  if (codigo >= 71 and codigo <= 77) or codigo == 85 or codigo == 86 then return "cloud-snow" end
  if codigo >= 95 then return "cloud-bolt" end
  return "cloud-rain"
end

local function capital(texto)
  return (texto or ""):gsub("^%l", string.upper)
end

local function consultar()
  if consultando then return end
  consultando = true
  local proyecto = noctalia.expandPath(noctalia.getConfig("proyecto") or "~/Proyectos/Personales/Petra")
  noctalia.runAsync({ proyecto .. "/.venv/bin/python", proyecto .. "/meteorologia.py", "--widget" }, function(r)
    consultando = false
    local ok, leido = pcall(noctalia.json.decode, r.stdout or "")
    if ok and type(leido) == "table" then
      if leido.ok or datos == nil then datos = leido end  -- sin red: conservar el último dato bueno
    elseif datos == nil then
      datos = { ok = false, error = "sin respuesta" }
    end
    render()
  end)
end

function render()
  local hijos = {}
  if datos == nil then
    table.insert(hijos, hud.cabecera("cloud", "Clima", ""))
    table.insert(hijos, hud.tenue("Consultando el clima…", 11))
  elseif not datos.ok then
    table.insert(hijos, hud.cabecera("cloud-off", "Clima", ""))
    table.insert(hijos, hud.tenue("Sin datos del clima por ahora.", 11))
  else
    table.insert(hijos, hud.cabecera("map-pin", "Clima", datos.ciudad or ""))
    table.insert(hijos, ui.row({ width = hud.INTERIOR, gap = 14, align = "center" }, {
      ui.glyph({ name = glifo(datos.codigo, datos.dia), size = 40, color = "primary" }),
      ui.column({ gap = 2, flexGrow = 1 }, {
        ui.label({ text = `{datos.temperatura}°C`, fontSize = 28, fontWeight = "bold", color = "on_surface" }),
        ui.label({ text = capital(datos.condicion), fontSize = 12, color = "on_surface_variant",
                   maxWidth = hud.INTERIOR - 54, maxLines = 2 }),
      }),
    }))
    for _, d in datos.dias or {} do
      table.insert(hijos, ui.row({ width = hud.INTERIOR, gap = 10, align = "center" }, {
        ui.label({ text = d.nombre, fontSize = 12, color = "on_surface_variant", width = 40 }),
        ui.glyph({ name = glifo(d.codigo, true), size = 16, color = "primary" }),
        ui.label({ text = `{d.min}° / {d.max}°`, fontSize = 12, color = "on_surface", flexGrow = 1 }),
      }))
    end
  end
  desktopWidget.render(hud.tarjeta(hijos))
end

function update()
  consultar()
  render()
end

noctalia.setUpdateInterval(900000)  -- cada 15 min: Open-Meteo actualiza cada hora
