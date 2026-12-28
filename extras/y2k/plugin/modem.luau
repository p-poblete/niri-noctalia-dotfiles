--!nonstrict
-- Módem de plástico translúcido: luces de tráfico y velocidad real de la red.
local y2k = require("./piezas.luau")
local W, H = 264, 124
local UMBRAL = 2048  -- bytes/s a partir de los que hay tráfico

local function caja(c)
  local rejilla = ""
  for i = 0, 5 do rejilla ..= `<path d="M{194 + i * 8} 20v18"/>` end
  return y2k.pieza(c, "modem_b", W, H, function() return
    `<rect x="30" y="108" width="44" height="14" rx="6" fill="url(#cr)" stroke="{c.filo}"/><rect x="190" y="108" width="44" height="14" rx="6" fill="url(#cr)" stroke="{c.filo}"/>`
    .. `<path d="M40 4H224C248 4 258 22 260 58S252 114 230 114H34C12 114 2 94 4 58S16 4 40 4z" fill="url(#cr)" stroke="{c.filo}"/>`
    .. `<path d="M42 11H222C242 11 250 28 252 58S246 107 228 107H36C18 107 10 88 12 58S22 11 42 11z" fill="url(#pl)" stroke="{c.hondo}"/>`
    .. `<rect x="24" y="46" width="216" height="32" rx="10" fill="url(#pa)" stroke="{c.hondo}"/>`
    .. `<path d="M42 13H222C236 13 244 22 247 38Q132 28 17 38C20 22 28 13 42 13z" fill="url(#lu)" opacity="0.7"/>`
    -- Placa del nombre: sobre el plástico claro el rótulo blanco se quedaba en 2,4:1.
    .. `<rect x="21" y="17" width="104" height="23" rx="7" fill="url(#pa)" stroke="{c.hondo}"/>`
    .. `<g stroke="{c.hondo}" stroke-width="2.5" stroke-linecap="round">{rejilla}</g>` end)
end

local function luz(c, viva)
  return y2k.pieza(c, viva and "led_si" or "led_no", 20, 20, function()
    if not viva then return `<circle cx="10" cy="10" r="4.5" fill="{c.pantalla}" stroke="{c.hondo}"/>` end
    return `<circle cx="10" cy="10" r="9" fill="{c.aguja}" opacity="0.35"/><circle cx="10" cy="10" r="5" fill="{c.aguja}"/><circle cx="9" cy="8.5" r="2" fill="#ffffff"/>`
  end)
end

local function velocidad(b)
  if b >= 1048576 then return (string.format("%.1f MB/s", b / 1048576):gsub("%.", ",")) end
  return `{math.floor(b / 1024 + 0.5)} kB/s`
end

local function texto(valor, x, y, ancho, tam, color, fuente)
  return { x, y, ancho, tam * 1.5, ui.label({ text = valor, fontSize = tam, fontWeight = "bold", fontFamily = fuente, color = color }) }
end

local paso, ultima = 0, ""
function render(baja, sube)
  local c = y2k.colores()
  -- Con tráfico las luces parpadean, cada una a su ritmo.
  local rd = baja > UMBRAL and paso % 3 ~= 0
  local sd = sube > UMBRAL and paso % 2 == 0
  local clave = `{c.huella}|{rd}|{sd}|{velocidad(baja)}|{velocidad(sube)}`
  if clave == ultima then return end
  local piezas = { { 0, 0, W, H, ui.image({ path = caja(c), fit = "contain" }) },
    texto("56K V.90", 28, 19, 140, 13, "#ffffff", "Michroma"),
    y2k.rotulo(`Baja {velocidad(baja)}`, 80, 52, 104, 13, "#ffffff"),
    y2k.rotulo(`Sube {velocidad(sube)}`, 184, 52, 104, 13, "#ffffff") }
  for i, l in { { "ON", true }, { "RD", rd }, { "SD", sd } } do
    local x = 30 + (i - 1) * 62
    table.insert(piezas, { x - 3, 79, 26, 26, ui.image({ path = luz(c, l[2]), fit = "contain" }) })
    table.insert(piezas, texto(l[1], x + 25, 82, 34, 13, "#ffffff"))
  end
  desktopWidget.render(y2k.lienzo(W, H, piezas))
  ultima = clave
end

local ritmo = 1000
function update()
  local s = noctalia.systemStats()
  local red = s and s.net
  local baja, sube = red and red.rxBytesPerSec or 0, red and red.txBytesPerSec or 0
  paso += 1
  render(baja, sube)
  local nuevo = (baja > UMBRAL or sube > UMBRAL) and 500 or 1000
  if nuevo ~= ritmo then ritmo = nuevo; noctalia.setUpdateInterval(nuevo) end
end
noctalia.setUpdateInterval(1000)
