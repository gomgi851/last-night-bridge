#!/bin/bash
# 사용: tests/run_all.sh <godot 콘솔 실행파일> <로그 폴더>  — 다섯 가지 플레이를 병렬로 검사
G="$1"; L="$2"; cd "$(dirname "$0")/.."
E=$(timeout 40 "$G" --headless --path . --import 2>&1 | grep -A1 -E "SCRIPT ERROR|Failed to load"); [ -n "$E" ] && { echo "$E" | head -24; exit 1; }
for t in a b c d e; do timeout 60 "$G" --headless --path . --fixed-fps 60 --quit-after 24000 -- --test=$t > "$L/t_$t.log" 2>&1 & done; wait
for t in a b c d e; do echo "== $t: $(grep -c ^PASS "$L/t_$t.log") pass"; grep -vE "^PASS|^$|^Godot" "$L/t_$t.log" | head -14; done
