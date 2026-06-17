#!/usr/bin/env python3
"""
gRPC quickstart TEMPLATE for the Match-Trade CRM-API streams.

This is a copy-paste starting point, not a runnable client on its own: you must first
generate stubs from the `.proto` files (request them from Match-Trade) with grpcio-tools:

    pip install grpcio grpcio-tools
    python -m grpc_tools.protoc -I proto --python_out=. --grpc_python_out=. proto/*.proto

Then import the generated `*_pb2` / `*_pb2_grpc` modules and wire them where marked TODO.

What this template handles correctly:
  * secure channel + Bearer token in `authorization` METADATA (same token as REST)
  * default port 8083
  * heartbeat messages are keepalives -> skip them, don't treat as data
  * no resume/cursor: on reconnect you DON'T get missed events -> reconcile via REST
  * reconnect with exponential backoff; handle UNAUTHENTICATED/PERMISSION_DENIED (don't
    retry) vs UNAVAILABLE/RESOURCE_EXHAUSTED (back off; close stale streams first)
"""
from __future__ import annotations

import os
import time

GRPC_HOST = os.environ.get("CRM_GRPC_HOST", "grpc-broker-api-demo.match-trader.com")
GRPC_PORT = int(os.environ.get("CRM_GRPC_PORT", "8083"))
TOKEN = os.environ.get("CRM_API_TOKEN", "<YOUR_API_KEY>")


def make_channel():
    import grpc  # imported lazily so this file compiles without grpcio installed
    creds = grpc.ssl_channel_credentials()
    # keepalive options help with proxies in front of the gRPC endpoint
    options = [
        ("grpc.keepalive_time_ms", 30000),
        ("grpc.keepalive_timeout_ms", 10000),
        ("grpc.keepalive_permit_without_calls", 1),
    ]
    return grpc.secure_channel(f"{GRPC_HOST}:{GRPC_PORT}", creds, options=options)


def metadata():
    return [("authorization", f"Bearer {TOKEN}")]


def is_heartbeat(msg) -> bool:
    # Most stream messages are a oneof with a `heartbeat` field; skip those.
    try:
        return bool(getattr(msg, "heartbeat", False)) or (
            hasattr(msg, "WhichOneof") and msg.WhichOneof("msg") == "heartbeat"
        )
    except Exception:
        return False


def stream_forever(make_request, open_stream, on_message):
    """Generic resilient consumer.

    make_request(): build/return the request message (rebuilt on each reconnect)
    open_stream(channel, request, metadata): return the server-streaming iterator
    on_message(msg): your handler for non-heartbeat messages
    """
    import grpc
    backoff = 1
    while True:
        channel = make_channel()
        try:
            for msg in open_stream(channel, make_request(), metadata()):
                if is_heartbeat(msg):
                    continue
                on_message(msg)
                backoff = 1  # healthy data resets backoff
        except grpc.RpcError as e:
            code = e.code()
            if code in (grpc.StatusCode.UNAUTHENTICATED, grpc.StatusCode.PERMISSION_DENIED,
                        grpc.StatusCode.INVALID_ARGUMENT):
                # not transient: fix token / permission / request, then stop retrying
                print(f"[gRPC fatal] {code}: {e.details()}")
                return
            # UNAVAILABLE / RESOURCE_EXHAUSTED / UNKNOWN -> transient: back off and reconnect.
            # On reconnect you will NOT receive events missed while disconnected; reconcile
            # the gap with a REST read (e.g. trading-data / deposits) keyed on time.
            print(f"[gRPC transient] {code}: {e.details()} -> reconnect in {backoff}s")
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
        finally:
            channel.close()


# ---- Example wiring (uncomment after generating stubs) ------------------
# import equity_pb2, equity_pb2_grpc          # generated from the .proto
#
# def main():
#     def make_request():
#         return equity_pb2.PBEquityRequestExternal(
#             systemUuid="<systemUuid>", groups=["testUSD"])  # one group per connection!
#     def open_stream(channel, request, md):
#         stub = equity_pb2_grpc.EquityServiceExternalStub(channel)
#         return stub.getClientEquityStream(request, metadata=md)
#     def on_message(msg):
#         print(msg.login, msg.equity, msg.balance, msg.credit)
#     stream_forever(make_request, open_stream, on_message)
#
# if __name__ == "__main__":
#     main()

if __name__ == "__main__":
    print(__doc__)
