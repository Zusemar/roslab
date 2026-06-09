#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${TELEGRAM_BOT_TOKEN:-}" ]]; then
  echo "Set TELEGRAM_BOT_TOKEN before running this script." >&2
  exit 1
fi

if [[ ! "$TELEGRAM_BOT_TOKEN" =~ ^[0-9]{6,15}:[A-Za-z0-9_-]{30,}$ ]]; then
  echo "Invalid Telegram bot token format." >&2
  echo "Create a bot with @BotFather and copy the HTTP API token, for example 123456789:AA..." >&2
  exit 1
fi

if ! curl --fail --silent --show-error \
  "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/getMe" >/dev/null; then
  echo "Telegram rejected the token. Generate a new token with @BotFather." >&2
  exit 1
fi

openclaw channels add --channel telegram --token "$TELEGRAM_BOT_TOKEN"
openclaw config set gateway.mode local
openclaw config set gateway.bind loopback
echo "Telegram channel configured. Start OpenClaw with: openclaw gateway run"
