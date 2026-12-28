--!nonstrict
-- Cromo, plástico y cristal calculados desde la paleta de Noctalia. Las piezas son SVG que se
-- guardan en la carpeta de datos con la huella de los colores: al cambiar la paleta cambia el
-- nombre y la imagen se recarga sola.
local M = {}

local function canales(c)
  return tonumber(c:sub(2, 3), 16), tonumber(c:sub(4, 5), 16), tonumber(c:sub(6, 7), 16)
end

function M.mezcla(a, b, t)
  local r1, g1, b1 = canales(a)
  local r2, g2, b2 = canales(b)
  local function m(x, y) return math.floor(x + (y - x) * t + 0.5) end
  return string.format("#%02x%02x%02x", m(r1, r2), m(g1, g2), m(b1, b2))
end

local function luz(c)
  local function lineal(v)
    v = v / 255
    return v <= 0.04045 and v / 12.92 or ((v + 0.055) / 1.055) ^ 2.4
  end
  local r, g, b = canales(c)
  return 0.2126 * lineal(r) + 0.7152 * lineal(g) + 0.0722 * lineal(b)
end

local BLANCO, NEGRO = "#ffffff", "#000000"

-- Colores derivados. El plástico se oscurece hasta que el texto blanco llega a 4.5:1.
function M.colores()
  local s = noctalia.getColor("surface") or "#d8dee4"
  local p = noctalia.getColor("primary") or "#808080"
  local plastico = p
  while 1.05 / (luz(plastico) + 0.05) < 4.5 do plastico = M.mezcla(plastico, NEGRO, 0.06) end
  local c = {
    tinta = M.mezcla(plastico, NEGRO, 0.78),
    filo = M.mezcla(M.mezcla(s, plastico, 0.35), NEGRO, 0.45),
    cromo = { M.mezcla(s, BLANCO, 0.95), M.mezcla(s, NEGRO, 0.22), M.mezcla(s, BLANCO, 0.75),
              M.mezcla(s, NEGRO, 0.50), M.mezcla(s, NEGRO, 0.12), M.mezcla(s, BLANCO, 0.95) },
    esfera = M.mezcla(s, BLANCO, 0.88), reflejo = M.mezcla(p, BLANCO, 0.62),
    plastico = plastico, hondo = M.mezcla(plastico, NEGRO, 0.45), brillo = M.mezcla(p, BLANCO, 0.68),
    pantalla = M.mezcla(plastico, NEGRO, 0.88), fulgor = M.mezcla(plastico, BLANCO, 0.12),
    letra = M.mezcla(p, BLANCO, 0.82),
    aguja = M.mezcla(noctalia.getColor("tertiary") or p, BLANCO, 0.45),
    alarma = noctalia.getColor("error") or "#d03030",
  }
  c.huella = (s .. p .. c.aguja .. c.alarma):gsub("#", "")
  return c
end

local function parada(d, color, op)
  return `<stop offset="{d}" stop-color="{color}" stop-opacity="{op or 1}"/>`
end

function M.definiciones(c)
  local k = c.cromo
  return `<defs><linearGradient id="cr" x1="0" y1="0" x2="0" y2="1">`
    .. parada(0, k[1]) .. parada(0.25, k[2]) .. parada(0.48, k[3]) .. parada(0.55, k[4]) .. parada(0.8, k[5]) .. parada(1, k[6])
    .. `</linearGradient><radialGradient id="pa" cx="0.5" cy="1" r="0.95">`
    .. parada(0, c.fulgor) .. parada(0.55, M.mezcla(c.fulgor, c.pantalla, 0.72)) .. parada(1, c.pantalla)
    .. `</radialGradient><radialGradient id="es" cx="0.5" cy="1" r="0.9">`
    .. parada(0, c.reflejo) .. parada(0.6, c.esfera) .. parada(1, BLANCO)
    .. `</radialGradient><linearGradient id="lu" x1="0" y1="0" x2="0" y2="1">`
    .. parada(0, BLANCO, 0.85) .. parada(1, BLANCO, 0.06)
    .. `</linearGradient><linearGradient id="pl" x1="0" y1="0" x2="0" y2="1">`
    .. parada(0, c.brillo) .. parada(0.35, c.plastico) .. parada(0.8, c.hondo) .. parada(1, c.brillo)
    .. `</linearGradient><radialGradient id="ge" cx="0.5" cy="1.05" r="0.95">`
    .. parada(0, c.brillo) .. parada(0.6, c.plastico) .. parada(1, c.hondo)
    .. `</radialGradient><radialGradient id="ha">` .. parada(0, c.aguja, 0.55) .. parada(1, c.aguja, 0) .. `</radialGradient></defs>`
end

local hechas = {}  -- nombre -> ruta vigente

