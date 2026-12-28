--!nonstrict
-- Piezas comunes del HUD: tarjeta, cabecera y texto atenuado.
local M = {}

M.ANCHO = 386  -- Alineado con la fila de medidores del tema Petra.
M.PAD = 14
M.INTERIOR = M.ANCHO - M.PAD * 2

function M.tarjeta(hijos)
  return ui.column({
    width = M.ANCHO, gap = 10, padding = M.PAD, radius = 14,
    fill = "surface/0.62",  -- Igual que las tarjetas nativas: sin borde, marca violeta en la cabecera.
  }, hijos)
end

-- string.upper solo cambia ASCII: las vocales acentuadas y la eñe se pasan aparte.
local ACENTOS = { ["á"] = "Á", ["é"] = "É", ["í"] = "Í", ["ó"] = "Ó", ["ú"] = "Ú", ["ñ"] = "Ñ", ["ü"] = "Ü" }
function M.mayus(texto)
  local t = string.upper(texto or "")
  for min, may in ACENTOS do t = t:gsub(min, may) end
  return t
end

-- Cabecera tipo HUD: marca violeta, título en mayúsculas y dato a la derecha.
function M.cabecera(glifo, titulo, dato, colorDato)
  return ui.row({ width = M.INTERIOR, gap = 8, align = "center" }, {
    ui.box({ width = 3, height = 16, radius = 2, fill = "primary" }),
    ui.glyph({ name = glifo, size = 16, color = "primary" }),
    ui.label({ text = M.mayus(titulo), fontSize = 11, fontWeight = "bold",
               color = "on_surface_variant", flexGrow = 1 }),
    ui.label({ text = M.mayus(dato), fontSize = 11, color = colorDato or "on_surface_variant" }),
  })
end

function M.tenue(texto, tam)
  return ui.label({ text = texto, fontSize = tam or 12, color = "on_surface_variant",
                    maxWidth = M.INTERIOR, maxLines = 2 })
end

function M.leer(ruta)
  local ok, contenido = pcall(noctalia.readFile, ruta)
  if ok and type(contenido) == "string" then return contenido end
  return nil
end

return M
