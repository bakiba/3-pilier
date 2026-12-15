# Slovak 3rd-pillar pension funds – performance comparison

An interactive, public web page comparing Slovak supplementary pension funds (doplnkové dôchodkové sporenie, 3rd pillar): risk vs return, growth of €100, official returns by period, worst falls, calendar-year returns, assets over time and a full sortable table, with filters by fund type.

The page is plain HTML + JavaScript (d3 is bundled in `site/vendor/`), so it can be hosted for free on GitHub Pages with no server, sign-in or tracking.

## Data source

Asociácia doplnkových dôchodkových spoločností (ADDS) – weekly reports *“Údaje o doplnkových dôchodkových fondoch”*, published at <https://adds.sk/zhodnotenie-fondov>. The last report of each month since January 2021 is used; the current month shows the latest report.

ADDS's site notice (<https://adds.sk/prevadzkovatel>) allows using, storing, passing on and reproducing the information, provided the source is cited and the information is not altered. This site therefore:

- shows ADDS figures (unit values, net asset values, official returns) exactly as published;
- clearly labels its own calculations (growth of €100, return since Jan 2021, volatility, worst fall, totals, English names and fund-type grouping) as not coming from ADDS;
- names ADDS as the source on the page, and says it is not affiliated with ADDS or the pension companies and is not investment advice.

## Files

```
site/index.html                 the page
site/data/*.json                data used by the page (rebuilt weekly)
site/vendor/d3.min.js           d3 v7.9.0 (ISC licence, see d3-LICENSE.txt)
scripts/update_data.py          downloads ADDS reports and rebuilds site/data
.github/workflows/update-and-deploy.yml   weekly update + GitHub Pages deploy
```

## Publish it (one-time, ~5 minutes)

1. Create a free account at <https://github.com> if you don't have one.
2. Create a new **public** repository (e.g. `pension-funds`). Don't add a README.
3. Upload the contents of this folder: on the empty repo page click **uploading an existing file**, drag in everything from this folder (including the hidden `.github` folder – on a Mac press Cmd+Shift+. in Finder to show it), and click **Commit changes**.
   Alternatively, with git: `git init && git add . && git commit -m "Initial site" && git branch -M main && git remote add origin https://github.com/<you>/pension-funds.git && git push -u origin main`
4. In the repo go to **Settings → Pages**, and under **Build and deployment → Source** choose **GitHub Actions**.
5. Go to **Actions → Update data and deploy site → Run workflow**. After a minute or two the site is live at `https://<you>.github.io/pension-funds/`.

From then on it updates itself every Saturday morning. You can also press **Run workflow** any time.

If GitHub shows a yellow banner in the Actions tab asking to enable workflows, click to enable them. GitHub pauses scheduled workflows in repositories with no activity for 60 days; the weekly data commits count as activity, so this normally doesn't happen.

## If an update fails

GitHub emails you when a scheduled run fails, and the site keeps showing the previous data. The script stops without publishing if it finds fewer than 72 monthly reports or 20 funds. Common causes: adds.sk changed the report address or layout, or a fund was added or renamed. New fund names that the script doesn't know are listed as `unknown_funds` in `site/data/report.json` and show under the fund type “Other” until a mapping is added to `EN`/`CAT` in `scripts/update_data.py`.

To run it locally: `python3 scripts/update_data.py site/data` (needs Python 3 and `pdftotext` from poppler-utils), then `python3 -m http.server -d site` and open <http://localhost:8000>.
