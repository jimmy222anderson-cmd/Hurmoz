import requests, re

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'}

r = requests.get('https://static.vesselfinder.net/web/vfmap/map.500103.js', headers=HEADERS, timeout=15)
text = r.text

# Find the getShipsOnMap method definition (not the worker function)
for m in re.finditer(r'getShipsOnMap\(\)', text):
    idx = m.start()
    print(f"\n--- getShipsOnMap() at {idx} ---")
    print(text[idx:idx+600])
