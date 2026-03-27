# Strait of Hormuz — Maritime Vessel Intelligence

Real-time AIS vessel tracking and intelligence report for the Strait of Hormuz corridor, spanning from **Kuwait** (left/west) to **Sri Lanka** (right/east).

## Overview

This project scrapes live AIS vessel data from [VesselFinder](https://www.vesselfinder.com) and generates:
- Two structured CSV files (LEFT side & RIGHT side of Hormuz)
- A professional Word intelligence report

## Coverage

```
Kuwait  <──  Persian Gulf  <──  Strait of Hormuz  ──>  Gulf of Oman  ──>  Arabian Sea  ──>  Sri Lanka
```

| Zone | Side |
|---|---|
| Kuwait Waters | LEFT |
| Northern Persian Gulf | LEFT |
| Southern Persian Gulf | LEFT |
| Strait of Hormuz | CENTER |
| Gulf of Oman | RIGHT |
| Arabian Sea (North/South) | RIGHT |
| Sri Lanka Waters | RIGHT |

## Files

| File | Description |
|---|---|
| `marine_scraper.py` | Main AIS scraper using VesselFinder binary API |
| `build_csv.py` | Builds LEFT/RIGHT professional CSVs from scraped data |
| `build_report.py` | Generates Word intelligence report |
| `Hormuz_LEFT_Side_Kuwait.csv` | All vessels on the LEFT (Kuwait) side |
| `Hormuz_RIGHT_Side_SriLanka.csv` | All vessels on the RIGHT (Sri Lanka) side |
| `Strait_of_Hormuz_Intelligence_Report_v5.docx` | Final Word report |

## Requirements

```bash
pip install requests pandas shapely python-docx
```

## Usage

```bash
# Step 1 — Scrape live vessel data
python marine_scraper.py

# Step 2 — Build CSVs
python build_csv.py

# Step 3 — Generate Word report
python build_report.py
```

## Data Source

- **VesselFinder AIS** — `https://www.vesselfinder.com`
- Live vessel positions, names, types, flags, destinations, speed, draught

## Output Sample

| Vessel Name | Flag | Type | Lat | Lon | Destination | Zone |
|---|---|---|---|---|---|---|
| RASHEEDA | Marshall Islands | LNG Tanker | 26.018 | 52.392 | FOR ORDERS | Northern Persian Gulf |
| KAZIMAH III | Kuwait | Crude Oil Tanker | 24.718 | 57.310 | SOHAR_OPL | Gulf of Oman |
