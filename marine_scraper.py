import requests
import struct
import json
import pandas as pd
import time
import random
from datetime import datetime, timezone
from shapely.geometry import Point, Polygon

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://www.vesselfinder.com/',
    'Accept': '*/*',
}

CF = 600000
HORMUZ_CENTER_LON = 56.5   # Ships west of this = LEFT (Kuwait), east = RIGHT (Sri Lanka)

REGION_POLYGON = Polygon([
    (46.5, 29.5), (48.0, 30.0), (50.0, 29.5), (52.0, 27.0),
    (54.0, 24.5), (56.5, 26.5), (58.0, 24.0), (60.5, 22.0),
    (63.0, 20.0), (65.0, 15.0), (68.0, 10.0), (72.0,  8.0),
    (80.0,  8.0), (82.0, 10.0), (75.0,  5.0), (60.0,  5.0),
    (45.0, 12.0), (43.0, 15.0), (43.0, 20.0), (44.0, 25.0),
    (46.5, 29.5),
])

LON_MIN, LAT_MIN, LON_MAX, LAT_MAX = 43.0, 5.0, 82.0, 30.5

# Detailed sub-zone labels
ZONE_LABELS = {
    'LEFT_Kuwait_Waters':       Polygon([(46.5,28.0),(46.5,30.5),(50.0,30.5),(50.0,28.0),(46.5,28.0)]),
    'LEFT_Northern_Persian_Gulf':Polygon([(50.0,26.0),(50.0,30.5),(56.5,30.5),(56.5,26.0),(50.0,26.0)]),
    'LEFT_Southern_Persian_Gulf':Polygon([(50.0,24.0),(50.0,26.0),(56.5,26.0),(56.5,24.0),(50.0,24.0)]),
    'CENTER_Strait_of_Hormuz':  Polygon([(55.5,25.5),(55.5,27.0),(58.5,27.0),(58.5,25.5),(55.5,25.5)]),
    'RIGHT_Gulf_of_Oman':       Polygon([(56.5,22.0),(56.5,26.5),(62.0,26.5),(62.0,22.0),(56.5,22.0)]),
    'RIGHT_Arabian_Sea_North':  Polygon([(55.0,15.0),(55.0,25.0),(75.0,25.0),(75.0,15.0),(55.0,15.0)]),
    'RIGHT_Arabian_Sea_South':  Polygon([(55.0, 5.0),(55.0,15.0),(75.0,15.0),(75.0, 5.0),(55.0, 5.0)]),
    'RIGHT_Sri_Lanka_Waters':   Polygon([(75.0, 5.0),(75.0,12.0),(82.0,12.0),(82.0, 5.0),(75.0, 5.0)]),
}

def get_side(lon):
    """LEFT = Kuwait/Persian Gulf side, RIGHT = Arabian Sea/Sri Lanka side"""
    return 'LEFT'  if lon <= HORMUZ_CENTER_LON else 'RIGHT'

def get_zone_label(lon, lat):
    pt = Point(lon, lat)
    for name, poly in ZONE_LABELS.items():
        if poly.contains(pt):
            return name
    return 'LEFT_Persian_Gulf' if lon <= HORMUZ_CENTER_LON else 'RIGHT_Arabian_Sea'

def fetch_ships_binary(lat_min, lat_max, lon_min, lon_max, zoom=6):
    bbox = f"{int(lon_min*CF)},{int(lat_min*CF)},{int(lon_max*CF)},{int(lat_max*CF)}"
    url  = f"https://www.vesselfinder.com/api/pub/mp2?bbox={bbox}&zoom={zoom}&mmsi=0&ref={int(random.random()*99999)}&mcbe=1"
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            return r.content if r.status_code == 200 else None
        except Exception as e:
            print(f"  Attempt {attempt+1} failed: {e}")
            time.sleep(5)
    return None

def decode_binary(data):
    if not data or len(data) < 12:
        return []
    ships, Y = [], struct.unpack_from('>H', data, 1)[0]
    I, P = 4 + Y, len(data)
    last_mmsi = struct.unpack_from('>i', data, I - 4)[0] if I >= 8 else 0
    while I < P:
        try:
            if I + 2 > P: break
            struct.unpack_from('>H', data, I)[0]; I += 2
            if I + 4 > P: break
            mmsi = struct.unpack_from('>i', data, I)[0]; I += 4
            if I + 8 > P: break
            lat = struct.unpack_from('>i', data, I)[0] / CF; I += 4
            lon = struct.unpack_from('>i', data, I)[0] / CF; I += 4
            if mmsi == last_mmsi:
                if I + 6 > P: break
                I += 6
            if I + 2 > P: break
            I += 1
            name_len = struct.unpack_from('B', data, I)[0]; I += 1
            if I + name_len > P: break
            name = data[I:I+name_len].decode('utf-8', errors='replace'); I += name_len
            if mmsi == last_mmsi and I + 4 <= P: I += 4
            if mmsi > 0:
                ships.append({'mmsi': mmsi, 'name': name.strip(),
                               'lat': round(lat, 5), 'lon': round(lon, 5)})
        except Exception:
            break
    return ships

