#!/usr/bin/env bash
set -euo pipefail

if [ ! -f .env ]; then
  echo ".env not found. Copy .env.example to .env first." >&2
  exit 1
fi

if [ ! -f models/har_inertial_model.pkl ]; then
  echo "Model file models/har_inertial_model.pkl not found. Run the ML training first." >&2
fi

docker compose -f infra/docker-compose.yml up --build -d

docker compose -f infra/docker-compose.yml ps
