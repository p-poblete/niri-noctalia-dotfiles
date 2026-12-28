--!nonstrict
-- Agenda: hoy, mañana y próximos avisos programados por P.E.T.R.A. (temporizadores de systemd).
-- Los lee con `avisos.py --json` del proyecto del asistente.
local hud = require("./hud.luau")

local DIAS = { "DOM", "LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB" }
local MESES = { "ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC" }

local avisos = nil  -- nil = aún sin leer
local consultando = false
local fallo = false

local function consultar()
  if consultando then return end
  consultando = true
  local proyecto = noctalia.expandPath(noctalia.getConfig("proyecto") or "~/Proyectos/Personales/Petra")
  -- Forma de argumentos: una ruta con comillas no rompe nada (sin shell).
  noctalia.runAsync({ proyecto .. "/.venv/bin/python", proyecto .. "/avisos.py", "--json" }, function(r)
    consultando = false
    local ok, datos = pcall(noctalia.json.decode, r.stdout or "")
    if r.exitCode == 0 and ok and type(datos) == "table" and type(datos.avisos) == "table" then
      avisos, fallo = datos.avisos, false
    else
      fallo = true  -- distinguir «sin avisos» de «no se pudieron leer»
      noctalia.log("agenda: avisos.py falló: " .. tostring(r.stderr or ""):sub(1, 200))
    end
    render()
  end)
end

local function fecha(t)
  return `{DIAS[t.wday]} {t.day} {MESES[t.month]}`
end

-- Máximo de avisos a la vista: la tarjeta crece desde su centro y no debe pisar clima ni tareas.
local MAX_FILAS = 3

local function seccion(titulo, lista, vacio, cupo)
  local filas = {
    ui.row({ width = hud.INTERIOR, gap = 8, align = "center" }, {
      ui.label({ text = titulo, fontSize = 12, fontWeight = "bold", color = "primary" }),
      ui.separator({ flexGrow = 1 }),
    }),
  }
  if #lista == 0 then
    table.insert(filas, hud.tenue(vacio, 11))
  end
  for i, a in lista do
    if i > cupo then break end
    table.insert(filas, ui.row({ width = hud.INTERIOR, gap = 10, align = "center" }, {
      ui.label({ text = a.hora or "--:--", fontSize = 13, fontWeight = "bold", color = "on_surface" }),
      ui.label({ text = (a.mensaje ~= "" and a.mensaje) or "Aviso", fontSize = 12, color = "on_surface",
                 maxWidth = hud.INTERIOR - 60, maxLines = 1, flexGrow = 1 }),
    }))
  end
  return filas
end

function render()
  local hoy = os.date("*t")
  local hijos = { hud.cabecera("calendar", "Agenda", fecha(hoy)) }
  if fallo then
    table.insert(hijos, hud.tenue("No pude leer los avisos de Petra.", 11))
  elseif avisos == nil then
    table.insert(hijos, hud.tenue("Leyendo avisos…", 11))
  else
    local grupos = { hoy = {}, ["mañana"] = {}, otros = {} }
    for _, a in avisos do
      table.insert(grupos[a.dia] or grupos.otros, a)
    end
    local manana = os.date("*t", os.time() + 86400)
    local cupo = MAX_FILAS
    local function anadir(titulo, lista, vacio)
      if cupo == 0 and #lista > 0 then return end  -- sin sitio: lo cuenta «+N más»
      for _, f in seccion(titulo, lista, vacio, cupo) do table.insert(hijos, f) end
      cupo = math.max(0, cupo - #lista)
    end
    anadir("Hoy", grupos.hoy, "Sin avisos. Pídele a Petra «avísame a las…».")
    anadir("Mañana · " .. fecha(manana), grupos["mañana"], "Nada programado.")
    if #grupos.otros > 0 and cupo > 0 then anadir("Próximos", grupos.otros, "") end
    if #avisos > MAX_FILAS then
      table.insert(hijos, hud.tenue(`+{#avisos - MAX_FILAS} más`, 11))
    end
  end
  desktopWidget.render(hud.tarjeta(hijos))
end

function update()
  consultar()
  render()
end

noctalia.setUpdateInterval(30000)
