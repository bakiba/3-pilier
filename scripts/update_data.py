#!/usr/bin/env python3
"""ADDS pension-fund data updater for the GitHub Pages site.
Usage: python3 scripts/update_data.py site/data
Downloads the last ADDS report of every month (Jan 2021 -> today), parses all funds,
and writes monthly.json, summary.json, annual.json and report.json into <workdir>.
Month-end reports up to Nov 2026 are listed below; later ones are found by probing
https://adds.m7.sk/storage/adds_YY_MM_DD.pdf for each day of the month, newest first.
"""
import re, sys, os, json, math, subprocess, datetime as dt, urllib.request

KNOWN = """2021-01-29 https://adds.sk/preview-file/ADDS_21_01_29.pdf
2021-02-26 https://adds.sk/preview-file/ADDS_21_02_26.pdf
2021-03-26 https://adds.sk/preview-file/ADDS_21_03_26.pdf
2021-04-30 https://adds.sk/preview-file/ADDS_21_04_30.pdf
2021-05-28 https://adds.sk/preview-file/ADDS_21_05_28.pdf
2021-06-25 https://adds.sk/preview-file/ADDS_21_06_25.pdf
2021-07-30 https://adds.sk/preview-file/ADDS_21_07_30.pdf
2021-08-27 https://adds.sk/preview-file/ADDS_21_08_27.pdf
2021-09-24 https://adds.sk/preview-file/ADDS_21_09_24.pdf
2021-10-29 https://adds.sk/preview-file/adds_21_10_29-35.pdf
2021-11-26 https://adds.sk/preview-file/adds_21_11_26-47.pdf
2021-12-31 https://adds.sk/preview-file/adds_21_12_31-69.pdf
2022-01-28 https://adds.sk/preview-file/adds_22_01_28-81.pdf
2022-02-25 https://adds.sk/preview-file/adds_22_02_25-97.pdf
2022-03-25 https://adds.sk/preview-file/adds_22_03_25-109.pdf
2022-04-29 https://adds.sk/preview-file/adds_22_04_29-125.pdf
2022-05-27 https://adds.sk/preview-file/adds_22_05_27-137.pdf
2022-06-24 https://adds.sk/preview-file/adds_22_06_24-147.pdf
2022-07-29 https://adds.sk/preview-file/adds_22_07_29-159.pdf
2022-08-26 https://adds.sk/preview-file/adds_22_08_26-171.pdf
2022-09-30 https://adds.sk/preview-file/adds_22_09_30-183.pdf
2022-10-28 https://adds.sk/preview-file/adds_22_10_28-193.pdf
2022-11-25 https://adds.sk/preview-file/adds_22_11_25-203.pdf
2022-12-30 https://adds.sk/preview-file/adds_22_12_30-231.pdf
2023-01-27 https://adds.sk/preview-file/adds_23_01_27-243.pdf
2023-02-24 https://adds.sk/preview-file/adds_23_02_24-255.pdf
2023-03-31 https://adds.sk/preview-file/adds_23_03_31-269.pdf
2023-04-28 https://adds.sk/preview-file/adds_23_04_28-274.pdf
2023-05-26 https://adds.sk/preview-file/adds_23_05_26-280.pdf
2023-06-30 https://adds.sk/preview-file/adds_23_06_30-288.pdf
2023-07-28 https://adds.sk/preview-file/adds_23_07_28-293.pdf
2023-08-31 https://adds.sk/preview-file/adds_23_08_31-301.pdf
2023-09-29 https://adds.sk/preview-file/adds_23_09_29-307.pdf
2023-10-27 https://adds.sk/preview-file/adds_23_10_27-312.pdf
2023-11-24 https://adds.m7.sk/storage/adds_23_11_24.pdf
2023-12-29 https://adds.m7.sk/storage/adds_23_12_29.pdf
2024-01-26 https://adds.m7.sk/storage/adds_24_01_26.pdf
2024-02-23 https://adds.m7.sk/storage/adds_24_02_23.pdf
2024-03-28 https://adds.m7.sk/storage/adds_24_03_28.pdf
2024-04-26 https://adds.m7.sk/storage/adds_24_04_26.pdf
2024-05-31 https://adds.m7.sk/storage/adds_24_05_31.pdf
2024-06-28 https://adds.m7.sk/storage/adds_24_06_28.pdf
2024-07-26 https://adds.m7.sk/storage/adds_24_07_26.pdf
2024-08-30 https://adds.m7.sk/storage/adds_24_08_30.pdf
2024-09-27 https://adds.m7.sk/storage/adds_24_09_27.pdf
2024-10-31 https://adds.m7.sk/storage/adds_24_10_31.pdf
2024-11-29 https://adds.m7.sk/storage/adds_24_11_29.pdf
2024-12-27 https://adds.m7.sk/storage/adds_24_12_27.pdf
2025-01-31 https://adds.m7.sk/storage/adds_25_01_31.pdf
2025-02-28 https://adds.m7.sk/storage/adds_25_02_28.pdf
2025-03-28 https://adds.m7.sk/storage/adds_25_03_28.pdf
2025-04-25 https://adds.m7.sk/storage/adds_25_04_25.pdf
2025-05-30 https://adds.m7.sk/storage/adds_25_05_30.pdf
2025-06-27 https://adds.m7.sk/storage/adds_25_06_27.pdf
2025-07-25 https://adds.m7.sk/storage/adds_25_07_25.pdf
2025-08-28 https://adds.m7.sk/storage/adds_25_08_28.pdf
2025-09-26 https://adds.m7.sk/storage/adds_25_09_26.pdf
2025-10-31 https://adds.m7.sk/storage/adds_25_10_31.pdf
2025-11-28 https://adds.m7.sk/storage/adds_25_11_28.pdf
2025-12-23 https://adds.m7.sk/storage/adds_25_12_23.pdf
2026-01-30 https://adds.m7.sk/storage/adds_26_01_30.pdf
2026-02-27 https://adds.m7.sk/storage/adds_26_02_27.pdf
2026-03-27 https://adds.m7.sk/storage/adds_26_03_27.pdf
2026-04-30 https://adds.m7.sk/storage/adds_26_04_30.pdf
2026-05-29 https://adds.m7.sk/storage/adds_26_05_29.pdf
2026-06-26 https://adds.m7.sk/storage/adds_26_06_26.pdf
2026-07-31 https://adds.m7.sk/storage/adds_26_07_31.pdf
2026-08-28 https://adds.m7.sk/storage/adds_26_08_28.pdf
2026-09-25 https://adds.m7.sk/storage/adds_26_09_25.pdf
2026-10-30 https://adds.m7.sk/storage/adds_26_10_30.pdf
2026-11-27 https://adds.m7.sk/storage/adds_26_11_27.pdf"""
PATTERN = "https://adds.m7.sk/storage/adds_{:%y_%m_%d}.pdf"
import tempfile
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PDF = os.environ.get("PDF_CACHE") or tempfile.mkdtemp(prefix="adds_pdf_"); os.makedirs(PDF, exist_ok=True)

