#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"
action="${1:-up}"
case "$action" in
  up|down|restart|logs|status) ;;
  *) echo "Usage: ./scripts/docker.sh [up|down|restart|logs|status]" >&2; exit 2 ;;
esac

if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
  echo "Install Docker Desktop (or Docker Engine with Compose) first." >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Start Docker Desktop, then run this command again." >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  if [[ "$action" != up ]]; then
    echo "No .env found. Run ./scripts/docker.sh up first." >&2
    exit 1
  fi
  if ! command -v openssl >/dev/null 2>&1; then
    echo "Install openssl, or create .env with POSTGRES_PASSWORD before starting." >&2
    exit 1
  fi
  database_password="$(openssl rand -hex 24)"
  (umask 077; set -o noclobber; printf 'POSTGRES_PASSWORD=%s\n' "$database_password" > .env)
  unset database_password
  echo "Created .env with a random local database password."
fi

compose=(docker compose --env-file .env -f compose.yaml)
case "$action" in
  up)
    "${compose[@]}" up --build -d --wait --wait-timeout 180
    echo "Application ready: http://127.0.0.1:8000"
    ;;
  down)
    "${compose[@]}" down
    echo "Stopped. Database data remains in the Docker volume."
    ;;
  restart)
    "${compose[@]}" stop app
    "${compose[@]}" restart db
    "${compose[@]}" up -d --wait --wait-timeout 180
    echo "Application ready: http://127.0.0.1:8000"
    ;;
  logs) "${compose[@]}" logs --follow --tail=100 ;;
  status) "${compose[@]}" ps ;;
esac
