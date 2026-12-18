#!/usr/bin/env python3
"""Pension-fund data updater for the piliere-sk GitHub Pages site.

Usage:
  python3 scripts/update_data.py --pillar 2 site/data/pillar2   # 2nd pillar (ADSS, starobné dôchodkové sporenie)
  python3 scripts/update_data.py --pillar 3 site/data/pillar3   # 3rd pillar (ADDS, doplnkové dôchodkové sporenie)

For the chosen pillar it downloads the last published report of every month since the
start of the association's archive (Jan 2015 for the 2nd pillar, Jan 2021 for the 3rd),
parses every fund, and writes monthly.json, summary.json, annual.json and report.json
into the output folder. Nothing is written if the parsed data looks incomplete.
Needs Python 3 and `pdftotext` (poppler-utils).
"""
import argparse, datetime as dt, html, json, math, os, re, subprocess, sys, tempfile, urllib.request

P2_START = "2015-01"  # ADSS archive starts in Jan 2015
P3_START = "2021-01"  # ADDS archive starts in Jan 2021


# ----------------------------------------------------------------------------- helpers
def fetch(url, path=None, timeout=40):
    """Download url. With path: save a PDF there and return True/False. Without: return text."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "piliere-sk updater (+https://github.com/bakiba/piliere-sk)"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
        if path is None:
            return data.decode("utf-8", "replace")
        if data[:4] == b"%PDF":
            open(path, "wb").write(data)
            return True
    except Exception as e:
        if path is None:
            raise
        print(f"WARN download failed {url}: {e}", file=sys.stderr)
    return False if path else None


num = lambda s: float(s.replace("\xa0", "").replace(" ", "").replace(",", ".").replace("€", "").replace("%", ""))
pct = lambda s: float(s.replace(",", "."))


def pdf_text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout


def month_ends(dated_urls, start):
    """{date: url} -> sorted [(date, url)] keeping the last report of each month since start (YYYY-MM)."""
    last = {}
    for d in sorted(dated_urls):
        if d[:7] >= start:
            last[d[:7]] = d
    return [(d, dated_urls[d]) for d in sorted(last.values())]


def header_columns(line):
    """Character positions where the 3m / 1y / 5y / 10y return columns end, from a report header line."""
    cols = {}
    for key, pat in (("3m", r"3 mesiace"), ("1y", r"(?<!\d)1 rok(?!ov)"), ("5y", r"5 rokov p\.a\.?"), ("10y", r"10 rokov p\.a\.?")):
        m = re.search(pat, line)
        if m:
            cols[key] = m.end()
    return cols if len(cols) == 4 else None


def official_returns(tail_line, cols):
    """Map the % values of a fund row to ytd / 3m / 1y / 5y / 10y / inception using header positions."""
    toks = [(m.end(), pct(m.group(1))) for m in re.finditer(r"(-?\d+,\d+)%", tail_line)]
    toks = [t for t in toks if t[0] > cols["3m"] - 40]  # skip fee columns left of the returns block
    if not toks:
        return None
    out = {"ytd": toks[0][1], "inception": toks[-1][1]}
    for end, v in toks[1:-1]:
        out[min(cols, key=lambda c: abs(cols[c] - end))] = v
    return out


# ----------------------------------------------------------------------------- 3rd pillar (ADDS)
P3_KNOWN = """2021-01-29 https://adds.sk/preview-file/ADDS_21_01_29.pdf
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
P3_PATTERN = "https://adds.m7.sk/storage/adds_{:%y_%m_%d}.pdf"
P3_COMP = [("Doplnková dôchodková spoločnosť Tatra banky", "Tatra banka DDS"), ("NN Tatry", "NN Tatry-Sympatia"),
           ("Stabilita", "Stabilita"), ("STABILITA", "Stabilita"), ("UNIQA", "UNIQA")]
