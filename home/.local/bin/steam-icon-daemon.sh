#!/bin/bash

ICON="$HOME/Pictures/icons/game.png"
APPDIR="$HOME/.local/share/applications"

SOCKET="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"

create_desktop() {
    local id="$1"

    [[ -n "$id" ]] || return

    local desktop="$APPDIR/${id}.desktop"

    [[ -f "$desktop" ]] && return

    cat > "$desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Steam Game
StartupWMClass=$id
Icon=$ICON
NoDisplay=true
EOF

    update-desktop-database "$APPDIR" >/dev/null 2>&1

    echo "[steam-icon-daemon] Created $desktop"
}

process_clients() {
    hyprctl clients -j |
    jq -r '
        .[] |
        if (.class | startswith("steam_app_")) then
            (.class | sub("^steam_app_"; "icon"))

        elif .class == "gamescope" and (.title | length > 0) then
            ("gamescope_" + (.title | gsub("[^A-Za-z0-9._-]"; "_")))

        else
            empty
        end
    ' |
    sort -u |
    while read -r id; do
        create_desktop "$id"
    done
}

# Catch already-open games after a reload/restart
process_clients

# Listen for new windows
socat - UNIX-CONNECT:"$SOCKET" |
while IFS= read -r line; do
    [[ "$line" == openwindow* ]] || continue

    # Give Hyprland a moment to register the client
    sleep 0.1

    process_clients
done
