--!nonstrict
-- Reproductor de plástico y cromo: carátula en la pantalla redonda, pista y mandos.
local y2k = require("./piezas.luau")
local W, H = 336, 250
local PAUSA, SIGUE = "M2 1h3v10H2zM7 1h3v10H7z", "M3 1l8 5-8 5z"

local pedida, caratula = nil, nil  -- url pedida y archivo local listo
local reintento = nil  -- hora a la que repetir una descarga fallida
local giro = 0  -- grados del disco
local HUNDIDO_MIN = 120  -- ms mínimos con el botón hundido; update() cada 140 lo suelta antes de 400
local hundido, desde = nil, 0  -- nombre del botón hundido y hora (ms) del clic
local ritmo = 1000  -- intervalo de update() vigente
local precargar = {}  -- botones cuyo dibujo hundido ya está escrito en disco

-- Las carátulas descargadas en sesiones anteriores ya no se usan.
for _, f in noctalia.listDir(noctalia.pluginDataDir()) or {} do
  if f:find("^caratula%-") then noctalia.removeFile(`{noctalia.pluginDataDir()}/{f}`) end
end

local function carcasa(c)
  return y2k.pieza(c, "carcasa", W, H, function() return
    `<path d="M115 2C185 2 190 34 246 34h26c40 0 62 26 62 60s-24 62-62 62h-22c-26 0-26 22-52 48-20 22-46 34-83 34C50 238 2 186 2 122S50 2 115 2z" fill="url(#cr)" stroke="{c.filo}"/>`
    .. `<path d="M115 10C180 10 188 42 246 42h26c35 0 54 22 54 52s-20 54-54 54h-24c-28 0-30 24-56 50-18 20-42 32-77 32C56 230 10 180 10 122S56 10 115 10z" fill="url(#pl)" stroke="{c.hondo}"/>`
    .. `<path d="M115 14C176 14 186 47 246 47h26c24 0 42 12 47 32-40-14-92-2-130-14C150 52 60 60 20 92 34 44 70 14 115 14z" fill="url(#lu)"/>`
    .. `<circle cx="115" cy="100" r="82" fill="url(#cr)" stroke="{c.filo}"/>` end)
end

local function pantalla(c)
  return y2k.pieza(c, "pantalla", 150, 150, function()
    local ondas = ""
    for k = 0, 6 do
      local d = ""
      for x = 0, 150, 5 do
        local y = 82 + math.sin(x / (21 + k * 3) + k * 1.3) * (14 + k * 4) * math.sin(x / 150 * math.pi)
        d ..= `{x == 0 and "M" or "L"}{x} {string.format("%.1f", y)}`
      end
      ondas ..= `<path d="{d}" fill="none" stroke="{y2k.mezcla(c.fulgor, c.letra, k / 6)}" stroke-width="2" stroke-opacity="0.6"/>`
    end
    return `<circle cx="75" cy="75" r="75" fill="url(#pa)"/>{ondas}`
  end)
end

-- Disco compacto sin carátula: franjas de luz que giran con él.
local function disco(c)
  return y2k.pieza(c, "disco", 150, 150, function()
    local franjas = ""
    for k, color in { c.reflejo, c.aguja, "#ffffff", c.brillo, c.aguja, "#ffffff" } do
      local a, b = math.rad(k * 60), math.rad(k * 60 + 34)
      franjas ..= string.format('<path d="M75 75L%.1f %.1fA73 73 0 0 1 %.1f %.1fz" fill="%s" opacity="0.5"/>',
        75 + 73 * math.cos(a), 75 + 73 * math.sin(a), 75 + 73 * math.cos(b), 75 + 73 * math.sin(b), color)
    end
    return `<circle cx="75" cy="75" r="73" fill="{c.esfera}"/>{franjas}<g fill="none" stroke="{c.filo}" stroke-opacity="0.22"><circle cx="75" cy="75" r="64"/><circle cx="75" cy="75" r="54"/><circle cx="75" cy="75" r="44"/><circle cx="75" cy="75" r="34"/></g>`
  end)
end

-- Centro del disco: aro transparente y eje de cromo. No gira.
local function eje(c)
  return y2k.pieza(c, "eje", 44, 44, function() return
    `<circle cx="22" cy="22" r="21" fill="{c.esfera}" fill-opacity="0.55" stroke="{c.filo}"/><circle cx="22" cy="22" r="11" fill="url(#cr)" stroke="{c.filo}"/><circle cx="22" cy="22" r="5" fill="{c.pantalla}"/>` end)
end

local function lustre(c)
  return y2k.pieza(c, "lustre", 150, 150, function() return
    `<circle cx="75" cy="75" r="74" fill="none" stroke="{c.pantalla}" stroke-width="2"/><ellipse cx="75" cy="36" rx="58" ry="32" fill="url(#lu)" opacity="0.6"/>` end)
end

local function pedirCaratula(url)
  if url == pedida and not (reintento and os.time() >= reintento) then return end
  pedida, caratula, reintento = url, nil, nil
  if not url or url == "" then return end
  if url:sub(1, 7) == "file://" then
    caratula = noctalia.string.urlDecode(url:sub(8))
    return
  end
  local suma = 5381
  for i = 1, #url do suma = (suma * 33 + url:byte(i)) % 4294967296 end
  -- Dos nombres alternos bastarían, pero la huella evita mostrar la carátula anterior.
  local destino = `{noctalia.pluginDataDir()}/caratula-{suma}`
  noctalia.download(url, destino, function(ok)
    if ok and pedida == url then caratula = destino; render() return end
    noctalia.removeFile(destino)
    if pedida == url then reintento = os.time() + 20 end
  end)