P3_EN = {'Comfort life 2070': 'Comfort Life 2070', 'Comfort life 2060': 'Comfort Life 2060', 'Comfort life 2050': 'Comfort Life 2050',
         'Comfort life 2040': 'Comfort Life 2040', 'Comfort life 2030': 'Comfort Life 2030', 'Comfort life 2020': 'Comfort Life 2020',
         'Konzervatívny': 'Conservative', 'Rastový': 'Growth', 'Vyvážený': 'Balanced', 'Indexový': 'Index', 'konzervatívny': 'Conservative',
         'vyvážený': 'Balanced', 'akciový': 'Equity', 'indexový': 'Index', 'Príspevkový': 'Contributory (mixed)', 'Globálny akciový': 'Global Equity',
         'Indexový globálny': 'Global Index', 'Dôchodkový výplatný': 'Payout', 'výplatný': 'Payout', 'Výplatný': 'Payout'}
P3_CAT = {'Conservative': 'Conservative', 'Contributory (mixed)': 'Balanced', 'Balanced': 'Balanced', 'Growth': 'Growth', 'Equity': 'Equity',
          'Global Equity': 'Equity', 'Index': 'Index', 'Global Index': 'Index', 'Payout': 'Payout'}


def p3_reports(pdf_dir):
    dated = dict(line.split() for line in P3_KNOWN.strip().splitlines())
    today = dt.date.today()
    m = dt.date(2026, 12, 1)
    while m <= today:  # months after the embedded list: probe newest day first
        nxt = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        day = min(today, nxt - dt.timedelta(days=1))
        while day >= m:
            u = P3_PATTERN.format(day)
            if fetch(u, os.path.join(pdf_dir, day.isoformat() + ".pdf")):
                dated[day.isoformat()] = u
                break
            day -= dt.timedelta(days=1)
        m = nxt
    return month_ends(dated, P3_START)


def p3_norm(raw):
    n = raw.replace('*', '').strip().replace(',', '').replace('Prispevkovy', 'Príspevkový').replace('Prispevkový', 'Príspevkový')
    n = n.replace('Stabilita príspevkový', 'Stabilita vyvážený príspevkový')
    n = re.sub(r'\s+', ' ', n).replace(' d.d.f.', '').replace(' príspevkový', '').replace('Stabilita ', '')
    m = re.match(r'Comfort [lL]ife (\d{4})', n)
    return 'Comfort life ' + m.group(1) if m else n


def p3_parse(path, unknown):
    typ = cols = None
    out = []
    for line in pdf_text(path).splitlines():
        if line.startswith('Príspevkové'): typ = 'contributory'; continue
        if line.startswith('Výplatné'): typ = 'payout'; continue
        cols = header_columns(line) or cols
        comp = next((c for p, c in P3_COMP if line.startswith(p)), None)
        if not comp or not typ:
            continue
        m = re.search(r'\s(0,\d{4,6})\s*€?\s+([\d ]+,\d{2})\s*€(.*)$', line)
        if not m:
            print('WARN unparsed line:', line.strip(), file=sys.stderr); continue
        left = re.sub(r'^(Doplnková dôchodková spoločnosť Tatra banky, a\.s\.|NN Tatry - Sympatia, d\.d\.s\., a\.s\.?|S[tT][aA][bB][iI][lL][iI][tT][aA], d\.d\.s\., a\.s\.?|UNIQA d\.d\.s\., a\.s\.)\s*', '', line[:m.start()].strip())
        sk = p3_norm(left)
        en = P3_EN.get(sk)
        if en is None:
            en = sk; unknown.add(comp + ' | ' + left)
        cat = 'Lifecycle' if en.startswith('Comfort') else P3_CAT.get(en, 'Other')
        ytd = re.match(r'\s*(-?\d+,\d+)%', m.group(3))
        out.append(dict(type=typ, company=comp, name=en, sk=sk, category=cat, price=num(m.group(1)), nav=num(m.group(2)),
                        ytd=pct(ytd.group(1)) if ytd else None, official=official_returns(line, cols) if cols else None))
    return out


