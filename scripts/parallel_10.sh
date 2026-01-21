#!/usr/bin/env bash
set -euo pipefail

payload='{"user_id":"u1","items":[{"sku":"p1","qty":1}],"amount":1}'

for i in $(seq 1 10); do
  curl -s -o /dev/null -w "req $i -> %{http_code}\n" \
    -X POST "http://localhost:8080/checkout" \
    -H "Content-Type: application/json" \
    -d "$payload" &
done
wait