def fetch(url, path):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read()
        if r.status == 200 and data[:4] == b"%PDF":
            open(path, "wb").write(data); return True
    except Exception:
        pass
    return False

def month_end_reports():
    found = []
    for line in KNOWN.strip().splitlines():
        d, u = line.split()
        p = os.path.join(PDF, d + ".pdf")
        if os.path.exists(p) or fetch(u, p): found.append((d, u))
        else: print("WARN could not download", u, file=sys.stderr)
    today = dt.date.today()
    m = dt.date(2026, 12, 1)
    while m <= today:
        nxt = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        day = min(today, nxt - dt.timedelta(days=1))
        while day >= m:
            u = PATTERN.format(day); p = os.path.join(PDF, day.isoformat() + ".pdf")
            if fetch(u, p): found.append((day.isoformat(), u)); break
            day -= dt.timedelta(days=1)
        m = nxt
    return found

COMP = [("Doplnková dôchodková spoločnosť Tatra banky", "Tatra banka DDS"), ("NN Tatry", "NN Tatry-Sympatia"),
        ("Stabilita", "Stabilita"), ("STABILITA", "Stabilita"), ("UNIQA", "UNIQA")]
EN = {'Comfort life 2070':'Comfort Life 2070','Comfort life 2060':'Comfort Life 2060','Comfort life 2050':'Comfort Life 2050','Comfort life 2040':'Comfort Life 2040','Comfort life 2030':'Comfort Life 2030','Comfort life 2020':'Comfort Life 2020',
 'Konzervatívny':'Conservative','Rastový':'Growth','Vyvážený':'Balanced','Indexový':'Index','konzervatívny':'Conservative','vyvážený':'Balanced','akciový':'Equity','indexový':'Index',
 'Príspevkový':'Contributory (mixed)','Globálny akciový':'Global Equity','Indexový globálny':'Global Index','Dôchodkový výplatný':'Payout','výplatný':'Payout','Výplatný':'Payout'}
