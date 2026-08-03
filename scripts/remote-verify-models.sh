#!/usr/bin/env bash
set -euo pipefail
docker exec docker-db_postgres-1 psql -U postgres -d dify -c \
  "SELECT provider_name, provider_type, is_valid, (credential_id IS NOT NULL) AS has_cred FROM providers;"
docker exec docker-db_postgres-1 psql -U postgres -d dify -c \
  "SELECT model_type, provider_name, model_name FROM tenant_default_models ORDER BY model_type;"
docker exec docker-db_postgres-1 psql -U postgres -d dify -c \
  "SELECT name, indexing_technique, document_count FROM datasets;"
ls -la /opt/edumind/deploy/.env.models 2>/dev/null || true
