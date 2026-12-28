--!nonstrict
-- Panel de atajos: lee los `hotkey-overlay-title` de config.kdl y sus includes al abrirse.
-- Los binds con el mismo título se muestran en una sola fila.

local DIR = (noctalia.getenv("HOME") or "") .. "/.config/niri/"

local COLUMNAS = {
  { "ventanas" },
  { "espacios", "multimedia" },
  { "apps", "sistema" },
}
local CATEGORIAS = {
  apps = { "Aplicaciones", "apps" },
  ventanas = { "Ventanas", "app-window" },
  espacios = { "Espacios y monitores", "layout-grid" },
  multimedia = { "Capturas y multimedia", "camera" },
  sistema = { "Sistema y Petra", "settings" },
}

-- Primera coincidencia gana, así que «power-off-monitors» va antes que «monitor».
local REGLAS = {
  { "petra", "sistema" }, { "ricing%-profiles", "sistema" }, { '"session"', "sistema" },
  { "power%-off%-monitors", "sistema" }, { "quit;", "sistema" }, { "inhibit", "sistema" },
  { "atajos", "sistema" },
  { "screenshot", "multimedia" }, { "wayscriber", "multimedia" }, { "mrstreamer", "multimedia" },
  { "playerctl", "multimedia" }, { "wpctl", "multimedia" },
  { "spawn", "apps" },
  { "workspace", "espacios" }, { "monitor", "espacios" }, { "overview", "espacios" },
  { "", "ventanas" },
}

local TECLAS = {
  Mod = "Super", Shift = "Mayús", Left = "←", Right = "→", Up = "↑", Down = "↓",
  Slash = "/", Minus = "-", Equal = "=", Comma = ",", Period = ".", BracketLeft = "[", BracketRight = "]",
  Space = "Espacio", Escape = "Esc", Delete = "Supr", Print = "Impr Pant", Home = "Inicio", End = "Fin",
  Page_Up = "Re Pág", Page_Down = "Av Pág",
}

local function categoria(accion)
  accion = string.lower(accion)
  for _, r in ipairs(REGLAS) do
    if r[1] == "" or string.find(accion, r[1]) then return r[2] end
  end
  return "ventanas"
end

local function leer(archivo, grupos)
  local texto = noctalia.readFile(DIR .. archivo)
  if not texto then return end
  local lineas = string.split(texto, "\n")
  for i, l in ipairs(lineas) do
    -- Filtro barato primero: los callbacks de plugins tienen un presupuesto de CPU corto.
    if string.sub(l, 1, 9) == 'include "' then
      leer(string.match(l, '"([^"]+)"'), grupos)
    elseif string.find(l, 'hotkey-overlay-title="', 1, true) then
      local tecla, titulo, accion = string.match(l, '^%s*([%w_+]+)%s[^"]*title="([^"]+)"(.*)$')
      if tecla then
        if not string.find(accion, "}") then accion = accion .. (lineas[i + 1] or "") end
        local cat = categoria(accion)
        local filas = grupos[cat]
        local fila
        for _, f in ipairs(filas) do
          if f.titulo == titulo then fila = f end
        end
        if not fila then
          fila = { titulo = titulo, combos = {} }
          table.insert(filas, fila)
        end
        -- Combos con los mismos modificadores comparten prefijo: «Super» + «← →».
        local mods, ultima = string.match(tecla, "^(.*)%+([^+]+)$")
        mods, ultima = mods or "", ultima or tecla
        local combo
        for _, c in ipairs(fila.combos) do
          if c.mods == mods then combo = c end
        end
        if not combo then
          combo = { mods = mods, finales = {} }
          table.insert(fila.combos, combo)
        end
        table.insert(combo.finales, TECLAS[ultima] or ultima)
      end
    end
  end
end

local function chip(texto)
  return ui.row({ fill = "on_surface/0.10", radius = 6, paddingH = 7, paddingV = 3, align = "center" }, {
    ui.label({ text = texto, fontSize = 14, fontWeight = "medium", color = "on_surface" }),
  })
end

local function teclas(fila)
  local hijos = {}
  for i, c in ipairs(fila.combos) do
    if i > 1 then table.insert(hijos, ui.label({ text = "o", fontSize = 13, color = "on_surface_variant" })) end
    if c.mods ~= "" then
      for _, m in ipairs(string.split(c.mods, "+")) do table.insert(hijos, chip(TECLAS[m] or m)) end
    end
    local f = c.finales
    if #f > 4 then
      table.insert(hijos, chip(f[1] .. " … " .. f[#f]))
    else
      for _, t in ipairs(f) do table.insert(hijos, chip(t)) end
    end
  end
  return ui.row({ gap = 4, align = "center" }, hijos)
end

local function tarjeta(cat, filas)
  local hijos = {
    ui.row({ gap = 8, align = "center" }, {
      ui.glyph({ name = CATEGORIAS[cat][2], size = 16, color = "primary" }),
      ui.label({ text = CATEGORIAS[cat][1], fontSize = 16, fontWeight = "bold", color = "on_surface" }),
    }),
  }
  for _, f in ipairs(filas) do
    table.insert(hijos, ui.row({ gap = 12, align = "center" }, {
      ui.label({ text = f.titulo, fontSize = 15, color = "on_surface", flexGrow = 1, maxLines = 1 }),
      teclas(f),
    }))
  end
  return ui.column({ gap = 9, padding = 14, radius = 15, fill = "on_surface/0.05", align = "stretch" }, hijos)
end

local function render()
  local grupos = {}
  for cat in pairs(CATEGORIAS) do grupos[cat] = {} end
  leer("config.kdl", grupos)

  local columnas = {}
  for _, cats in ipairs(COLUMNAS) do
    local hijos = {}
    for _, cat in ipairs(cats) do
      if #grupos[cat] > 0 then table.insert(hijos, tarjeta(cat, grupos[cat])) end
    end
    table.insert(columnas, ui.column({ gap = 12, flexGrow = 1, width = 535, align = "stretch" }, hijos))
  end

  panel.render(ui.column({ flexGrow = 1, gap = 14, align = "stretch" }, {
    ui.row({ gap = 8, align = "center" }, {
      ui.glyph({ name = "keyboard", size = 20, color = "primary" }),
      ui.label({ text = "Atajos de teclado", fontSize = 18, fontWeight = "bold", color = "on_surface" }),
    }),
    ui.scroll({ flexGrow = 1, padding = 0, align = "stretch" }, {
      ui.row({ gap = 12, align = "start" }, columnas),
    }),
  }))
end

function onOpen(_context)
  render()
end

render()
