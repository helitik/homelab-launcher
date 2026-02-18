#!/bin/sh
set -e

ICONS_DIR="${ICONS_DIR:-/app/icons}"

mkdir -p "$ICONS_DIR"

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