CAT = {'Conservative':'Conservative','Contributory (mixed)':'Balanced','Balanced':'Balanced','Growth':'Growth','Equity':'Equity','Global Equity':'Equity','Index':'Index','Global Index':'Index','Payout':'Payout'}
num = lambda s: float(s.replace('\xa0','').replace(' ','').replace(',','.').replace('€','').replace('%',''))
pct = lambda s: float(s.replace(',', '.'))

def norm(raw):
    n = raw.replace('*','').strip().replace(',','').replace('Prispevkovy','Príspevkový').replace('Prispevkový','Príspevkový')
    n = n.replace('Stabilita príspevkový','Stabilita vyvážený príspevkový')
    n = re.sub(r'\s+',' ',n).replace(' d.d.f.','').replace(' príspevkový','').replace('Stabilita ','')
    m = re.match(r'Comfort [lL]ife (\d{4})', n)
    if m: return 'Comfort life ' + m.group(1)
    return n

def parse(path):
    t = subprocess.run(['pdftotext','-layout',path,'-'],capture_output=True,text=True).stdout
    typ = None; cols = None; out = []
    for line in t.splitlines():
        if line.startswith('Príspevkové'): typ='contributory'; continue
        if line.startswith('Výplatné'): typ='payout'; continue
        if 'p.a.' in line and '5 rokov' in line and '10 rokov' in line:
            cols = {'3m': line.index('3 mesiace')+9, '1y': line.index('1 rok')+5, '5y': line.index('5 rokov p.a.')+12, '10y': line.index('10 rokov p.a.')+13}
        comp = next((c for p,c in COMP if line.startswith(p)), None)
        if not comp or not typ: continue
        m = re.search(r'\s(0,\d{4,6})\s*€?\s+([\d ]+,\d{2})\s*€(.*)$', line)
        if not m: print('WARN unparsed line:', line.strip(), file=sys.stderr); continue
        left = re.sub(r'^(Doplnková dôchodková spoločnosť Tatra banky, a\.s\.|NN Tatry - Sympatia, d\.d\.s\., a\.s\.?|S[tT][aA][bB][iI][lL][iI][tT][aA], d\.d\.s\., a\.s\.?|UNIQA d\.d\.s\., a\.s\.)\s*','', line[:m.start()].strip())
        toks = [(mm.end(), pct(mm.group(1))) for mm in re.finditer(r'(-?\d+,\d{2})%', line)]
        off = None
        if cols and toks:
            off = {'ytd': toks[0][1], 'inception': toks[-1][1]}
            for e, v in toks[1:-1]: off[min(cols, key=lambda c: abs(cols[c]-e))] = v
        out.append(dict(type=typ, company=comp, sk=norm(left), price=num(m.group(1)), nav=num(m.group(2)),
                        ytd=toks[0][1] if toks else None, official=off))
    return out