# ----------------------------------------------------------------------------- 2nd pillar (ADSS)
P2_ARCHIVE = "https://adss.sk/zhodnotenie-vo-fondoch?year={}"
# (pattern on "company | fund" as printed in the report, company, English fund name, fund type)
# Earlier names are listed so that renamed and merged funds keep one continuous history (each link checked by
# unit-price and asset continuity). The company shown is today's:
#   ING -> NN (Mar 2015); Aegon merged into NN (Nov 2019): Aegon SOLID continues as NN Solid, Aegon INDEX as
#   NN Index Global, while NN Tradícia and Aegon VITAL ended; NN Index -> Index Euro (Nov 2019) -> Rešpekt (Nov 2021);
#   AXA -> UNIQA (Jan 2021); DSS Poštovej banky -> 365.life (Jul 2021) -> KOOPERATIVA (Jun 2023), its BENEFIT fund
#   ended Nov 2016 and PROSPERITA Apr 2023; VÚB Generali MIX -> SMART (Jun 2022);
#   Allianz PROGRES akciový -> indexový (May 2023).
P2_FUNDS = [
    (r'Allianz.*\|.*GARANT', 'Allianz', 'GARANT bond', 'Guaranteed bond'),
    (r'Allianz.*\|.*PROGRES', 'Allianz', 'PROGRES index', 'Index'),
    (r'\|.*Svetov', 'Kooperativa', 'Svetový index', 'Index'),
    (r'(Poštovej|365\.life|KOOPERATIVA).*\|.*(dlhopis|STABILITA)', 'Kooperativa', 'Bond', 'Guaranteed bond'),
    (r'(Poštovej|365\.life|KOOPERATIVA).*\|.*(PERSPEKT|indexov)', 'Kooperativa', 'ESG index', 'Index'),
    (r'(Poštovej|365\.life).*\|.*(PROSPERITA|akciov)', 'Kooperativa', 'Equity', 'Equity'),
    (r'Poštovej.*\|.*BENEFIT', 'Kooperativa', 'BENEFIT mixed', 'Mixed'),
    (r'(?i)^(NN|Aegon).*\|.*Solid', 'NN', 'Solid bond', 'Guaranteed bond'),
    (r'^(NN|ING).*\|.*Tradícia', 'NN', 'Tradícia bond', 'Guaranteed bond'),
    (r'^Aegon.*\|.*VITAL', 'NN', 'VITAL equity (ex-Aegon)', 'Equity'),
    (r'^Aegon.*\|.*INDEX', 'NN', 'Index Global', 'Index'),
    (r'^(NN|ING).*\|.*Harm', 'NN', 'Harmónia mixed', 'Mixed'),
    (r'^(NN|ING).*\|.*Dynamika', 'NN', 'Dynamika equity', 'Equity'),
    (r'^(NN|ING).*\|.*(Index Euro|Rešpekt|Index indexov)', 'NN', 'Rešpekt equity', 'Equity'),
    (r'^NN.*\|.*Index Global', 'NN', 'Index Global', 'Index'),
    (r'^(AXA|UNIQA).*\|.*Dlhopis', 'UNIQA', 'Bond', 'Guaranteed bond'),
    (r'^(AXA|UNIQA).*\|.*Akciov', 'UNIQA', 'Equity', 'Equity'),
    (r'^(AXA|UNIQA).*\|.*Indexov', 'UNIQA', 'Index', 'Index'),
    (r'VÚB.*\|.*KLASIK', 'VÚB Generali', 'KLASIK bond', 'Guaranteed bond'),
    (r'VÚB.*\|.*(MIX|SMART)', 'VÚB Generali', 'SMART innovative', 'Mixed'),
    (r'VÚB.*\|.*PROFIT', 'VÚB Generali', 'PROFIT equity', 'Equity'),
    (r'VÚB.*\|.*INDEX', 'VÚB Generali', 'INDEX', 'Index'),
]


