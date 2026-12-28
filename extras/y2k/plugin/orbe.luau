--!nonstrict
-- Botón de inicio de la consola: abre el lanzador; con el botón derecho, el centro de control.
-- Con el ratón encima se ilumina; sin ratón no repinta.
local y2k = require("./piezas.luau")
local SIMBOLO = "M1 1h4v4H1zM7 1h4v4H7zM1 7h4v4H1zM7 7h4v4H7z"
local encima = false

function render()
  local c = y2k.colores()
  barWidget.render(ui.row({ align = "center" }, {
    ui.image({ path = y2k.gema(c, "orbe", 48, SIMBOLO, encima and "luz" or nil), width = 48, height = 48, fit = "contain", onHover = "alPasar" }),
  }))
  barWidget.setTooltip("Aplicaciones")
end

-- Solo se repinta si cambia la paleta o el ratón entra o sale.
function alPasar(estado)
  local ahora = estado == "true"
  if ahora ~= encima then encima = ahora; render() end
end

local ultima
function update()
  local c = y2k.colores()
  if c.huella ~= ultima then render(); ultima = c.huella end
  y2k.gema(c, "orbe", 48, SIMBOLO, "luz")  -- escribe la imagen iluminada antes de que haga falta (una vez por paleta)
end
function onClick() y2k.suena("orbe"); noctalia.runAsync({ "noctalia", "msg", "panel-toggle", "launcher" }) end
function onRightClick() noctalia.runAsync({ "noctalia", "msg", "panel-toggle", "control-center" }) end

y2k.cargarSonidos({ "orbe" })
render()
noctalia.setUpdateInterval(2000)
