#!/bin/bash
# weather-chat Mac 상시 실행 해제 (ADR-028). 서비스를 내리고 plist 를 제거한다. 로그는 남긴다.
set -euo pipefail

DOMAIN="gui/$(id -u)"
for name in worker app redis; do
  label="com.weatherchat.$name"
  launchctl bootout "$DOMAIN/$label" 2>/dev/null || true
  rm -f "$HOME/Library/LaunchAgents/$label.plist"
  echo "removed $label"
done
echo "로그는 ~/Library/Logs/weather-chat/ 에 남아 있습니다."
