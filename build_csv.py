import pandas as pd
import numpy as np

df = pd.read_csv('ships_all.csv')

HORMUZ_LON = 56.5

# ── Clean & enrich ────────────────────────────────────────────────────────────
df['name']        = df['name'].fillna('').astype(str).str.strip()
df['country']     = df['country'].fillna('').astype(str).str.strip()
df['ship_type']   = df['ship_type'].fillna('').astype(str).str.strip()
df['destination'] = df['destination'].fillna('').astype(str).str.strip()
df['imo']         = df['imo'].replace(0, '').astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
df['mmsi']        = df['mmsi'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
df['speed_knots'] = pd.to_numeric(df['speed_knots'], errors='coerce').round(1)
df['draught']     = pd.to_numeric(df['draught'],     errors='coerce').round(1)
df['gross_ton']   = pd.to_numeric(df['gross_ton'],   errors='coerce').replace(0, np.nan).astype('Int64')
df['deadweight']  = pd.to_numeric(df['deadweight'],  errors='coerce').replace(0, np.nan).astype('Int64')
df['year_built']  = pd.to_numeric(df['year_built'],  errors='coerce').replace(0, np.nan).astype('Int64')
df['lat']         = df['lat'].round(5)
df['lon']         = df['lon'].round(5)

# Zone label
def zone_label(row):
    lon, lat = row['lon'], row['lat']
    if lon <= HORMUZ_LON:
        if lat >= 28.5 and lon <= 50.5:  return 'Kuwait Waters'
        elif lat >= 26.0:                 return 'Northern Persian Gulf'
        else:                             return 'Southern Persian Gulf'
    else:
        if 55.5 <= lon <= 58.5 and 25.5 <= lat <= 27.0: return 'Strait of Hormuz'
        elif lon <= 62.0:                 return 'Gulf of Oman'
        elif lat >= 15.0:                 return 'Arabian Sea (North)'
        elif lon >= 75.0:                 return 'Sri Lanka Waters'
        else:                             return 'Arabian Sea (South)'

df['sub_zone'] = df.apply(zone_label, axis=1)
df['side']     = df['lon'].apply(lambda x: 'LEFT'  if x <= HORMUZ_LON else 'RIGHT')

# ── Split ─────────────────────────────────────────────────────────────────────
left  = df[df['side'] == 'LEFT'].copy().reset_index(drop=True)
right = df[df['side'] == 'RIGHT'].copy().reset_index(drop=True)

# ── Column mapping ────────────────────────────────────────────────────────────
COL_MAP = {
    'name':         'Vessel Name',
    'country':      'Flag / Country',
    'ship_type':    'Vessel Type',
    'imo':          'IMO Number',
    'mmsi':         'MMSI',
    'lat':          'Latitude',
    'lon':          'Longitude',
    'destination':  'Destination',
    'speed_knots':  'Speed (knots)',
    'draught':      'Draught (m)',
    'gross_ton':    'Gross Tonnage',
    'deadweight':   'Deadweight (t)',
    'year_built':   'Year Built',
    'sub_zone':     'Zone / Area',
    'scraped_at':   'Data Timestamp',
}

COLS = list(COL_MAP.keys())

left  = left[COLS].rename(columns=COL_MAP)
right = right[COLS].rename(columns=COL_MAP)

# Add serial number
left.insert(0,  'S.No', range(1, len(left)  + 1))
right.insert(0, 'S.No', range(1, len(right) + 1))

# Replace 0 / 'nan' with blank for clean look
for df_side in [left, right]:
    for col in df_side.columns:
        df_side[col] = df_side[col].astype(str).str.strip()
        df_side[col] = df_side[col].replace({'0': '', 'nan': '', '0.0': '', '<NA>': '', 'None': ''})

# ── Write LEFT CSV ────────────────────────────────────────────────────────────
left_file = 'Hormuz_LEFT_Side_Kuwait.csv'
with open(left_file, 'w', encoding='utf-8-sig', newline='') as f:
    f.write('STRAIT OF HORMUZ - LEFT SIDE (KUWAIT / PERSIAN GULF)\n')
    f.write('Direction: Strait of Hormuz  -->  Persian Gulf  -->  Kuwait\n')
    f.write(f'Total Vessels: {len(left)}\n')
    f.write(f'Zones Covered: Kuwait Waters | Northern Persian Gulf | Southern Persian Gulf | Strait of Hormuz\n')
    f.write(f'Data Source: VesselFinder AIS (Real-Time)\n')
    f.write(f'Generated: {df["scraped_at"].iloc[0]}\n')
    f.write('\n')

left.to_csv(left_file, index=False, mode='a', encoding='utf-8-sig')
print(f'Saved: {left_file}  ({len(left)} vessels)')

# ── Write RIGHT CSV ───────────────────────────────────────────────────────────
right_file = 'Hormuz_RIGHT_Side_SriLanka.csv'
with open(right_file, 'w', encoding='utf-8-sig', newline='') as f:
    f.write('STRAIT OF HORMUZ - RIGHT SIDE (GULF OF OMAN / ARABIAN SEA / SRI LANKA)\n')
    f.write('Direction: Strait of Hormuz  -->  Gulf of Oman  -->  Arabian Sea  -->  Sri Lanka\n')
    f.write(f'Total Vessels: {len(right)}\n')
    f.write(f'Zones Covered: Gulf of Oman | Arabian Sea (North) | Arabian Sea (South) | Sri Lanka Waters\n')
    f.write(f'Data Source: VesselFinder AIS (Real-Time)\n')
    f.write(f'Generated: {df["scraped_at"].iloc[0]}\n')
    f.write('\n')

right.to_csv(right_file, index=False, mode='a', encoding='utf-8-sig')
print(f'Saved: {right_file}  ({len(right)} vessels)')

# ── Summary ───────────────────────────────────────────────────────────────────
print(f'\nTotal vessels: {len(df)}')
print(f'  LEFT  (Kuwait side)    : {len(left)} vessels')
for z in left["Zone / Area"].unique():
    print(f'    - {z}: {(left["Zone / Area"]==z).sum()}')
print(f'  RIGHT (Sri Lanka side) : {len(right)} vessels')
for z in right["Zone / Area"].unique():
    print(f'    - {z}: {(right["Zone / Area"]==z).sum()}')
