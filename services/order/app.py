import os
import json
import uuid
import time
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

def log(event: str, **fields):
  payload = {"service": "order", "event": event, **fields}
  print(json.dumps(payload), flush=True)

@app.get("/health")
def health():
  return jsonify(status="ok")

@app.post("/order")
def create_order():
  trace_id = request.headers.get("X-Trace-Id", str(uuid.uuid4()))
  payload = request.get_json(silent=True) or {}

  payment_url = os.getenv("PAYMENT_URL", "http://payment:8000").rstrip("/")
  timeout_s = float(os.getenv("ORDER_PAYMENT_TIMEOUT", "2"))

  order_id = str(uuid.uuid4())
  started = time.time()

  log("order_received", trace_id=trace_id, order_id=order_id, payment_url=payment_url, timeout_s=timeout_s)

  try:
    r = requests.post(
      f"{payment_url}/pay",
      json={"order_id": order_id, "amount": payload.get("amount", 0)},
      headers={"X-Trace-Id": trace_id},
      timeout=timeout_s,
    )
  except requests.Timeout:
    elapsed = round(time.time() - started, 3)
    log("payment_timeout", trace_id=trace_id, order_id=order_id, elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      order_id=order_id,
      status="rejected",
      reason="payment_timeout",
      elapsed_s=elapsed,
    ), 504
  except Exception as e:
    elapsed = round(time.time() - started, 3)
    log("payment_call_error", trace_id=trace_id, order_id=order_id, error=str(e), elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      order_id=order_id,
      status="rejected",
      reason="payment_call_error",
      elapsed_s=elapsed,
    ), 502

  elapsed = round(time.time() - started, 3)

  if r.status_code >= 500:
    log("payment_5xx", trace_id=trace_id, order_id=order_id, status_code=r.status_code, elapsed_s=elapsed)
    return jsonify(
      trace_id=trace_id,
      order_id=order_id,
      status="rejected",
      reason="payment_5xx",
      payment_status_code=r.status_code,
      elapsed_s=elapsed,
    ), 502

  resp = r.json()
  log("order_approved", trace_id=trace_id, order_id=order_id, elapsed_s=elapsed, payment_status=resp.get("status"))

  return jsonify(
    trace_id=trace_id,
    order_id=order_id,
    status="approved",
    payment=resp,
    elapsed_s=elapsed,
  )