def get_ship_details(mmsi):
    try:
        r = requests.get(f"https://www.vesselfinder.com/api/pub/click/{mmsi}",
                         headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

# ── Fetch & Decode ────────────────────────────────────────────────────────────
print("Fetching ships: Kuwait <-- Strait of Hormuz --> Sri Lanka")
raw = fetch_ships_binary(LAT_MIN, LAT_MAX, LON_MIN, LON_MAX, zoom=6)
if not raw:
    print("No data from API"); exit()

all_decoded  = decode_binary(raw)
in_polygon   = [s for s in all_decoded if REGION_POLYGON.contains(Point(s['lon'], s['lat']))]
print(f"Total ships in region: {len(in_polygon)}")

# ── Enrich with details ───────────────────────────────────────────────────────
left_ships, right_ships = [], []
scraped_at = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

for i, ship in enumerate(in_polygon):
    d = get_ship_details(ship['mmsi'])
    record = {
        'Ship Name':        d.get('name', ship['name']).strip(),
        'Ship Country':     d.get('country', ''),
        'Ship Type':        d.get('type', ''),
        'IMO Number':       d.get('imo', ''),
        'MMSI':             ship['mmsi'],
        'Latitude':         ship['lat'],
        'Longitude':        ship['lon'],
        'Destination':      d.get('dest', ''),
        'Speed (knots)':    d.get('ss', ''),
        'Draught (m)':      d.get('drm', ''),
        'Gross Tonnage':    d.get('gt', ''),
        'Deadweight (t)':   d.get('dw', ''),
        'Year Built':       d.get('y', ''),
        'Side':             get_side(ship['lon']),
        'Zone':             get_zone_label(ship['lon'], ship['lat']),
        'Data Timestamp':   scraped_at,
    }
    if record['Side'] == 'LEFT':
        left_ships.append(record)
    else:
        right_ships.append(record)

    print(f"  [{i+1}/{len(in_polygon)}] [{record['Side']}] {record['Ship Name']} | "
          f"{record['Ship Country']} | {record['Ship Type']} | "
          f"{record['Latitude']}, {record['Longitude']}")
    time.sleep(0.5)

print(f"\nLEFT side (Kuwait):    {len(left_ships)} ships")
print(f"RIGHT side (Sri Lanka): {len(right_ships)} ships")

# ── Build side-by-side DataFrame ─────────────────────────────────────────────
left_df  = pd.DataFrame(left_ships).reset_index(drop=True)
right_df = pd.DataFrame(right_ships).reset_index(drop=True)

# Add sequential ship number per side
left_df.insert(0,  'LEFT_#',  range(1, len(left_df)  + 1))
right_df.insert(0, 'RIGHT_#', range(1, len(right_df) + 1))

# Prefix all columns
left_df.columns  = [f'LEFT | {c}'  if c != 'LEFT_#'  else 'LEFT_#'  for c in left_df.columns]
right_df.columns = [f'RIGHT | {c}' if c != 'RIGHT_#' else 'RIGHT_#' for c in right_df.columns]

# Pad shorter side with empty rows so both align
max_rows = max(len(left_df), len(right_df))
left_df  = left_df.reindex(range(max_rows))
right_df = right_df.reindex(range(max_rows))

# Add a visual separator column between the two sides
separator = pd.DataFrame({'||| HORMUZ CENTER |||': [''] * max_rows})

# Combine side by side
combined = pd.concat([left_df, separator, right_df], axis=1)

# ── Save professional CSV ─────────────────────────────────────────────────────
output_file = 'Strait_of_Hormuz_Ships.csv'

# Write with a professional header block
with open(output_file, 'w', encoding='utf-8-sig') as f:
    f.write(f'STRAIT OF HORMUZ - MARITIME VESSEL INTELLIGENCE REPORT\n')
    f.write(f'Generated: {scraped_at}\n')
    f.write(f'Source: VesselFinder AIS Data\n')
    f.write(f'Region: Kuwait (Left/West) <-- Strait of Hormuz (Center) --> Sri Lanka (Right/East)\n')
    f.write(f'Total Vessels: {len(in_polygon)} | LEFT Side: {len(left_ships)} | RIGHT Side: {len(right_ships)}\n')
    f.write(f'Polygon Coverage: Persian Gulf, Strait of Hormuz, Gulf of Oman, Arabian Sea, Sri Lanka Waters\n')
    f.write('\n')

combined.to_csv(output_file, index=False, mode='a', encoding='utf-8-sig')

print(f"\nSaved -> {output_file}")
print(f"Columns: {len(combined.columns)} | Rows: {max_rows}")
print(f"LEFT  (Kuwait side)    : {len(left_ships)} ships")
print(f"RIGHT (Sri Lanka side) : {len(right_ships)} ships")
