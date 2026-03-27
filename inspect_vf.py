import requests, re

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'}

r = requests.get('https://www.vesselfinder.com/vessels/details/9548990', headers=headers, timeout=15)
text = r.text

# Save full page for inspection
with open('vf_page.html', 'w', encoding='utf-8') as f:
    f.write(text)

print("Page saved, length:", len(text))

# Look for key data patterns
for pattern, label in [
    (r'<title>(.*?)</title>', 'TITLE'),
    (r'"name"\s*:\s*"([^"]+)"', 'JSON name'),
    (r'"vesselName"\s*:\s*"([^"]+)"', 'vesselName'),
    (r'"shipType"\s*:\s*"([^"]+)"', 'shipType'),
    (r'"imo"\s*:\s*(\d+)', 'IMO'),
    (r'"mmsi"\s*:\s*"?(\d+)"?', 'MMSI'),
    (r'"flag"\s*:\s*"([^"]+)"', 'flag'),
    (r'"lat"\s*:\s*([\d\.\-]+)', 'lat'),
    (r'"lon"\s*:\s*([\d\.\-]+)', 'lon'),
    (r'"speed"\s*:\s*([\d\.]+)', 'speed'),
    (r'"destination"\s*:\s*"([^"]+)"', 'destination'),
    (r'"draught"\s*:\s*([\d\.]+)', 'draught'),
]:
    m = re.search(pattern, text, re.IGNORECASE)
    if m:
        print(f"{label}: {m.group(1)}")
