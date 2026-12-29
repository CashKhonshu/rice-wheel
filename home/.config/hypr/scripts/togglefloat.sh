#!/bin/bash

hyprctl dispatch 'hl.dsp.window.float({ action = "toggle" })'

sleep 0.05

if hyprctl activewindow -j | jq -e '.floating == true' > /dev/null; then
    hyprctl dispatch 'hl.dsp.window.resizeactive({ exact = { width = 1000, height = 700 } })'
    hyprctl dispatch 'hl.dsp.window.center()'
fi
