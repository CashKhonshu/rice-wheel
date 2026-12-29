-- Autoclicker: F6 opens its window, the key chosen there starts and stops it.
local binds = {}

-- "r+" on a pipe never blocks, so Hyprland cannot hang here even if the helper is not running.
local function send(cmd)
    local pipe = io.open(os.getenv("XDG_RUNTIME_DIR") .. "/autoclick", "r+")
    if pipe then
        pipe:write(cmd)
        pipe:close()
    end
end

autoclick = {} -- global, so the window can call it through "hyprctl eval"

function autoclick.unbind()
    for _, bind in ipairs(binds) do bind:remove() end
    binds = {}
end

function autoclick.bind()
    autoclick.unbind()
    local file = io.open(os.getenv("HOME") .. "/.config/autoclick.json")
    local code = file and tonumber(file:read("a"):match('"trigger":%s*(%d+)')) or 66 -- F8
    if file then file:close() end
    local key = code >= 272 and "mouse:" .. code or "code:" .. code + 8
    binds = {
        hl.bind(key, function() send("1") end, { ignore_mods = true, transparent = true }),
        hl.bind(key, function() send("0") end, { ignore_mods = true, transparent = true, release = true }),
    }
end

function autoclick.apply()
    autoclick.bind()
    send("s")
end

autoclick.bind()
hl.on("hyprland.start", function() hl.exec_cmd("~/.local/bin/autoclick") end)
hl.bind("F6", function()
    autoclick.bind() -- in case the window was closed while it was waiting for a key
    hl.exec_cmd("~/.local/bin/autoclick")
    hl.exec_cmd("qs kill -c autoclick || qs -c autoclick")
end)
hl.window_rule({ match = { title = "^Autoclicker$" }, float = true, center = true })
