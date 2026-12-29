-- Liquid Glass look. Loaded last by hyprland.lua, so it wins over the values the shell writes.
-- To go back: remove the require("liquid-glass") line, or run restore.sh in ~/rice-backups.

hl.config({
	general = {
		gaps_in = 3,
		gaps_out = 6,
		border_size = 1,
		col = {
			active_border = { colors = { "rgba(ffffff99)", "rgba(ffffff1f)", "rgba(ffffff14)", "rgba(ffffff73)" }, angle = 60 },
			inactive_border = { colors = { "rgba(ffffff99)", "rgba(ffffff1f)", "rgba(ffffff14)", "rgba(ffffff73)" }, angle = 60 },
		},
	},
	decoration = {
		rounding = 22,
		rounding_power = 2.4,
		shadow = { enabled = true, range = 30, render_power = 3, offset = "0 8", color = "rgba(00000040)", color_inactive = "rgba(00000033)" },
		blur = {
			enabled = true,
			variant = "acrylic", -- the lens: bends the background along the edges
			size = 5,
			passes = 2,
			noise = 0,
			contrast = 1.0,
			brightness = 1.0,
			vibrancy = 0.55,
			popups = true,
			popups_ignorealpha = 0.15,
			acrylic = { refraction = 20, bulb = 10, clarity = 0, aberration = 0.1, tint = "rgba(00000000)" } -- any white tint here turns the glass milky,
		},
	},
})

hl.curve("iosSpring", { type = "spring", mass = 1, stiffness = 260, damping = 26 })
hl.curve("iosEase", { type = "bezier", points = { { 0.32, 0.72 }, { 0, 1 } } })
hl.animation({ leaf = "windows", enabled = true, speed = 4, spring = "iosSpring" })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 4, spring = "iosSpring", style = "popin 82%" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 2.2, bezier = "iosEase", style = "popin 82%" })
hl.animation({ leaf = "fadeIn", enabled = true, speed = 2, bezier = "iosEase" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 1.8, bezier = "iosEase" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4, spring = "iosSpring", style = "slide" })

-- The Claude usage card draws its own see-through box; blur behind it like every other panel.
hl.layer_rule({ match = { namespace = "^dms:desktop-widget:claudeUsage" }, blur = true, ignore_alpha = 0.1 })
hl.layer_rule({ match = { namespace = "^rice-wheel$" }, blur = true, ignore_alpha = 0.1 })
