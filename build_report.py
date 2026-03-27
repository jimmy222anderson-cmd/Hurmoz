import pandas as pd
import numpy as np
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import datetime, timezone

# ── Load ──────────────────────────────────────────────────────────────────────
left   = pd.read_csv('Hormuz_LEFT_Side_Kuwait.csv',    skiprows=7, encoding='utf-8-sig')
right  = pd.read_csv('Hormuz_RIGHT_Side_SriLanka.csv', skiprows=7, encoding='utf-8-sig')
all_df = pd.concat([left, right], ignore_index=True)
for df in [left, right, all_df]:
    df.columns = df.columns.str.strip()
    df.replace('', np.nan, inplace=True)

generated = datetime.now(timezone.utc).strftime('%d %B %Y, %H:%M UTC')

# ── Low-level helpers ─────────────────────────────────────────────────────────
def shd(cell, color):
    pr = cell._tc.get_or_add_tcPr()
    e = OxmlElement('w:shd')
    e.set(qn('w:val'), 'clear'); e.set(qn('w:color'), 'auto'); e.set(qn('w:fill'), color)
    pr.append(e)

def borders(cell, color='CCCCCC', sz='4'):
    pr = cell._tc.get_or_add_tcPr()
    b = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        t = OxmlElement(f'w:{edge}')
        t.set(qn('w:val'), 'single'); t.set(qn('w:sz'), sz)
        t.set(qn('w:space'), '0');    t.set(qn('w:color'), color)
        b.append(t)
    pr.append(b)

def cell_pad(cell, top=40, bottom=40, left=80, right=80):
    pr = cell._tc.get_or_add_tcPr()
    m = OxmlElement('w:tcMar')
    for side, val in (('top', top), ('bottom', bottom), ('left', left), ('right', right)):
        e = OxmlElement(f'w:{side}')
        e.set(qn('w:w'), str(val)); e.set(qn('w:type'), 'dxa')
        m.append(e)
    pr.append(m)

def fmt(cell, text, size=11, bold=False, color='1A1A2E',
        align=WD_ALIGN_PARAGRAPH.LEFT, italic=False):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(0)
    r = p.add_run(str(text) if text not in (None, '', 'nan', float('nan')) else '-')
    r.font.name = 'Calibri'; r.font.size = Pt(size)
    r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

def col_w(table, widths_cm):
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)

def heading(doc, text, level=1):
    colors = {1: '1F3864', 2: '1A5276', 3: '117A65'}
    sizes  = {1: 13, 2: 12, 3: 11}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after  = Pt(3)
    r = p.add_run(text)
    r.font.name = 'Calibri'; r.font.size = Pt(sizes[level])
    r.font.bold = True; r.font.color.rgb = RGBColor.from_string(colors[level])
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bot = OxmlElement('w:bottom')
    bot.set(qn('w:val'), 'single'); bot.set(qn('w:sz'), '4')
    bot.set(qn('w:space'), '1');    bot.set(qn('w:color'), colors[level])
    pBdr.append(bot); pPr.append(pBdr)

