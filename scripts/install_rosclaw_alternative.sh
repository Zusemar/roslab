#!/usr/bin/env bash
set -euo pipefail

repo_url="https://github.com/PlaiPin/rosclaw.git"
ref="98e7874d1dda17edaf33a5a1eb91309b9a6116c9"
checkout_dir="${ROSCLAW_CHECKOUT_DIR:-$HOME/.openclaw/vendor/rosclaw}"

mkdir -p "$(dirname "$checkout_dir")"
if [[ ! -d "$checkout_dir/.git" ]]; then
  git clone "$repo_url" "$checkout_dir"
fi

git -C "$checkout_dir" fetch origin
git -C "$checkout_dir" checkout "$ref"

plugin_dir="$checkout_dir/extensions/openclaw-plugin"
npm install --prefix "$plugin_dir" --omit=dev --omit=optional

openclaw plugins install --link "$plugin_dir"
openclaw plugins enable rosclaw
openclaw config set plugins.allow '["rosclaw"]' --strict-json
openclaw config set plugins.entries.rosclaw.config.transport.mode rosbridge
openclaw config set plugins.entries.rosclaw.config.rosbridge.url ws://localhost:9090
openclaw config set plugins.entries.rosclaw.config.robot.name DemoRobot
openclaw config set plugins.entries.rosclaw.config.safety.maxLinearVelocity 0.75 --strict-json
openclaw config set plugins.entries.rosclaw.config.safety.maxAngularVelocity 2.0 --strict-json

openclaw plugins doctor
echo "Alternative ROSClaw adapter installed for comparison only."
