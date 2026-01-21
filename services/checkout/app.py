import os
import json
import uuid
import time
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

def log(event: str, **fields):
  payload = {"service": "checkout", "event": event, **fields}
  print(json.dumps(payload), flush=True)

@app.get("/health")
def health():
  return jsonify(status="ok")

@app.post("/checkout")
def checkout():
  trace_id = request.headers.get("X-Trace-Id", str(uuid.uuid4()))
  payload = request.get_json(silent=True) or {}

  order_url = os.getenv("ORDER_URL", "http://order:8000").rstrip("/")
  timeout_s = float(os.getenv("CHECKOUT_ORDER_TIMEOUT", "3"))

  started = time.time()
  log("checkout_received", trace_id=trace_id, order_url=order_url, timeout_s=timeout_s)

  try:
    r = requests.post(
      f"{order_url}/order",
      json=payload,
      headers={"X-Trace-Id": trace_id},
      timeout=timeout_s,
    )
  except requests.Timeout:
    elapsed = round(time.time() - started, 3)
    log("order_timeout", trace_id=trace_id, elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      status="failed",
      reason="order_timeout",
      elapsed_s=elapsed
    ), 504
  except Exception as e:
    elapsed = round(time.time() - started, 3)
    log("order_call_error", trace_id=trace_id, error=str(e), elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      status="failed",
      reason="order_call_error",
      elapsed_s=elapsed
    ), 502

  elapsed = round(time.time() - started, 3)

  if r.status_code >= 400:
    log("checkout_failed", trace_id=trace_id, upstream_status=r.status_code, elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      status="failed",
      reason="upstream_error",
      upstream_status=r.status_code,
      upstream_body=r.json() if r.headers.get("content-type","").startswith("application/json") else r.text,
      elapsed_s=elapsed
    ), 502

  log("checkout_ok", trace_id=trace_id, elapsed_s=elapsed)
  return jsonify(
    trace_id=trace_id,
    status="ok",
    order=r.json(),
    elapsed_s=elapsed
  )