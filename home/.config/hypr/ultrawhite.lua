-- Ultrawhite look: matte white paper, no blur, soft shadows. Loaded last by hyprland.lua, so it wins over the values the shell writes.

hl.config({
	general = { gaps_in = 6, gaps_out = 10, border_size = 0 },
	decoration = {
		rounding = 22,
		shadow = { enabled = true, range = 40, render_power = 3, offset = "0 10", color = "rgba(00000022)" },
		blur = { enabled = false },
	},
})

hl.curve("paperSpring", { type = "spring", mass = 1, stiffness = 210, damping = 27 })
hl.curve("paperEase", { type = "bezier", points = { { 0.22, 1 }, { 0.36, 1 } } })
hl.animation({ leaf = "windows", enabled = true, speed = 4, spring = "paperSpring" })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 4, spring = "paperSpring", style = "popin 90%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 2.4, bezier = "paperEase", style = "popin 92%" })
hl.animation({ leaf = "fadeIn", enabled = true, speed = 2.4, bezier = "paperEase" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 2, bezier = "paperEase" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4, spring = "paperSpring", style = "slide" })

hl.window_rule({ match = { class = ".*(spotify).*" }, opacity = 1 }) -- nothing is see-through in this look
