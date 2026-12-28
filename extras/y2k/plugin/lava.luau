--!nonstrict
-- Lámpara de lava: cuanto más caliente está la CPU, más rápido sube la cera.
local y2k = require("./piezas.luau")
local trazos = require("./lava_trazos.luau")
local W, H = 112, 264
local function vidrio(c)
  return y2k.pieza(c, "lava_vidrio", W, H, function() return
    -- Resplandor de la bombilla alrededor y dentro del vidrio.
    `<ellipse cx="56" cy="140" rx="56" ry="118" fill="url(#ha)"/><path d="M40 30H72L94 206H18z" fill="url(#pa)" stroke="{c.filo}"/>`
    .. `<path d="M40 30H72L94 206H18z" fill="{c.plastico}" opacity="0.45"/><ellipse cx="56" cy="176" rx="34" ry="62" fill="url(#ha)"/>`
    .. `<path d="M20 190H92L94 206H18z" fill="{c.aguja}"/><ellipse cx="56" cy="190" rx="36" ry="9" fill="{c.aguja}"/>` end)
end

local function metal(c)
  return y2k.pieza(c, "lava_metal", W, H, function() return
    `<path d="M47 33L54 33L46 200L30 200z" fill="url(#lu)" opacity="0.45"/>`
    .. `<path d="M46 4Q56 -1 66 4L74 34H38z" fill="url(#cr)" stroke="{c.hondo}" stroke-width="2"/>`
    .. `<path d="M16 202H96L80 232L98 260H14L32 232z" fill="url(#cr)" stroke="{c.hondo}" stroke-width="2"/><path d="M32 232H80" stroke="{c.filo}"/>`
    .. `<circle cx="56" cy="246" r="7" fill="url(#ge)" stroke="{c.hondo}"/><ellipse cx="56" cy="243" rx="4.5" ry="2.5" fill="url(#lu)"/>` end)
end

-- La cera son metabolas calculadas fuera (extras/y2k/generar_lava.py): N contornos en bucle sin colores.
-- Cada fotograma es un SVG propio, escrito con la paleta la primera vez que hace falta. Para no agotar el
-- presupuesto de CPU se escribe como mucho uno por actualización, y no hay listDir: los nombres salen de
-- una lista corta de paletas recientes. Mientras faltan, se sigue mostrando el último válido.
local N, DX, DY, DW, DH = trazos.n, trazos.caja[1], trazos.caja[2], trazos.caja[3], trazos.caja[4]
local DIR = noctalia.pluginDataDir()
local DIBUJO = `{trazos.id}b`  -- cambiar la letra al cambiar el degradado: los dibujos ya escritos no se rehacen
local LISTA, RECIENTES = `{DIR}/lava_paletas.txt`, 3

local function ruta(huella, k) return `{DIR}/lava_cera-v{DIBUJO}-{huella}-{string.format("%02d", k)}.svg` end

local function cera(c, k)
  local m = y2k.mezcla
  -- Volumen sin bordes duros: la cera es más clara y caliente abajo, más honda arriba; encima, el mismo
  -- contorno con un degradado horizontal (honda en los bordes, un brillo suave a la izquierda del centro).
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="{DX} {DY} {DW} {DH}" width="{DW * 2}" height="{DH * 2}">`
    .. `<defs><linearGradient id="ce" gradientUnits="userSpaceOnUse" x1="0" y1="30" x2="0" y2="206">`
    .. `<stop offset="0" stop-color="{m(c.aguja, c.hondo, 0.6)}"/><stop offset="0.5" stop-color="{m(c.aguja, c.hondo, 0.2)}"/>`
    .. `<stop offset="0.8" stop-color="{m(c.aguja, "#ffffff", 0.15)}"/><stop offset="1" stop-color="{m(c.aguja, "#ffffff", 0.65)}"/></linearGradient>`
    .. `<linearGradient id="vo" gradientUnits="userSpaceOnUse" x1="22" y1="0" x2="90" y2="0">`
    .. `<stop offset="0" stop-color="{c.hondo}" stop-opacity="0.6"/><stop offset="0.3" stop-color="#ffffff" stop-opacity="0.45"/>`
    .. `<stop offset="0.55" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="{c.hondo}" stop-opacity="0.7"/>`
    .. `</linearGradient></defs>`
    .. `<path d="{trazos.cuerpo[k + 1]}" fill="url(#ce)" fill-rule="evenodd"/>`
    .. `<path d="{trazos.cuerpo[k + 1]}" fill="url(#vo)" fill-rule="evenodd" stroke="{c.hondo}" stroke-opacity="0.22" stroke-width="3"/>`
    .. `<path d="{trazos.cuerpo[k + 1]}" fill="none" stroke="{c.hondo}" stroke-opacity="0.45" stroke-width="1"/></svg>`
end

local existe = {}   -- ruta -> ya está escrita
local escrito = false
local function hay(r)
  if existe[r] then return true end
  existe[r] = noctalia.fileExists(r)
  return existe[r]
end

