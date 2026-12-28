--!nonstrict
-- Tareas pendientes de Obsidian (líneas «- [ ]»), sin enlaces wiki ni código.
local hud = require("./hud.luau")

local function limpiar(t)
  t = t:gsub("%s+—%s.*$", "")  -- Solo el título: enlaces y notas tras «—» sobran en el HUD.
  t = t:gsub("%[%[([^%]|]+)|([^%]]+)%]%]", "%2")
  t = t:gsub("%[%[([^%]]+)%]%]", "%1")
  t = t:gsub("`[^`]*`", "")
  t = t:gsub("%s+—%s*$", "")
  return noctalia.string.trim(t)
end

function render()
  local archivo = noctalia.getConfig("archivo") or "~/Documentos/Obsidian Vault/Tareas.md"
  local maximo = tonumber(noctalia.getConfig("maximo")) or 6
  local texto = hud.leer(noctalia.expandPath(archivo))
  local pendientes = {}
  if texto then
    for linea in texto:gmatch("[^\n]+") do
      local tarea = linea:match("^%s*[-*] %[ %] (.+)$")
      if tarea then table.insert(pendientes, limpiar(tarea)) end
    end
  end

  local hijos = { hud.cabecera("checklist", "Tareas", texto and `{#pendientes} PENDIENTES` or "SIN ARCHIVO") }
  for i = 1, math.min(maximo, #pendientes) do
    table.insert(hijos, ui.row({ width = hud.INTERIOR, gap = 8, align = "start" }, {
      ui.label({ text = string.format("%02d", i), fontSize = 11, color = "primary" }),
      ui.label({ text = pendientes[i], fontSize = 12, color = "on_surface",
                 maxWidth = hud.INTERIOR - 26, maxLines = 1 }),
    }))
  end
  if #pendientes > maximo then
    table.insert(hijos, hud.tenue(`+{#pendientes - maximo} más en Obsidian`, 11))
  end
  desktopWidget.render(hud.tarjeta(hijos))
end

function update()
  render()
end

noctalia.setUpdateInterval(60000)
