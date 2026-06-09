#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
workspace="${OPENCLAW_WORKSPACE:-$HOME/.openclaw/workspace}"
target="$workspace/skills/control-demo-robot"

mkdir -p "$target"
cp -R "$project_dir/skills/control-demo-robot/." "$target/"
openclaw skills check
