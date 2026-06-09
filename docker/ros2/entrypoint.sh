#!/usr/bin/env bash
set -e

source /opt/ros/jazzy/setup.bash
source /ros2_ws/install/setup.bash

python3 -m http.server 8080 --directory /web >/tmp/robot-web.log 2>&1 &

exec "$@"

