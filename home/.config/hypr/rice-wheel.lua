-- Rice wheel: the round button in the middle of the desktop, see ~/.config/quickshell/rice-wheel
hl.on("hyprland.start", function()
	hl.exec_cmd("qs -c rice-wheel")
	hl.exec_cmd("~/.local/bin/rice-theme sync") -- gives Steam its theme if a switch is still waiting for that
end)
hl.layer_rule({ match = { namespace = "^rice-(wheel|freeze)$" }, no_anim = true })
