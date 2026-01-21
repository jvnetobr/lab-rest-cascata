import os
import time
import json
import uuid
from flask import Flask, request, jsonify

app = Flask(__name__)

def log(event: str, **fields):
  payload = {"service": "payment", "event": event, **fields}
  print(json.dumps(payload), flush=True)

@app.get("/health")
def health():
  return jsonify(status="ok")

@app.post("/pay")
def pay():
  trace_id = request.headers.get("X-Trace-Id", str(uuid.uuid4()))
  mode = os.getenv("PAYMENT_MODE", "ok").strip().lower()
  delay = int(os.getenv("PAYMENT_DELAY_SECONDS", "0"))

  log("pay_received", trace_id=trace_id, mode=mode, delay_seconds=delay)

  if delay > 0:
    time.sleep(delay)

  if mode == "error":
    log("pay_failed", trace_id=trace_id, reason="forced_error")
    return jsonify(trace_id=trace_id, status="failed", reason="forced_error"), 500

  log("pay_approved", trace_id=trace_id)
  return jsonify(trace_id=trace_id, status="approved")