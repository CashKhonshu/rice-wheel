-- Your own keybinds: this reads my-old-hyprland.lua, your config from before the rice, and takes only the keybinds from it.
-- Change your keys in that file. Everything else in it (autostart, monitors, colours) is skipped.
local real, loading = hl, true
local nothing = setmetatable({}, {})
getmetatable(nothing).__index = function() return nothing end
getmetatable(nothing).__call = function() return nothing end

local keep = { bind = true, unbind = true, define_submap = true, dsp = true }
hl = setmetatable({}, { __index = function(_, name)
    if keep[name] or name:match("^get_") or type(real[name]) ~= "function" then return real[name] end
    return function(...) -- works again once a key is pressed
        if loading then return nothing end
        return real[name](...)
    end
end })
local ok, problem = pcall(dofile, os.getenv("HOME") .. "/.config/hypr/my-old-hyprland.lua")
hl, loading = real, false
if not ok then
    hl.bind("SUPER + SHIFT + Q", hl.dsp.exec_cmd("kitty")) -- so that there is always a way to repair it
    hl.notification.create({ text = "Some of your own keybinds are missing. SUPER+SHIFT+Q opens a terminal. " .. tostring(problem), timeout = 15000, icon = "error" })
end
