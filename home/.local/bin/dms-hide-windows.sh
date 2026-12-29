#!/usr/bin/env bash
state="${XDG_RUNTIME_DIR:-/tmp}/dms-hide-windows.addrs"
exec 9> "${XDG_RUNTIME_DIR:-/tmp}/dms-hide-windows.lock"
flock 9
props=(opacity opacity_inactive opacity_fullscreen)

build() {
  local val=$1 ovr=$2 blur=$3 chunk="" a p
  while read -r a; do
    [ -n "$a" ] || continue
    for p in "${props[@]}"; do
      chunk+="pcall(function() hl.dispatch(hl.dsp.window.set_prop({ prop = \"$p\", value = \"$val\", window = \"address:$a\" })) end) "
      chunk+="pcall(function() hl.dispatch(hl.dsp.window.set_prop({ prop = \"${p}_override\", value = \"$ovr\", window = \"address:$a\" })) end) "
    done
  done < "$state"
  printf 'hl.config({ animations = { enabled = false } }) hl.config({ decoration = { blur = { enabled = %s } } }) %s hl.config({ animations = { enabled = true } })' "$blur" "$chunk"
}

case "$1" in
  hide)
    [ -s "$state" ] && exit 0
    hyprctl getoption decoration:blur:enabled -j | jq -r '.bool // (.int == 1)' > "$state.blur"
    ws=$(hyprctl monitors -j | jq -c '[.[].activeWorkspace.id]')
    hyprctl clients -j | jq -r --argjson ws "$ws" '.[] | select(.mapped and (.workspace.id as $w | $ws | index($w) != null)) | .address' > "$state"
    [ -s "$state" ] && hyprctl eval "$(build 0 1 false)" > /dev/null
    ;;
  show)
    [ -s "$state" ] || exit 0
    hyprctl eval "$(build 1 0 "$(cat "$state.blur" 2> /dev/null || echo true)")" > /dev/null
    : > "$state"
    ;;
esac
