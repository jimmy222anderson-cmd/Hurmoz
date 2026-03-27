import websocket
import json
import threading

def on_open(ws):
    print("OPEN - sending subscribe")
    ws.send(json.dumps({
        "APIKey": "a5dceedf285c54a44963b33c841e8f88afa65974",
        "BoundingBoxes": [[[25.0, 57.0], [25.5, 57.5]]]
    }))
    # close after 15 seconds if no data
    threading.Timer(15, ws.close).start()

def on_message(ws, msg):
    print("MSG:", msg[:500])

def on_error(ws, e):
    print("ERR:", type(e).__name__, repr(e))

def on_close(ws, code, msg):
    print("CLOSE code=%s msg=%s" % (code, msg))

websocket.enableTrace(False)
ws = websocket.WebSocketApp(
    "wss://stream.aisstream.io/v0/stream",
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)
ws.run_forever(ping_interval=10, ping_timeout=8)
