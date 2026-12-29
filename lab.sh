#!/usr/bin/env bash
# ./lab.sh            build and start the lab
# ./lab.sh down       stop it
# ./lab.sh logs case  any other docker compose command
set -euo pipefail
cd "$(dirname "$0")"

DOCKER=docker
if ! docker version >/dev/null 2>&1; then
  DOCKER="/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
fi

if [ ! -f .env ]; then
  (
    umask 077
    for name in LITELLM_MASTER_KEY CASEWEB_SECRET ASSISTANT_SECRET KC_ADMIN_PASSWORD AVERY_PASSWORD BLAKE_PASSWORD; do
      value=$(python3 -c 'import secrets; print(secrets.token_hex(12))')
      [ "$name" = LITELLM_MASTER_KEY ] && value="sk-$value"
      echo "$name=$value"
    done
    echo "MCP_URL="
  ) > .env
  echo "Created .env with new passwords."
fi

if [ "$#" -eq 0 ]; then
  "$DOCKER" compose up -d --build
else
  "$DOCKER" compose "$@"
fi