def body(doc, text, size=11, color='333333', space_after=4, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(space_after)
    r = p.add_run(text)
    r.font.name = 'Calibri'; r.font.size = Pt(size)
    r.font.italic = italic; r.font.color.rgb = RGBColor.from_string(color)

def make_table(doc, headers, rows_data, hdr_bg='1F3864', widths=None, center_all=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        shd(c, hdr_bg); borders(c, color='FFFFFF', sz='4')
        cell_pad(c, 50, 50, 80, 80)
        fmt(c, h, size=11, bold=True, color='FFFFFF',
            align=WD_ALIGN_PARAGRAPH.CENTER)
    # Data
    for ri, row_vals in enumerate(rows_data):
        row = t.add_row()
        bg = 'EEF2F7' if ri % 2 == 0 else 'FFFFFF'
        for ci, val in enumerate(row_vals):
            c = row.cells[ci]
            shd(c, bg); borders(c, color='D5D8DC', sz='2')
            cell_pad(c, 40, 40, 80, 80)
            align = WD_ALIGN_PARAGRAPH.CENTER if center_all else (
                WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER)
            v = str(val) if pd.notna(val) and str(val) not in ('nan', '0', '') else '-'
            fmt(c, v, size=11, color='1A1A2E', align=align)
    if widths:
        col_w(t, widths)
    return t

def spacer(doc, size=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(size)

# ── Document setup ────────────────────────────────────────────────────────────
doc = Document()
for sec in doc.sections:
    sec.top_margin    = Cm(1.5)
    sec.bottom_margin = Cm(1.5)
    sec.left_margin   = Cm(1.8)
    sec.right_margin  = Cm(1.8)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 1 — SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════

# ── Title banner ──────────────────────────────────────────────────────────────
bt = doc.add_table(rows=1, cols=1)
bt.alignment = WD_TABLE_ALIGNMENT.CENTER
bc = bt.rows[0].cells[0]
shd(bc, '1F3864'); borders(bc, color='1F3864')
bc.paragraphs[0].clear()
bp = bc.paragraphs[0]
bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
bp.paragraph_format.space_before = Pt(8)
bp.paragraph_format.space_after  = Pt(8)
t1 = bp.add_run('STRAIT OF HORMUZ')
t1.font.name = 'Calibri'; t1.font.size = Pt(22); t1.font.bold = True
t1.font.color.rgb = RGBColor.from_string('FFFFFF')
bp.add_run('\n')
t2 = bp.add_run('Maritime Vessel Intelligence Report')
t2.font.name = 'Calibri'; t2.font.size = Pt(13)
t2.font.color.rgb = RGBColor.from_string('AED6F1')
bp.add_run('\n')
t3 = bp.add_run(f'VesselFinder AIS  |  {generated}  |  UNCLASSIFIED')
t3.font.name = 'Calibri'; t3.font.size = Pt(10)
t3.font.color.rgb = RGBColor.from_string('D6EAF8')
bc.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

spacer(doc, 5)

# ── KPI row (1 row x 6 cols) ──────────────────────────────────────────────────
kpis = [
    ('TOTAL VESSELS',    str(len(all_df)),                           '1F3864'),
    ('LEFT SIDE',        f"{len(left)}\nKuwait / Persian Gulf",      '1A5276'),
    ('RIGHT SIDE',       f"{len(right)}\nArabian Sea / Sri Lanka",   '922B21'),
    ('FLAG STATES',      str(all_df['Flag / Country'].nunique()),     '117A65'),
    ('VESSEL TYPES',     str(all_df['Vessel Type'].nunique()),        '6E2F8A'),
    ('WITH DESTINATION', str(all_df['Destination'].notna().sum()),    'B7770D'),
]
kt = doc.add_table(rows=1, cols=6)
kt.alignment = WD_TABLE_ALIGNMENT.CENTER
kt.style = 'Table Grid'
for i, (label, value, color) in enumerate(kpis):
    c = kt.rows[0].cells[i]
    shd(c, color); borders(c, color='FFFFFF', sz='6')
    cell_pad(c, 60, 60, 60, 60)
    c.paragraphs[0].clear()
    cp = c.paragraphs[0]; cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lines = value.split('\n')
    vr = cp.add_run(lines[0])
    vr.font.name = 'Calibri'; vr.font.size = Pt(18); vr.font.bold = True
    vr.font.color.rgb = RGBColor.from_string('FFFFFF')
    if len(lines) > 1:
        cp.add_run('\n')
        sr = cp.add_run(lines[1])
        sr.font.name = 'Calibri'; sr.font.size = Pt(8)
        sr.font.color.rgb = RGBColor.from_string('D6EAF8')
    cp.add_run('\n')
    lr = cp.add_run(label)
    lr.font.name = 'Calibri'; lr.font.size = Pt(8); lr.font.bold = True
    lr.font.color.rgb = RGBColor.from_string('D6EAF8')
    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

spacer(doc, 5)

# ── 3-column summary tables side by side ─────────────────────────────────────
zone_counts = all_df['Zone / Area'].value_counts().reset_index()
zone_counts.columns = ['Zone', 'Count']
zone_counts['Side'] = zone_counts['Zone'].apply(
    lambda z: 'LEFT' if any(x in z for x in ['Kuwait','Persian','Hormuz']) else 'RIGHT')
zone_counts['%'] = (zone_counts['Count'] / len(all_df) * 100).round(1).astype(str) + '%'

type_counts = all_df['Vessel Type'].value_counts().head(8).reset_index()
type_counts.columns = ['Vessel Type', 'Count']

flag_counts = all_df['Flag / Country'].value_counts().head(8).reset_index()
flag_counts.columns = ['Country', 'Count']

outer = doc.add_table(rows=1, cols=3)
outer.alignment = WD_TABLE_ALIGNMENT.CENTER
for ci in range(3):
    shd(outer.rows[0].cells[ci], 'FFFFFF')
    borders(outer.rows[0].cells[ci], color='FFFFFF')
    outer.rows[0].cells[ci].width = Cm(5.8)

def inner_table(cell, title, title_color, headers, rows_data, hdr_bg):
    cell.paragraphs[0].clear()
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(3)
    r = p.add_run(title)
    r.font.name = 'Calibri'; r.font.size = Pt(11); r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(title_color)
    t = cell.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        shd(c, hdr_bg); borders(c, color='FFFFFF', sz='4')
        cell_pad(c, 40, 40, 60, 60)
        fmt(c, h, size=10, bold=True, color='FFFFFF', align=WD_ALIGN_PARAGRAPH.CENTER)
    for ri, vals in enumerate(rows_data):
        row = t.add_row()
        bg = 'EEF2F7' if ri % 2 == 0 else 'FFFFFF'
        for ci2, v in enumerate(vals):
            c = row.cells[ci2]
            shd(c, bg); borders(c, color='D5D8DC', sz='2')
            cell_pad(c, 30, 30, 60, 60)
            fmt(c, str(v), size=10, color='1A1A2E',
                align=WD_ALIGN_PARAGRAPH.LEFT if ci2 == 0 else WD_ALIGN_PARAGRAPH.CENTER)

inner_table(outer.rows[0].cells[0], 'VESSEL DISTRIBUTION BY ZONE', '1F3864',
    ['Zone', 'Side', 'Count', '%'],
    [[r['Zone'], r['Side'], r['Count'], r['%']] for _, r in zone_counts.iterrows()],
    '1F3864')

inner_table(outer.rows[0].cells[1], 'TOP VESSEL TYPES', '1A5276',
    ['Vessel Type', 'Count'],
    [[r['Vessel Type'], r['Count']] for _, r in type_counts.iterrows()],
    '1A5276')

inner_table(outer.rows[0].cells[2], 'TOP FLAG STATES', '922B21',
    ['Country', 'Count'],
    [[r['Country'], r['Count']] for _, r in flag_counts.iterrows()],
    '922B21')

spacer(doc, 4)

# ── Coverage strip ────────────────────────────────────────────────────────────
ct = doc.add_table(rows=1, cols=1)
ct.alignment = WD_TABLE_ALIGNMENT.CENTER
cc = ct.rows[0].cells[0]
shd(cc, 'EBF5FB'); borders(cc, color='AED6F1', sz='4')
cell_pad(cc, 50, 50, 100, 100)
fmt(cc, 'Coverage:  Kuwait Waters  |  Northern Persian Gulf  |  Southern Persian Gulf  |  '
        'Strait of Hormuz  |  Gulf of Oman  |  Arabian Sea (N/S)  |  Sri Lanka Waters',
    size=10, color='1A5276', align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 2 — EXECUTIVE SUMMARY + FLEET STATISTICS
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()

heading(doc, '1.  EXECUTIVE SUMMARY')
body(doc,
    f"This report presents a real-time maritime vessel intelligence assessment for the Strait of Hormuz "
    f"corridor — one of the world's most strategically critical maritime chokepoints. "
    f"A total of {len(all_df)} vessels were identified and tracked across the full corridor spanning "
    f"from Kuwait in the northwest to Sri Lanka in the southeast.", space_after=4)
body(doc,
    f"The Strait of Hormuz (approx. 56.5\u00b0E) is the central reference point. Vessels west of Hormuz "
    f"are classified as LEFT side (Persian Gulf / Kuwait) and vessels east are classified as RIGHT side "
    f"(Gulf of Oman / Arabian Sea / Sri Lanka). Data captured on {generated}.", space_after=6)

heading(doc, '2.  FLEET STATISTICS')
heading(doc, '2.1  Overall Summary', level=2)

stats = [
    ('Total Vessels Tracked',                str(len(all_df))),
    ('LEFT Side — Kuwait / Persian Gulf',    str(len(left))),
    ('RIGHT Side — Arabian Sea / Sri Lanka', str(len(right))),
    ('Unique Flag States',                   str(all_df['Flag / Country'].nunique())),
    ('Unique Vessel Types',                  str(all_df['Vessel Type'].nunique())),
    ('Vessels with Valid IMO',               str(all_df['IMO Number'].notna().sum())),
    ('Vessels with Destination Data',        str(all_df['Destination'].notna().sum())),
    ('Data Capture Timestamp',               generated),
]
st = doc.add_table(rows=len(stats), cols=2)
st.style = 'Table Grid'
st.alignment = WD_TABLE_ALIGNMENT.LEFT
for i, (k, v) in enumerate(stats):
    kc = st.rows[i].cells[0]; vc = st.rows[i].cells[1]
    bg = 'EEF2F7' if i % 2 == 0 else 'FFFFFF'
    shd(kc, 'D6EAF8' if i % 2 == 0 else 'EBF5FB')
    shd(vc, bg)
    borders(kc, color='AED6F1', sz='2'); borders(vc, color='AED6F1', sz='2')
    cell_pad(kc, 50, 50, 80, 80); cell_pad(vc, 50, 50, 80, 80)
    kc.width = Cm(9); vc.width = Cm(7)
    fmt(kc, k, size=11, bold=True, color='1A1A2E', align=WD_ALIGN_PARAGRAPH.LEFT)
    fmt(vc, v, size=11, color='1A1A2E', align=WD_ALIGN_PARAGRAPH.CENTER)

spacer(doc, 6)

heading(doc, '2.2  Vessels by Zone', level=2)
make_table(doc,
    ['Zone / Area', 'Side', 'Vessel Count', '% of Total'],
    [[r['Zone'], r['Side'], r['Count'], r['%']] for _, r in zone_counts.iterrows()],
    hdr_bg='1F3864', widths=[7.0, 4.0, 3.0, 2.5], center_all=False)

spacer(doc, 6)

heading(doc, '2.3  Vessels by Type', level=2)
tc2 = all_df['Vessel Type'].value_counts().head(15).reset_index()
tc2.columns = ['Vessel Type', 'Count']
tc2['% of Total'] = (tc2['Count'] / len(all_df) * 100).round(1).astype(str) + '%'
make_table(doc,
    ['Vessel Type', 'Count', '% of Total'],
    tc2.values.tolist(),
    hdr_bg='1A5276', widths=[9.0, 3.0, 3.0], center_all=False)

spacer(doc, 6)

heading(doc, '2.4  Top Flag States', level=2)
fc2 = all_df['Flag / Country'].value_counts().head(12).reset_index()
fc2.columns = ['Flag / Country', 'Vessel Count']
make_table(doc,
    ['Flag / Country', 'Vessel Count'],
    fc2.values.tolist(),
    hdr_bg='922B21', widths=[10.0, 4.0], center_all=False)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 3 — LEFT SIDE VESSELS
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()

heading(doc, '3.  LEFT SIDE — KUWAIT / PERSIAN GULF')
body(doc,
    f"{len(left)} vessels operating in the Persian Gulf corridor from the Strait of Hormuz "
    f"westward to Kuwait, covering major oil export terminals, offshore platforms, and tanker traffic.",
    space_after=4)

lz = left['Zone / Area'].value_counts().reset_index()
lz.columns = ['Zone', 'Count']
make_table(doc, ['Zone / Area', 'Vessel Count'],
    lz.values.tolist(), hdr_bg='1A5276', widths=[11.0, 3.5], center_all=False)

spacer(doc, 5)
heading(doc, f'3.1  Vessel Listing — LEFT Side  (showing 50 of {len(left)})', level=2)

ls = left[['S.No','Vessel Name','Flag / Country','Vessel Type',
           'Latitude','Longitude','Destination','Speed (knots)','Zone / Area']].head(50)
make_table(doc,
    list(ls.columns), ls.values.tolist(),
    hdr_bg='1A5276',
    widths=[1.0, 4.2, 3.2, 3.5, 1.8, 1.8, 3.2, 2.0, 3.5],
    center_all=False)

body(doc, f'Full dataset ({len(left)} vessels): Hormuz_LEFT_Side_Kuwait.csv',
     size=10, color='777777', italic=True, space_after=0)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 4 — RIGHT SIDE VESSELS
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()

heading(doc, '4.  RIGHT SIDE — GULF OF OMAN / ARABIAN SEA / SRI LANKA')
body(doc,
    f"{len(right)} vessels operating east of the Strait of Hormuz, covering the Gulf of Oman, "
    f"Arabian Sea, and Sri Lanka waters — handling container, bulk, and tanker traffic between "
    f"the Middle East and South/Southeast Asia.",
    space_after=4)

rz = right['Zone / Area'].value_counts().reset_index()
rz.columns = ['Zone', 'Count']
make_table(doc, ['Zone / Area', 'Vessel Count'],
    rz.values.tolist(), hdr_bg='922B21', widths=[11.0, 3.5], center_all=False)

spacer(doc, 5)
heading(doc, f'4.1  Vessel Listing — RIGHT Side  (all {len(right)} vessels)', level=2)

rs = right[['S.No','Vessel Name','Flag / Country','Vessel Type',
            'Latitude','Longitude','Destination','Speed (knots)','Zone / Area']]
make_table(doc,
    list(rs.columns), rs.values.tolist(),
    hdr_bg='922B21',
    widths=[1.0, 4.2, 3.2, 3.5, 1.8, 1.8, 3.2, 2.0, 3.5],
    center_all=False)

body(doc, f'Full dataset ({len(right)} vessels): Hormuz_RIGHT_Side_SriLanka.csv',
     size=10, color='777777', italic=True, space_after=0)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 5 — NOTABLE VESSELS
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()

heading(doc, '5.  NOTABLE VESSELS')

all_df['Deadweight (t)'] = pd.to_numeric(all_df['Deadweight (t)'], errors='coerce')
large = all_df[all_df['Deadweight (t)'] > 100000].sort_values('Deadweight (t)', ascending=False)

heading(doc, '5.1  Very Large Vessels  (DWT > 100,000 t)', level=2)
lv = large[['Vessel Name','Flag / Country','Vessel Type','Deadweight (t)','Destination','Zone / Area']]
make_table(doc, list(lv.columns), lv.values.tolist(),
    hdr_bg='1A5276', widths=[4.2, 3.2, 3.5, 2.5, 3.2, 3.5], center_all=False)

spacer(doc, 6)
heading(doc, '5.2  LNG & LPG Tankers', level=2)
gas = all_df[all_df['Vessel Type'].str.contains('LNG|LPG', na=False)]
gv = gas[['Vessel Name','Flag / Country','Vessel Type','Destination','Speed (knots)','Zone / Area']]
make_table(doc, list(gv.columns), gv.values.tolist(),
    hdr_bg='117A65', widths=[4.2, 3.2, 3.0, 3.2, 2.2, 3.5], center_all=False)

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 6 — DISCLAIMER
# ═══════════════════════════════════════════════════════════════════════════════
doc.add_page_break()

heading(doc, '6.  DISCLAIMER & DATA NOTES')
for i, line in enumerate([
    'All vessel positions are derived from AIS transmissions via VesselFinder and are accurate as of the data capture timestamp.',
    'AIS data may be incomplete for vessels that have disabled transponders or are in areas with limited AIS coverage.',
    'This report is intended for informational and analytical purposes only.',
    'Vessel positions, speeds, and destinations are subject to change. Do not use for navigational purposes.',
    f'Report generated: {generated}',
], 1):
    body(doc, f'{i}.  {line}', size=11, color='444444', space_after=5)

# ── Footer ────────────────────────────────────────────────────────────────────
for sec in doc.sections:
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; fp.clear()
    fr = fp.add_run(
        f'Strait of Hormuz Maritime Intelligence Report  |  {generated}  |  VesselFinder AIS  |  UNCLASSIFIED')
    fr.font.name = 'Calibri'; fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor.from_string('999999')

# ── Save ──────────────────────────────────────────────────────────────────────
out = 'Strait_of_Hormuz_Intelligence_Report_v5.docx'
doc.save(out)
print(f'Saved: {out}')
print(f'  Page 1: Summary  (KPIs + Zone/Type/Flag side-by-side)')
print(f'  Page 2: Executive Summary + Fleet Statistics')
print(f'  Page 3: LEFT Side — {len(left)} vessels')
print(f'  Page 4: RIGHT Side — {len(right)} vessels')
print(f'  Page 5: Notable Vessels')
print(f'  Page 6: Disclaimer')
