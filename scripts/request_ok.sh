#!/usr/bin/env bash
set -euo pipefail

curl -s -X POST "http://localhost:8080/checkout" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u1","items":[{"sku":"p1","qty":1}],"amount":199.90}'
echo