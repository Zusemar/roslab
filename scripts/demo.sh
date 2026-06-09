#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"

docker compose up -d --build
echo "Robot started."
echo "Visualizer: http://localhost:8080"
echo "Rosbridge:  ws://localhost:9090"

