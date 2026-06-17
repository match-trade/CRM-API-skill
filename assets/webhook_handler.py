#!/usr/bin/env python3
"""
Idempotent CRM-API webhook receiver (stdlib http.server) -- a template.

Match-Trade CRM event webhooks POST JSON to your endpoint. The public docs don't
guarantee ordering, dedup, or a signature, so the safe contract is:

  * respond 2xx FAST, then process asynchronously
  * be IDEMPOTENT -- key on a stable id (transaction uuid / paymentId / event id)
    so a redelivery never double-books
  * never trust order; reconcile against REST if order matters
  * if a signature/secret is configured for you at provisioning time, verify it
    here before trusting the body (hook left below)

Run:  python webhook_handler.py 8080
Test: curl -X POST localhost:8080/crm-webhook -H 'Content-Type: application/json' \
        --data-raw '{"event":"SUCCESSFUL_DEPOSIT","uuid":"abc-123","created":"2026-06-17T12:00:00Z"}'
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Swap this in-memory set for Redis/DB in production (must survive restarts).
_PROCESSED = set()


def stable_id(event: dict) -> str:
    """Pick the most stable identifier available for dedup."""
    for k in ("uuid", "paymentId", "id", "transactionId"):
        if event.get(k):
            return f"{event.get('event','')}:{event[k]}"
    # last resort: hash the whole payload
    return "hash:" + str(hash(json.dumps(event, sort_keys=True)))


def verify_signature(headers, raw: bytes) -> bool:
    """If support configured a signing secret for your webhook, verify it here.
    Return True when no signature scheme is in use. Example (HMAC-SHA256):

        import hmac, hashlib, os
        sig = headers.get("X-Signature")
        if not sig:
            return True  # not configured
        mac = hmac.new(os.environ["WEBHOOK_SECRET"].encode(), raw, hashlib.sha256).hexdigest()
        return hmac.compare_digest(mac, sig)
    """
    return True


def process(event: dict) -> None:
    """Your business logic. Must be safe to call once per unique event."""
    etype = event.get("event") or event.get("type")
    print(f"[process] {etype} -> {json.dumps(event)[:200]}")
    # e.g. on SUCCESSFUL_DEPOSIT: mark the local order paid / credit the trading account
    # e.g. on WITHDRAWAL_TO_CONFIRM: surface to the back-office queue


class Handler(BaseHTTPRequestHandler):
    def _reply(self, code, msg="OK"):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"status": msg}).encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        if not verify_signature(self.headers, raw):
            return self._reply(401, "bad signature")
        try:
            payload = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return self._reply(400, "invalid json")

        # A webhook may deliver a single event or a batch; normalize to a list.
        events = payload if isinstance(payload, list) else payload.get("events") or [payload]

        # ACK immediately; in real life enqueue and process out-of-band.
        for ev in events:
            sid = stable_id(ev)
            if sid in _PROCESSED:
                continue                 # idempotent: ignore redelivery
            _PROCESSED.add(sid)
            try:
                process(ev)
            except Exception as e:        # never 500 back to the sender for a logic bug
                print(f"[error] processing {sid}: {e}", file=sys.stderr)
        self._reply(200)

    def log_message(self, *args):
        pass  # quiet


def main(argv):
    port = int(argv[0]) if argv else 8080
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"CRM webhook receiver on :{port} (POST /). Ctrl-C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    main(sys.argv[1:])
