#!/usr/bin/env bash

set -euo pipefail

API_BASE="${API_BASE:-http://localhost:8000}"
BEARER="${BEARER:-${AUTH_BEARER:-}}"

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Error: required command '$1' not found in PATH" >&2
    exit 1
  fi
}

require_command curl
require_command docker
require_command jq

tmp_dir=$(mktemp -d smoke.XXXXXX)
trap 'rm -rf "${tmp_dir}"' EXIT

AUTH_HEADER=()

echo "Ensuring Docker services are running..."
docker compose up -d api db minio >/dev/null

echo "Checking /healthz..."
curl -fsS "${API_BASE}/healthz" "${AUTH_HEADER[@]}" >/dev/null

echo "Checking /tenants without auth (expect 401)..."
unauth_status="$(curl -sS -o /dev/null -w '%{http_code}' "${API_BASE}/tenants?limit=1")"
if [[ "${unauth_status}" != "401" ]]; then
  echo "Expected 401 from /tenants without auth, got ${unauth_status}" >&2
  exit 1
fi

AUTH_HEADER=()
if [[ -n "${BEARER}" ]]; then
  AUTH_HEADER=(-H "Authorization: ${BEARER}")
else
  echo "No BEARER token provided; skipping authenticated smoke steps."
  exit 0
fi

echo "Fetching tenant diagnostics..."
curl -fsS "${API_BASE}/__debug/tenants/status" "${AUTH_HEADER[@]}" | jq '.'

echo "Listing tenants..."
curl -fsS -o "${tmp_dir}/tenants.json" "${API_BASE}/tenants?limit=5" "${AUTH_HEADER[@]}"
jq '.' "${tmp_dir}/tenants.json"

echo "Attempting to create QA Clinic tenant..."
create_status="$(curl -sS -o "${tmp_dir}/create.json" -w '%{http_code}' \
  -X POST "${API_BASE}/tenants" \
  "${AUTH_HEADER[@]}" \
  -H "Content-Type: application/json" \
  -d '{"name":"QA Clinic","plan_tier":"premium","slug":"qa-clinic","s3_bucket":"clearcarehq"}')"

if [[ "${create_status}" == "201" ]]; then
  echo "Tenant created successfully."
elif [[ "${create_status}" == "409" ]]; then
  echo "Tenant already exists (409)."
else
  echo "Tenant creation failed with status ${create_status}" >&2
  cat "${tmp_dir}/create.json" >&2
  exit 1
fi

echo "Verifying tenant listing..."
curl -fsS -o "${tmp_dir}/tenants_after.json" "${API_BASE}/tenants?limit=5" "${AUTH_HEADER[@]}"
jq '.' "${tmp_dir}/tenants_after.json"

TENANT_ID=$(jq -r '.items[] | select(.slug=="qa-clinic") | .id' "${tmp_dir}/tenants_after.json")
if [[ -z "${TENANT_ID}" || "${TENANT_ID}" == "null" ]]; then
  echo "Failed to resolve QA Clinic tenant ID" >&2
  exit 1
fi
echo "Resolved QA Clinic tenant id: ${TENANT_ID}"

echo "Fetching recent runs..."
curl -fsS -D "${tmp_dir}/runs_headers.txt" -o "${tmp_dir}/runs.json" \
  "${API_BASE}/runs?page=1&page_size=5" \
  "${AUTH_HEADER[@]}" \
  -H "X-Tenant-Id: ${TENANT_ID}"
jq '.' "${tmp_dir}/runs.json"
if ! grep -qi "X-Total-Count" "${tmp_dir}/runs_headers.txt"; then
  echo "Runs response missing X-Total-Count header" >&2
  exit 1
fi

echo "Smoke test passed."

