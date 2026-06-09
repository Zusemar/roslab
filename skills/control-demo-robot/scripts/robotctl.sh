#!/usr/bin/env bash
set -euo pipefail

container="${OPENCLAW_ROBOT_CONTAINER:-openclaw-robot}"

if ! docker inspect "$container" >/dev/null 2>&1; then
  printf '{"success":false,"error":"robot container is not running"}\n'
  exit 1
fi

exec docker exec "$container" bash -lc \
  'source /opt/ros/jazzy/setup.bash; source /ros2_ws/install/setup.bash; exec ros2 run demo_robot robotctl "$@"' \
  robotctl "$@"
