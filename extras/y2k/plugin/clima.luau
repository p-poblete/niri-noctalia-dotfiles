--!nonstrict
-- Clima: burbuja de gel con el estado del cielo y pantalla con la temperatura.
-- Lee el pronóstico que Noctalia ya guarda en su caché; no hace ninguna petición propia.
local y2k = require("./piezas.luau")
local W, H = 268, 148
local ARCHIVO = (noctalia.getenv("XDG_CACHE_HOME") or noctalia.expandPath("~/.cache")) .. "/noctalia/weather.json"
local CADUCA = 3 * 3600

local function cuerpo(c)
  return y2k.pieza(c, "clima", W, H, function() return
    `<path d="M74 2C104 2 124 16 138 20H232a34 34 0 0 1 34 34v40a34 34 0 0 1 -34 34H138C124 132 104 146 74 146a72 72 0 0 1 0 -144z" fill="url(#cr)" stroke="{c.filo}"/>`
    .. `<rect x="118" y="30" width="138" height="88" rx="24" fill="url(#pa)" stroke="{c.filo}"/>`
    .. `<circle cx="74" cy="74" r="62" fill="url(#ge)" stroke="{c.hondo}"/>` end)
end

local function cristal(c)
  return y2k.pieza(c, "clima_cristal", W, H, function() return
    `<ellipse cx="74" cy="40" rx="46" ry="25" fill="url(#lu)" opacity="0.75"/><path d="M128 52a20 20 0 0 1 20 -20h78a20 20 0 0 1 20 20q-59 -8 -118 0z" fill="url(#lu)" opacity="0.28"/>` end)
end

local SOL = function(c)
  local rayos = ""
  for i = 0, 7 do rayos ..= `<path d="M0 -23V-31" transform="rotate({i * 45})"/>` end
  return `<g stroke="{c.aguja}" stroke-width="5" stroke-linecap="round">{rayos}</g><circle r="17" fill="{c.aguja}" stroke="#ffffff" stroke-width="2"/>`
end
local LUNA = function(c) return `<path d="M8 -25A26 26 0 1 0 24 12A21 21 0 0 1 8 -25z" fill="{c.letra}" stroke="#ffffff" stroke-width="2"/>` end
local NUBE = function(c) return `<path d="M-20 16a12 12 0 0 1 -1 -24a17 17 0 0 1 32 -5a14.5 14.5 0 0 1 9 29z" fill="url(#es)" stroke="{c.filo}" stroke-width="1.5"/>` end
local function trazos(color, d, grosor) return `<path d="{d}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linecap="round"/>` end

-- Códigos WMO → nombre del dibujo, texto y trazado.
local function cielo(codigo, dia)
  local astro = dia and SOL or LUNA
  if codigo <= 1 then return dia and "sol" or "luna", "Despejado", astro end
  if codigo == 2 then
    return dia and "solnube" or "lunanube", "Algo nublado", function(c)
      return `<g transform="translate(12 -10) scale(0.8)">{astro(c)}</g><g transform="translate(-4 10)">{NUBE(c)}</g>` end
  end
  if codigo == 3 then return "nube", "Nublado", function(c) return `<g transform="scale(1.25)">{NUBE(c)}</g>` end end
  if codigo == 45 or codigo == 48 then
    return "niebla", "Niebla", function(c) return `<g transform="translate(0 -8)">{NUBE(c)}</g>` .. trazos("#ffffff", "M-24 18H20M-16 27H28", 4) end
  end
  if (codigo >= 71 and codigo <= 77) or codigo == 85 or codigo == 86 then
    return "nieve", "Nieve", function(c) return `<g transform="translate(0 -8)">{NUBE(c)}</g>` .. trazos("#ffffff", "M-14 18v.1M0 26v.1M14 18v.1", 7) end
  end
  if codigo >= 95 then
    return "tormenta", "Tormenta", function(c) return `<g transform="translate(0 -8)">{NUBE(c)}</g><path d="M3 6L-9 22H-1L-5 36L11 17H3L8 6z" fill="{c.aguja}" stroke="#ffffff" stroke-width="1.5"/>` end
  end
  return "lluvia", codigo <= 57 and "Llovizna" or "Lluvia", function(c)
    return `<g transform="translate(0 -8)">{NUBE(c)}</g>` .. trazos(c.letra, "M-12 16L-16 27M2 16L-2 27M16 16L12 27", 4) end
end

local function leer()
  local crudo = noctalia.readFile(ARCHIVO)
  if not crudo then return nil end
  local ok, datos = pcall(noctalia.json.decode, crudo)
  local s = ok and type(datos) == "table" and datos.snapshot
  if type(s) ~= "table" or type(s.current) ~= "table" or type(s.current.temperature_c) ~= "number" then return nil end
  return s
end

local function texto(valor, y, tam, color, fuente) return y2k.rotulo(valor, 187, y, 130, tam, color, fuente) end

local function grados(v) return `{math.floor(v + 0.5)}°` end

local function abrir() noctalia.runAsync({ "noctalia", "msg", "panel-toggle", "control-center", "weather" }) end

function render()
  local c = y2k.colores()
  local s = leer()
  local piezas = { { 0, 0, W, H, ui.image({ path = cuerpo(c), fit = "contain" }) } }
  local temperatura, estado, detalle = "--°", "Sin datos", ""
  if s then
    local nombre, rotulo, dibujo = cielo(s.current.weather_code or 0, s.current.is_day ~= false)
    table.insert(piezas, { 34, 34, 80, 80, ui.image({ fit = "contain", path = y2k.pieza(c, "cielo_" .. nombre, 80, 80, function()
      return `<g transform="translate(40 40) scale(1.1)">{dibujo(c)}</g>` end) }) })
    temperatura, estado = grados(s.current.temperature_c), rotulo
    local hoy
    for _, d in s.forecast_days or {} do
      if d.date_iso == os.date("%Y-%m-%d") then hoy = d end
    end
    if hoy then detalle = `{grados(hoy.temperature_max_c)} / {grados(hoy.temperature_min_c)}` end
    if os.time() - (s.fetched_at or 0) > CADUCA then detalle = "Sin actualizar" end
  end
  table.insert(piezas, { 0, 0, W, H, ui.image({ path = cristal(c), fit = "contain" }) })
  table.insert(piezas, texto(temperatura, 31, 26, "#ffffff", "Michroma"))
  table.insert(piezas, texto(estado, 70, 14, c.letra))
  table.insert(piezas, texto(detalle, 91, 13, "#ffffff"))
  -- Capa vacía encima de todo: las imágenes superiores se quedarían el clic.
  table.insert(piezas, { 0, 0, W, H, ui.row({ onClick = abrir, tooltip = s and s.location_name or "Clima" }, {}) })
  desktopWidget.render(y2k.lienzo(W, H, piezas))
end

-- El archivo cambia cada varios minutos: se mira su contenido cada 30 s y la paleta cada 2 s.
local huella, revisado
function update()
  local h = y2k.colores().huella
  if h ~= huella or os.time() - (revisado or 0) >= 30 then
    render()
    huella, revisado = h, os.time()
  end
end
noctalia.setUpdateInterval(2000)