-- Devuelve la ruta del fotograma k si existe; si falta lo escribe, pero solo uno por actualización.
local function asegurar(c, k)
  local r = ruta(c.huella, k)
  if hay(r) then return r end
  if escrito then return nil end
  escrito = true
  noctalia.writeFile(r, cera(c, k))
  existe[r] = noctalia.fileExists(r)
  return existe[r] and r or nil
end

local vis, oculta, lado, cur = nil, nil, 1, 0   -- ruta visible, ruta precargada, nodo visible (1 o 2), fotograma

-- Paletas recientes (la actual primero). Las que se salen de la lista se borran poco a poco, nunca el dibujo
-- que se está mostrando; las recientes se conservan porque Noctalia no reintenta una ruta que falló.
local recientes, borrar, porGuardar = {}, {}, false
for linea in (noctalia.readFile(LISTA) or ""):gmatch("[^\n]+") do table.insert(recientes, linea) end
local function registrar(huella)
  local clave = `{DIBUJO}-{huella}`
  if recientes[1] == clave then return end
  for i, v in recientes do if v == clave then table.remove(recientes, i) break end end
  table.insert(recientes, 1, clave)
  -- Si vuelve una paleta que se estaba borrando, se conserva lo que quede de ella; lo que falte se reescribe.
  for i = #borrar, 1, -1 do if borrar[i]:find(`-v{clave}-`, 1, true) then table.remove(borrar, i) end end
  while #recientes > RECIENTES do
    local viejo = table.remove(recientes)
    for k = 0, N - 1 do table.insert(borrar, `{DIR}/lava_cera-v{viejo}-{string.format("%02d", k)}.svg`) end
  end
  porGuardar = true
end

-- La lista se guarda al acabar de borrar: si el plugin se reinicia a medias, la paleta vieja sigue en ella y se retoma.
local function barrer()
  for _ = 1, math.min(8, #borrar) do
    local r = table.remove(borrar)
    if r == vis or r == oculta then table.insert(borrar, 1, r)
    else noctalia.removeFile(r); existe[r] = nil end
  end
  if porGuardar and #borrar == 0 then porGuardar = false; noctalia.writeFile(LISTA, table.concat(recientes, "\n")) end
end

local pend = 0                                   -- fotogramas que el reloj debe a la animación
local function paso(c, mover)
  local k = mover and (cur + 1) % N or cur
  local d = asegurar(c, k)
  if not d then return end
  if vis == nil then
    vis, oculta, cur = d, d, k
  elseif d == oculta and d ~= vis then
    -- Ya estaba cargada en el nodo oculto: basta intercambiar, sin parpadeo.
    vis, oculta, lado = d, vis, 3 - lado
    if k ~= cur then pend -= 1 end
    cur = k
  elseif d ~= vis and d ~= oculta then
    oculta = d  -- primero se precarga oculta; se muestra en la siguiente actualización
    return
  end
  -- Nodo oculto: el fotograma siguiente, para que el cambio no tenga que cargar nada.
  local p = asegurar(c, (cur + 1) % N)
  oculta = p or oculta
end

local function render(calor, c)
  local a, b = vis, oculta or vis
  if lado == 2 then a, b = oculta or vis, vis end
  local nodo = function(r, visible) return { DX, DY, DW, DH, ui.image({ path = r, fit = "stretch", opacity = visible and 1 or 0.02 }) } end
  local capas = { { 0, 0, W, H, ui.image({ path = vidrio(c), fit = "contain" }) } }
  if vis then table.insert(capas, nodo(a, lado == 1)); table.insert(capas, nodo(b, lado == 2)) end
  table.insert(capas, { 0, 0, W, H, ui.image({ path = metal(c), fit = "contain", tooltip = calor and `CPU a {math.floor(calor + 0.5)} °C` or "CPU" }) })
  desktopWidget.render(y2k.lienzo(W, H, capas))
end

-- 4 fps: con la cera ya escrita, cada actualización avanza como mucho un fotograma. Con batería, la lámpara se queda quieta.
local CADA, QUIETA = 250, 5000
local ritmo = CADA
local ultimo = nil
function update()
  local s = noctalia.systemStats()
  local calor = s and s.cpu and s.cpu.tempC
  local nuevo = y2k.bateria() and QUIETA or CADA
  local c = y2k.colores()
  escrito = false
  registrar(c.huella)
  -- De 45 °C (una vuelta cada 40 s) a 90 °C (cada 10 s).
  if nuevo == CADA then pend = math.min(pend + N * (CADA / 1000) * (0.16 + 0.47 * math.clamp(((calor or 45) - 45) / 45, 0, 1)) / (2 * math.pi), 1.9) end
  paso(c, pend >= 1)
  barrer()
  local clave = `{vis}|{oculta}|{lado}|{calor and math.floor(calor + 0.5)}|{c.huella}`
  if clave ~= ultimo then ultimo = clave; render(calor, c) end
  if nuevo ~= ritmo then ritmo = nuevo; noctalia.setUpdateInterval(nuevo) end
end
noctalia.setUpdateInterval(CADA)