def p2_reports(pdf_dir):
    dated = {}
    for year in range(int(P2_START[:4]), dt.date.today().year + 1):
        page = fetch(P2_ARCHIVE.format(year))
        for m in re.finditer(r'<a[^>]*href="([^"]*\.pdf)"[^>]*>(.*?)</a>', page, re.S):
            text = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', html.unescape(m.group(2)))).strip()
            d = re.fullmatch(r'(\d\d)\.(\d\d)\.(\d{4})', text)
            if not d or 'pocet' in m.group(1):
                continue
            u = m.group(1)
            dated[f'{d[3]}-{d[2]}-{d[1]}'] = u if u.startswith('http') else 'https://adss.sk/' + u.lstrip('/')
    return month_ends(dated, P2_START)


def p2_parse(path, unknown):
    cols = None
    out = []
    for line in pdf_text(path).splitlines():
        cols = header_columns(line) or cols
        m = re.search(r'\s(0,\d{4,6})\s*€\s+([\d ]+,\d{2})\s*€(.*)$', line)
        if not m:
            continue
        left = re.sub(r'\s+\d\d\.\d\d\.\d{4}$', '', line[:m.start()].rstrip())  # drop "dátum vzniku" column
        parts = re.split(r'\s{2,}', left.strip())
        if len(parts) < 2:
            continue
        company_raw, fund_raw = parts[0], ' '.join(parts[1:])
        key = f'{company_raw} | {fund_raw}'
        hit = next((f for f in P2_FUNDS if re.search(f[0], key)), None)
        if hit is None:
            unknown.add(key)
            hit = (None, company_raw, fund_raw, 'Other')
        tail = re.sub(r'^\s*0,\d+%\s+\d+,\d+%\s+0,\d+\s*', '', m.group(3))  # 2021–22 reports list fees before returns
        ytd = re.match(r'\s*(-?\d+,\d+)%', tail)
        out.append(dict(type='saving', company=hit[1], name=hit[2], sk=fund_raw, category=hit[3], price=num(m.group(1)),
                        nav=num(m.group(2)), ytd=pct(ytd.group(1)) if ytd else None,
                        official=official_returns(line, cols) if cols else None))
    return out


PILLARS = {
    2: dict(reports=p2_reports, parse=p2_parse, min_funds=15, min_months=144,
            source="ADSS – Asociácia dôchodkových správcovských spoločností (https://adss.sk/zhodnotenie-vo-fondoch), weekly reports 'Údaje o dôchodkových fondoch'"),
    3: dict(reports=p3_reports, parse=p3_parse, min_funds=20, min_months=72,
            source="ADDS – Asociácia doplnkových dôchodkových spoločností (https://adds.sk/zhodnotenie-fondov), weekly reports 'Údaje o doplnkových dôchodkových fondoch'"),
}