end

-- Un clic, una acción. Mientras el botón sigue hundido se ignoran más clics. El botón vuelve solo: un intervalo
-- corto temporal de update() lo suelta entre 120 y 400 ms después.
local function mandar(accion, nombre)
  return function()
    if hundido then return end
    y2k.suena("boton")
    hundido, desde = nombre, noctalia.nowMs()
    render()
    ritmo = 140
    noctalia.setUpdateInterval(ritmo)
    noctalia.runAsync({ "noctalia", "msg", "media", accion }, function() if not hundido then render() end end)
  end
end

local function reloj(ms)
  local s = math.floor((ms or 0) / 1000)
  return string.format("%d:%02d", s // 60, s % 60)
end

local function linea(valor, y, tam, peso, color)
  return { 203, y, 116, tam * 1.5, ui.label({ text = valor, fontSize = tam, fontWeight = peso, color = color, maxWidth = 116, maxLines = 1 }) }
end

function render()
  local c = y2k.colores()
  local m = noctalia.mediaPlayer()
  local suena = m ~= nil and m.status == "Playing"
  local anterior = caratula
  pedirCaratula(m and m.artUrl)
  if anterior and anterior ~= caratula and anterior:sub(1, #noctalia.pluginDataDir() + 10) == noctalia.pluginDataDir() .. "/caratula-" then noctalia.removeFile(anterior) end
  local piezas = {
    { 0, 0, W, H, ui.image({ path = carcasa(c), fit = "contain" }) },
    { 40, 25, 150, 150, ui.image({ path = pantalla(c), fit = "contain" }) },
  }
  if caratula then
    table.insert(piezas, { 42, 27, 146, 146, ui.image({ path = caratula, fit = "cover", radius = 73, rotation = giro }) })
  elseif m then
    table.insert(piezas, { 42, 27, 146, 146, ui.image({ path = disco(c), fit = "contain", rotation = giro }) })
  end
  if m then table.insert(piezas, { 93, 78, 44, 44, ui.image({ path = eje(c), fit = "contain" }) }) end
  table.insert(piezas, { 40, 25, 150, 150, ui.image({ path = lustre(c), fit = "contain" }) })
  local titulo = m and (m.title ~= "" and m.title or "Sin título") or "Sin música"
  table.insert(piezas, linea(titulo, 76, 14, "bold", "#ffffff"))
  table.insert(piezas, linea(m and table.concat(m.artists, ", ") or "", 100, 12, "normal", "#ffffff"))
  if m and m.lengthMs > 0 then
    table.insert(piezas, linea(`{reloj(m.positionMs)} / {reloj(m.lengthMs)}`, 120, 12, "normal", "#ffffff"))
  end
  local function boton(x, y, lado, nombre, simbolo, accion, ayuda)
    local estado = hundido == nombre and "hundido" or nil
    table.insert(piezas, { x, y, lado, lado, ui.image({ path = y2k.gema(c, nombre, lado, simbolo, estado), fit = "contain",
                                                      onClick = mandar(accion, nombre), tooltip = ayuda }) })
    precargar[nombre] = { lado, simbolo }
  end
  boton(50, 176, 36, "anterior", "M1 1h2v10H1zM11 1v10L4 6z", "previous", "Anterior")
  boton(92, 182, 48, suena and "pausa" or "sigue", suena and PAUSA or SIGUE, "toggle", suena and "Pausar" or "Reproducir")
  boton(146, 176, 36, "siguiente", "M9 1h2v10H9zM1 1v10l7-5z", "next", "Siguiente")
  desktopWidget.render(y2k.lienzo(W, H, piezas))
end

-- Escribe, de uno en uno, los dibujos hundidos que aún no existen: Noctalia carga las imágenes en segundo plano y no
-- reintenta una ruta que falló, así que el dibujo tiene que estar antes del clic.
local function precarga(c)
  for nombre, d in precargar do
    if not noctalia.fileExists(y2k.ruta(c, `{nombre}-hundido`)) then
      y2k.gema(c, nombre, d[1], d[2], "hundido")
      return
    end
  end
end

-- El disco gira a 5 fps solo mientras suena y con corriente; parado, se repinta al cambiar la pista, el estado o la paleta.
local ultima = ""
function update()
  local m = noctalia.mediaPlayer()
  local suena = m ~= nil and m.status == "Playing"
  local clave = `{m and m.status}|{m and m.title}|{m and m.artUrl}|{y2k.colores().huella}`
  local gira = suena and not y2k.bateria()
  if gira then giro = (giro + 6) % 360 end
  if hundido and noctalia.nowMs() - desde >= HUNDIDO_MIN then
    hundido = nil
    ultima = nil  -- fuerza el repintado de abajo, aunque no suene
  end
  if suena or clave ~= ultima or (reintento and os.time() >= reintento) then
    render()
    ultima = clave  -- después: si el dibujo se corta por tiempo, se repite
  end
  if not hundido then precarga(y2k.colores()) end
  local nuevo = hundido and 140 or (gira and 200 or 1000)
  if nuevo ~= ritmo then ritmo = nuevo; noctalia.setUpdateInterval(nuevo) end
end
y2k.cargarSonidos({ "boton" })
noctalia.setUpdateInterval(1000)
