import websocket
import json
import pandas as pd
from datetime import datetime

MIN_LAT = 25.20
MAX_LAT = 25.40
MIN_LON = 60.00
MAX_LON = 60.40

ships_data = []

def on_message(ws, message):
    global ships_data

    data = json.loads(message)

    if "Message" in data and "PositionReport" in data["Message"]:
        ship = data["Message"]["PositionReport"]

        lat = ship.get("Latitude")
        lon = ship.get("Longitude")

        if lat and lon:
            if MIN_LAT <= lat <= MAX_LAT and MIN_LON <= lon <= MAX_LON:
                record = {
                    "MMSI": ship.get("UserID"),
                    "lat": lat,
                    "lon": lon,
                    "speed": ship.get("Sog"),
                    "course": ship.get("Cog"),
                    "time": datetime.utcnow()
                }

                ships_data.append(record)

                df = pd.DataFrame(ships_data).drop_duplicates(subset=["MMSI"])
                df.to_csv("ships_live.csv", index=False)

                print(df.tail())

def on_open(ws):
    print("Connected to AIS stream")

    subscribe_message = {
        "APIKey": "3766b1619b0ad0ac43e054bcb6ca57738facc7df",  # get free key from aisstream.io
        "BoundingBoxes": [[[MIN_LAT, MIN_LON], [MAX_LAT, MAX_LON]]]
    }

    ws.send(json.dumps(subscribe_message))

socket = "wss://stream.aisstream.io/v0/stream"

ws = websocket.WebSocketApp(socket,
                            on_message=on_message,
                            on_open=on_open)

ws.run_forever()


