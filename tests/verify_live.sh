#!/usr/bin/env bash
set -euo pipefail
base=https://sebastienspiess.ch
resolve=sebastienspiess.ch:443:127.0.0.1

for path in \
  /nexus/ \
  /nexus/api/status \
  '/nexus/api/summary?region=Europe&year=2022' \
  /nexus/methods/ \
  /nexus/evidence.json
do
  curl -kfsS --resolve "$resolve" -o /tmp/nexus-check \
    -w "$path %{http_code} %{size_download} %{time_total}\n" "$base$path"
done

summary=$(curl -kfsS --resolve "$resolve" "$base/nexus/api/summary?region=Europe&year=2022")
grep -q '"reported_events":81590' <<<"$summary"
grep -q '"reported_fatalities":41403' <<<"$summary"
printf '%s\n' "$summary"

curl -kfsSI --resolve "$resolve" "$base/nexus/" | grep -Ei \
  'content-security|x-frame|strict-transport|content-type|cache-control' || true