reports = month_end_reports()
reports.sort()
funds = {}; unknown = set()
for d, u in reports:
    for x in parse(os.path.join(PDF, d + '.pdf')):
        en = EN.get(x['sk'])
        if en is None: en = x['sk']; unknown.add(x['company'] + ' | ' + x['sk'])
        cat = 'Lifecycle' if en.startswith('Comfort') else CAT.get(en, 'Other')
        fid = x['company'] + ' – ' + en
        f = funds.setdefault(fid, dict(fund=fid, company=x['company'], name=en, sk=x['sk'], type=x['type'], category=cat, series=[], ytd={}, official=None))
        f['series'].append((d, x['price'], round(x['nav'])))
        f['ytd'][d] = x['ytd']; f['official'] = x['official']
last = reports[-1][0]; last_year = last[:4]
monthly, summary, annual = [], [], []
for f in sorted(funds.values(), key=lambda f: (f['type'], f['company'], f['name'])):
    s = f['series']; base = s[0][1]; p = [q[1] for q in s]
    for d, pr, nv in s:
        monthly.append(dict(date=d, fund=f['fund'], company=f['company'], type=f['type'], category=f['category'], price=pr, nav=nv, index=round(pr/base*100, 3)))
    rets = [p[i]/p[i-1]-1 for i in range(1, len(p))]
    vol = None
    if len(rets) >= 12:
        mu = sum(rets)/len(rets); vol = round(math.sqrt(sum((q-mu)**2 for q in rets)/(len(rets)-1))*math.sqrt(12)*100, 2)
    pk = p[0]; dd = 0
    for v in p: pk = max(pk, v); dd = min(dd, v/pk-1)
    yrs = (dt.date.fromisoformat(s[-1][0]) - dt.date.fromisoformat(s[0][0])).days/365.25
    cagr = round(((p[-1]/p[0])**(1/yrs)-1)*100, 2) if yrs >= 1 else None
    active = s[-1][0] == last
    o = (f['official'] or {}) if active else {}
    summary.append(dict(fund=f['fund'], company=f['company'], fund_name=f['name'], fund_name_sk=f['sk'], type=f['type'], category=f['category'],
        active='yes' if active else 'no (closed or merged)', price=p[-1], nav=s[-1][2], ytd=o.get('ytd'), r3m=o.get('3m'), r1y=o.get('1y'),
        r5y=o.get('5y'), r10y=o.get('10y'), since_inception=o.get('inception'), cagr_since_first=cagr, volatility=vol,
        max_drawdown=round(dd*100, 2), first_month=s[0][0][:7], last_date=s[-1][0]))
    first_year = s[0][0][:4]
    for d, pr, nv in s:
        if d[5:7] == '12' and d[:4] < last_year and f['ytd'].get(d) is not None:
            y = d[:4]
            partial = y == first_year and s[0][0][5:7] != '01'
            annual.append(dict(fund=f['fund'], company=f['company'], type=f['type'], category=f['category'], year=y, ret=f['ytd'][d], partial='yes' if partial else 'no'))
if len(reports) < 72 or len(funds) < 20:
    sys.exit(f"ERROR: only {len(reports)} reports / {len(funds)} funds parsed - leaving data unchanged")
src = {"source": "ADDS – Asociácia doplnkových dôchodkových spoločností (https://adds.sk), weekly reports 'Údaje o doplnkových dôchodkových fondoch'",
       "latest_report": last, "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
for name, rows in (("monthly", monthly), ("summary", summary), ("annual", annual)):
    json.dump(dict(src, rows=rows), open(os.path.join(OUT, name + ".json"), "w"), ensure_ascii=False, separators=(",", ":"))
rep = dict(latest_report=last, latest_url=reports[-1][1], months=len(reports), funds=len(funds), unknown_funds=sorted(unknown))
json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False))
