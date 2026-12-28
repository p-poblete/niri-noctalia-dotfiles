--!nonstrict
-- Medidores de CPU y memoria y reloj analógico con agujas reales.
local y2k = require("./piezas.luau")
local W, H = 344, 232

local function fondo(c)
  local function medidor(x, y, r, nombre)
    return `<g transform="translate({x} {y})"><circle r="{r}" fill="url(#cr)" stroke="{c.filo}"/><circle r="{r * 0.86}" fill="url(#pa)"/>`
      .. `<g transform="scale({r / 60})" fill="none" stroke-width="6" stroke-dasharray="3 1.5">`
      .. `<path d="M-34.6 20A40 40 0 1 1 34.6 20" stroke="{c.letra}"/><path d="M28.3 -28.3A40 40 0 0 1 34.6 20" stroke="{y2k.mezcla(c.alarma, "#ffffff", 0.25)}"/></g></g>`
  end
  return y2k.pieza(c, "esferas", W, H, function()
    local marcas = ""
    for i = 0, 11 do
      marcas ..= `<path d="M0 -68v{i % 3 == 0 and 11 or 5}" transform="rotate({i * 30})"/>`
    end
    return medidor(122, 178, 46) .. medidor(72, 74, 66)
    .. `<g transform="translate(254 88)"><circle r="86" fill="url(#cr)" stroke="{c.filo}"/><circle r="74" fill="url(#es)" stroke="{c.filo}"/><g stroke="{c.tinta}" stroke-width="2.5">{marcas}</g><rect x="22" y="-12" width="28" height="24" rx="4" fill="url(#pa)" stroke="{c.filo}"/></g>` end)
end

-- Cristal sobre las agujas: ejes y brillo superior.
local function cristal(c)
  return y2k.pieza(c, "cristal", W, H, function() return
    `<g transform="translate(72 74) scale(1.1)"><circle r="6" fill="url(#cr)" stroke="{c.filo}"/><path d="M-48 -6A48 48 0 0 1 48 -6Q0 14 -48 -6" fill="url(#lu)" opacity="0.42"/></g>`
    .. `<g transform="translate(122 178) scale(0.767)"><circle r="6" fill="url(#cr)" stroke="{c.filo}"/><path d="M-48 -6A48 48 0 0 1 48 -6Q0 14 -48 -6" fill="url(#lu)" opacity="0.42"/></g>`
    .. `<g transform="translate(254 88)"><circle r="5" fill="url(#cr)" stroke="{c.filo}"/><path d="M-70 -8A70 70 0 0 1 70 -8Q0 22 -70 -8" fill="url(#lu)" opacity="0.5"/></g>` end)
end

-- Aguja dibujada en vertical dentro de un cuadrado: al girarlo, gira sobre su centro.
local function aguja(c, nombre, trazo)
  return y2k.pieza(c, nombre, 160, 160, function() return `<g transform="translate(80 80)" stroke-linecap="round">{trazo}</g>` end)
end

local function girada(ruta, x, y, lado, grados)
  return { x - lado / 2, y - lado / 2, lado, lado, ui.image({ path = ruta, fit = "contain", rotation = grados }) }
end

local texto = y2k.rotulo

function render()
  local c = y2k.colores()
  local s = noctalia.systemStats()
  local cpu = s and s.cpu and s.cpu.usagePercent or 0
  local ram = s and s.ram and s.ram.usagePercent or 0
  local t = os.date("*t")
  local medida = aguja(c, "aguja", `<path d="M-5 0L0 -76 5 0z" fill="{c.aguja}"/>`)
  desktopWidget.render(y2k.lienzo(W, H, {
    { 0, 0, W, H, ui.image({ path = fondo(c), fit = "contain" }) },
    girada(medida, 72, 74, 88, -120 + cpu * 2.4),
    girada(medida, 122, 178, 61, -120 + ram * 2.4),
    girada(aguja(c, "hora", `<path d="M0 12V-52" stroke="{c.tinta}" stroke-width="7"/>`), 254, 88, 130, (t.hour % 12) * 30 + t.min / 2),
    girada(aguja(c, "minuto", `<path d="M0 14V-70" stroke="{c.tinta}" stroke-width="4.5"/>`), 254, 88, 134, t.min * 6),
    girada(aguja(c, "segundo", `<path d="M0 18V-72" stroke="{c.alarma}" stroke-width="2"/>`), 254, 88, 134, t.sec * 6),
    { 0, 0, W, H, ui.image({ path = cristal(c), fit = "contain" }) },
    -- Los textos van sobre el cristal: debajo, el brillo blanco se los come.
    texto("CPU", 72, 44, 60, 11, c.letra), texto(`{math.floor(cpu + 0.5)}%`, 72, 96, 60, 16, "#ffffff"),
    texto("RAM", 122, 157, 60, 10, c.letra), texto(`{math.floor(ram + 0.5)}%`, 122, 190, 50, 13, "#ffffff"),
    texto(tostring(t.day), 290, 79, 28, 12, c.letra),
  }))
end

function update() render() end
noctalia.setUpdateInterval(1000)
