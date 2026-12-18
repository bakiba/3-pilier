# Slovak pension funds – 2nd and 3rd pillar performance

An interactive, public web page comparing Slovak pension funds:

- **2nd pillar** (starobné dôchodkové sporenie, managed by d.s.s.) – shown by default, at `#pillar2`
- **3rd pillar** (doplnkové dôchodkové sporenie, managed by d.d.s.) – at `#pillar3`

For each pillar: risk vs return, growth of €100, official returns by period, worst falls, calendar-year returns, assets over time and a full sortable table, with filters by fund type and colouring by company or fund type.

The page is plain HTML + JavaScript (d3 is bundled in `site/vendor/`), hosted for free on GitHub Pages with no server, sign-in or tracking. Data is refreshed every Saturday by GitHub Actions.

## Data sources

| Pillar | Source | Reports |
|---|---|---|
| 2nd | Asociácia dôchodkových správcovských spoločností (ADSS) | weekly *“Údaje o dôchodkových fondoch”*, <https://adss.sk/zhodnotenie-vo-fondoch> |
| 3rd | Asociácia doplnkových dôchodkových spoločností (ADDS) | weekly *“Údaje o doplnkových dôchodkových fondoch”*, <https://adds.sk/zhodnotenie-fondov> |

The last report of each month is used, from **January 2015 for the 2nd pillar** and **January 2021 for the 3rd pillar** – the start of each association's online archive. The current month shows the latest report. 2nd-pillar report links are read from the ADSS archive (`?year=YYYY`) on every run; 3rd-pillar month-end links up to Nov 2026 are listed in the script and later ones are found by probing the report address pattern.

ADDS's site notice (<https://adds.sk/prevadzkovatel>) allows using, storing, passing on and reproducing the information, provided the source is cited and the information is not altered. No separate reuse terms were found on adss.sk, so the same rules are applied to both sources. This site therefore:

- shows the associations' figures (unit values, net asset values, official returns) exactly as published;
- clearly labels its own calculations (growth of €100, return since Jan 2021, volatility, worst fall, totals, English names, fund-type grouping and the linking of renamed funds) as not coming from the associations;
- names the source on the page, and says it is not affiliated with the associations or the pension companies and is not investment advice.

### Renamed and merged funds

Fund histories are linked across renames (each link checked by unit-price and asset continuity):

- 2nd pillar (listed under today's company): ING → NN (Mar 2015); Aegon merged into NN (Nov 2019) – Aegon SOLID continues as NN Solid and Aegon INDEX as NN Index Global; AXA → UNIQA (Jan 2021); DSS Poštovej banky → 365.life (Jul 2021) → Kooperativa (Jun 2023); NN Index → Index Euro (Nov 2019) → Rešpekt (Nov 2021); VÚB Generali MIX → SMART (Jun 2022); Allianz PROGRES akciový → indexový (May 2023). Shown as closed: Kooperativa BENEFIT (to Nov 2016), NN Tradícia and Aegon VITAL (to Oct 2019, merged into NN Solid and NN Dynamika), Kooperativa's equity fund, formerly PROSPERITA (to Apr 2023).
- 3rd pillar: Stabilita príspevkový → Stabilita vyvážený (Apr 2023); Tatra banka Comfort Life 2020 merged into Comfort Life 2030 (Sep 2025).

## Files

```
site/index.html                     the page (pillar switch, charts, table)
site/data/pillar2/*.json            2nd-pillar data used by the page (rebuilt weekly)
site/data/pillar3/*.json            3rd-pillar data used by the page (rebuilt weekly)
site/vendor/d3.min.js               d3 v7.9.0 (ISC licence, see d3-LICENSE.txt)
scripts/update_data.py              downloads the reports and rebuilds site/data/pillarN
.github/workflows/main.yml          weekly update + GitHub Pages deploy
```

## If an update fails

Each pillar is updated independently. If one fails, the site keeps that pillar's previous data, the other pillar is still published, and the run is marked failed (GitHub emails you). The script refuses to write data if it finds too few monthly reports (144 for the 2nd pillar, 72 for the 3rd) or too few funds.

Check `site/data/pillarN/report.json` after a run:

- `unknown_funds` – fund names the script doesn't recognise (a new or renamed fund). They appear under the fund type “Other” until a mapping is added (`P2_FUNDS` or `P3_EN`/`P3_CAT` in `scripts/update_data.py`).
- `warnings` – suspicious jumps in a fund's unit price, or a published year-to-date return that doesn't match the unit-price change; usually a sign that two different funds were linked by mistake.

## Run it locally

Needs Python 3 and `pdftotext` (poppler-utils):

```
python3 scripts/update_data.py --pillar 2 site/data/pillar2
python3 scripts/update_data.py --pillar 3 site/data/pillar3
python3 -m http.server -d site     # then open http://localhost:8000
```

Set `PDF_CACHE=/some/folder` to keep downloaded reports between runs.