-- Noctalia carga las imágenes en segundo plano y no reintenta una ruta que falló: si se borra el dibujo de
-- una paleta de paso y la paleta vuelve, la pieza queda invisible. Por eso los dibujos se conservan (unos 60 KB
-- por paleta) y solo se limpian, al estrenar un nombre, si ya hay muchos.
local MAX = 40
local function limpiar(nombre, vigente)
  local dir = noctalia.pluginDataDir()
  local viejos = {}
  local patron = "^" .. (nombre:gsub("%-", "%%-")) .. "%-v%d+%-.*%.svg$"
  for _, f in noctalia.listDir(dir) or {} do
    if f:find(patron) and `{dir}/{f}` ~= vigente then table.insert(viejos, `{dir}/{f}`) end
  end
  if #viejos < MAX then return end
  for _, f in viejos do noctalia.removeFile(f) end
end

function M.ruta(c, nombre) return `{noctalia.pluginDataDir()}/{nombre}-v5-{c.huella}.svg` end

-- Guarda el dibujo (si no existe) y devuelve su ruta. `cuerpo` es una función: solo se evalúa si hay que escribir.
function M.pieza(c, nombre, w, h, cuerpo)
  local ruta = M.ruta(c, nombre)
  if hechas[nombre] ~= ruta then
    if not hechas[nombre] then limpiar(nombre, ruta) end
    if not noctalia.fileExists(ruta) then
      noctalia.writeFile(ruta, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 2}" height="{h * 2}">`
        .. M.definiciones(c) .. cuerpo() .. "</svg>")
    end
    hechas[nombre] = ruta
  end
  return ruta
end

-- Botón de gel redondo con su símbolo (ruta SVG en una rejilla de 12 × 12). `estado`: nil, "hundido" (pulsado) o "luz" (ratón encima).
function M.gema(c, nombre, lado, simbolo, estado)
  local r = lado / 2
  local e = lado * 0.42 / 12
  local n = estado and `{nombre}-{estado}` or nombre
  return M.pieza(c, n, lado, lado, function()
    local cromo = `<circle cx="{r}" cy="{r}" r="{r - 0.5}" fill="url(#cr)" stroke="{c.filo}"/>`
    local glifo = function(dy) return `<g transform="translate({r - 6 * e} {r - 6 * e + dy}) scale({e})" fill="#fff"><path d="{simbolo}"/></g>` end
    if estado == "hundido" then  -- sin brillo, más oscuro y el símbolo baja un poco
      return cromo .. `<circle cx="{r}" cy="{r + lado * 0.03}" r="{r * 0.84}" fill="{c.hondo}" stroke="{c.hondo}"/>`
        .. `<circle cx="{r}" cy="{r + lado * 0.03}" r="{r * 0.78}" fill="url(#ge)" opacity="0.45"/>` .. glifo(lado * 0.03)
    end
    return cromo .. `<circle cx="{r}" cy="{r}" r="{r * 0.84}" fill="url(#ge)" stroke="{c.hondo}"/>`
      .. `<ellipse cx="{r}" cy="{r * 0.62}" rx="{r * 0.62}" ry="{r * 0.40}" fill="url(#lu)"/>`
      .. (estado == "luz" and `<circle cx="{r}" cy="{r}" r="{r}" fill="url(#ha)"/><ellipse cx="{r}" cy="{r * 0.62}" rx="{r * 0.62}" ry="{r * 0.40}" fill="url(#lu)"/>` or "")
      .. glifo(0)
  end)
end

-- Sonidos del plugin (carpeta sonidos/). Cada script es un proceso aparte: cada uno los carga y lee el ajuste `sonidos`.
local cargados = {}
function M.cargarSonidos(nombres)
  for _, n in nombres do
    noctalia.sound.load(n, `sonidos/{n}.wav`, function(ok) cargados[n] = ok end)
  end
end
function M.suena(n)
  if noctalia.getConfig("sonidos") == false or not cargados[n] then return end
  noctalia.sound.play(n)
end

-- Con batería las animaciones se quedan quietas.
function M.bateria()
  local red = noctalia.readFile("/sys/class/power_supply/AC/online")
  return red ~= nil and red:sub(1, 1) == "0"
end

-- Texto centrado en x. La etiqueta ignora su ancho en Noctalia: quien centra es la fila.
function M.rotulo(valor, x, y, ancho, tam, color, fuente)
  return { x - ancho / 2, y, ancho, tam * 1.5, ui.row({ justify = "center", align = "center", gap = 0, padding = 0 }, {
    ui.label({ text = valor, fontSize = tam, fontWeight = "bold", fontFamily = fuente, color = color }) }) }
end

-- Lienzo con posiciones absolutas: cada pieza es { x, y, ancho, alto, nodo }.
-- La columna apila; el desplazamiento deshace la pila y coloca cada pieza en su sitio.
function M.lienzo(w, h, piezas)
  local hijos, pila = {}, 0
  for _, p in piezas do
    local nodo = p[5]
    nodo.props.width, nodo.props.height = p[3], p[4]
    nodo.props.translateX = p[1]
    nodo.props.translateY = p[2] - pila
    pila += p[4]
    table.insert(hijos, nodo)
  end
  return ui.column({ width = w, height = h, gap = 0, padding = 0, align = "start", justify = "start" }, hijos)
end

return M