# ----------------------------------------------------------------------------- build
def build(pillar, out_dir):
    cfg = PILLARS[pillar]
    os.makedirs(out_dir, exist_ok=True)
    pdf_dir = os.environ.get("PDF_CACHE") or tempfile.mkdtemp(prefix=f"pillar{pillar}_pdf_")
    pdf_dir = os.path.join(pdf_dir, f"pillar{pillar}")
    os.makedirs(pdf_dir, exist_ok=True)

    reports = cfg["reports"](pdf_dir)
    funds, unknown, warnings = {}, set(), []
    for d, u in reports:
        p = os.path.join(pdf_dir, d + ".pdf")
        if not os.path.exists(p) and not fetch(u, p):
            sys.exit(f"ERROR: could not download {u}")
        rows = cfg["parse"](p, unknown)
        if not rows:
            sys.exit(f"ERROR: no fund rows parsed from {u}")
        for x in rows:
            fid = f"{x['company']} – {x['name']}"
            f = funds.setdefault(fid, dict(fund=fid, company=x['company'], name=x['name'], sk=x['sk'], type=x['type'],
                                           category=x['category'], series=[], ytd={}, official=None))
            if f['series'] and f['series'][-1][0] == d:
                warnings.append(f"{d}: two rows map to {fid}")
                continue
            f['series'].append((d, x['price'], round(x['nav'])))
            f['ytd'][d] = x['ytd']
            f['official'] = x['official']
            f['sk'] = x['sk']

    last = reports[-1][0]
    last_year = last[:4]
    if len(reports) < cfg["min_months"] or len(funds) < cfg["min_funds"]:
        sys.exit(f"ERROR: only {len(reports)} reports / {len(funds)} funds parsed - leaving data unchanged")

    monthly, summary, annual = [], [], []
    for f in sorted(funds.values(), key=lambda f: (f['type'], f['company'], f['name'])):
        s = f['series']
        p = [q[1] for q in s]
        for i in range(1, len(p)):  # a jump this big between month ends usually means two funds were joined by mistake
            if abs(p[i] / p[i - 1] - 1) > 0.2:
                warnings.append(f"{f['fund']}: unit price moved {p[i] / p[i - 1] - 1:+.1%} from {s[i - 1][0]} to {s[i][0]}")
        for d, pr, nv in s:
            monthly.append(dict(date=d, fund=f['fund'], company=f['company'], type=f['type'], category=f['category'],
                                price=pr, nav=nv, index=round(pr / p[0] * 100, 3)))
        rets = [p[i] / p[i - 1] - 1 for i in range(1, len(p))]
        vol = None
        if len(rets) >= 12:
            mu = sum(rets) / len(rets)
            vol = round(math.sqrt(sum((q - mu) ** 2 for q in rets) / (len(rets) - 1)) * math.sqrt(12) * 100, 2)
        pk, dd = p[0], 0
        for v in p:
            pk = max(pk, v); dd = min(dd, v / pk - 1)
        yrs = (dt.date.fromisoformat(s[-1][0]) - dt.date.fromisoformat(s[0][0])).days / 365.25
        cagr = round(((p[-1] / p[0]) ** (1 / yrs) - 1) * 100, 2) if yrs >= 1 else None
        active = s[-1][0] == last
        o = (f['official'] or {}) if active else {}
        summary.append(dict(fund=f['fund'], company=f['company'], fund_name=f['name'], fund_name_sk=f['sk'], type=f['type'],
                            category=f['category'], active='yes' if active else 'no (closed or merged)', price=p[-1], nav=s[-1][2],
                            ytd=o.get('ytd'), r3m=o.get('3m'), r1y=o.get('1y'), r5y=o.get('5y'), r10y=o.get('10y'),
                            since_inception=o.get('inception'), cagr_since_first=cagr, volatility=vol,
                            max_drawdown=round(dd * 100, 2), first_month=s[0][0][:7], last_date=s[-1][0]))
        first_year = s[0][0][:4]
        prev_dec = None
        for d, pr, nv in s:
            if d[5:7] == '12' and d[:4] < last_year and f['ytd'].get(d) is not None:
                y = d[:4]
                partial = y == first_year and s[0][0][5:7] != '01'
                annual.append(dict(fund=f['fund'], company=f['company'], type=f['type'], category=f['category'],
                                   year=y, ret=f['ytd'][d], partial='yes' if partial else 'no'))
                if prev_dec and abs((pr / prev_dec - 1) * 100 - f['ytd'][d]) > 1.5:  # sanity check of the parsed column
                    warnings.append(f"{f['fund']} {y}: published YTD {f['ytd'][d]}% vs unit-price change {(pr / prev_dec - 1) * 100:.2f}%")
            if d[5:7] == '12':
                prev_dec = pr

    meta = dict(source=cfg["source"], latest_report=last,
                generated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    for name, rows in (("monthly", monthly), ("summary", summary), ("annual", annual)):
        json.dump(dict(meta, rows=rows), open(os.path.join(out_dir, name + ".json"), "w"), ensure_ascii=False, separators=(",", ":"))
    rep = dict(pillar=pillar, latest_report=last, latest_url=reports[-1][1], months=len(reports), funds=len(funds),
               unknown_funds=sorted(unknown), warnings=warnings)
    json.dump(rep, open(os.path.join(out_dir, "report.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pillar", type=int, choices=(2, 3), required=True)
    ap.add_argument("out_dir")
    a = ap.parse_args()
    build(a.pillar, a.out_dir)
