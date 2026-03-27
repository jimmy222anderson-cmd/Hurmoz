import websocket
import json

websocket.enableTrace(True)

def on_open(ws):
    print("OPEN")
    ws.send(json.dumps({
        "APIKey": "a5dceedf285c54a44963b33c841e8f88afa65974",
        "BoundingBoxes": [[[24.0, 56.0], [26.5, 58.5]]]
    }))

def on_message(ws, msg):
    print("MSG:", msg[:500])
    ws.close()

def on_error(ws, e):
    print("ERR:", type(e).__name__, repr(e))

def on_close(ws, code, msg):
    print("CLOSE code=%s msg=%s" % (code, msg))

ws = websocket.WebSocketApp(
    "wss://stream.aisstream.io/v0/stream",
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)
ws.run_forever()
