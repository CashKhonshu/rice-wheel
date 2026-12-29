#!/usr/bin/env bash
# Prints one JSON line: plan limits from the Claude OAuth usage endpoint + token totals from local Claude Code logs.
creds=~/.claude/.credentials.json
cache=${XDG_CACHE_HOME:-$HOME/.cache}/claude-usage-limits.json
# The endpoint rate-limits hard (429), so fetch at most every 5 min and fall back to the last good copy.
if [ -z "$(find "$cache" -mmin -5 2>/dev/null)" ]; then
  curl -sf -m 10 https://api.anthropic.com/api/oauth/usage \
    -H "Authorization: Bearer $(jq -r .claudeAiOauth.accessToken "$creds")" \
    -H "anthropic-beta: oauth-2025-04-20" -o "$cache.tmp" && mv "$cache.tmp" "$cache" || touch "$cache" 2>/dev/null
fi
limits=$(cat "$cache" 2>/dev/null); [ -n "$limits" ] || limits=null
# Streaming writes several lines per request, so dedupe by requestId before summing.
tokens=$(find ~/.claude/projects -name '*.jsonl' -exec cat {} + 2>/dev/null \
  | jq -c 'select(.type=="assistant" and .message.usage and .requestId) | {id:.requestId, u:.message.usage, t:.timestamp}' 2>/dev/null \
  | jq -s --arg today "$(date -u +%F)" 'map({key:.id, value:.}) | from_entries | [.[]]
      | def tot: map(.u | (.input_tokens//0)+(.output_tokens//0)+(.cache_creation_input_tokens//0)+(.cache_read_input_tokens//0)) | add // 0;
      {total: tot, output: (map(.u.output_tokens//0)|add//0), today: (map(select(.t|startswith($today)))|tot)}')
jq -cn --argjson l "$limits" --argjson t "${tokens:-null}" \
  '{session:$l.five_hour, week:$l.seven_day, tokens:$t, ok:($l!=null)}'
