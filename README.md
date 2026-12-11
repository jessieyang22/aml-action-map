# aml-action-map

A map of every firm-level FinCEN AML enforcement action from 2021 through 2026. Each consent order is tagged with the specific compliance failures it describes, and each firm with the analyst work those failures point to.

It is an independent side project built only on public enforcement orders from fincen.gov. It is not affiliated with Sphinx or FinCEN. Only firm-level public records are included. The one action against an individual in this window is excluded.

## Why

[Sphinx](https://www.ycombinator.com/companies/sphinx) (YC Fall 2024, San Francisco) builds AI agents that do compliance analyst work for banks and fintechs: KYC decisions, adverse media checks, PEP and sanctions screening, and UBO identification, with a stated goal of cutting manual reviews. Enforcement orders are the most public record of where that manual work breaks. They also show which kinds of institutions get hit and what failures regulators write down.

## What I built

1. **Collector** (`ama/fincen.py`). Parses the FinCEN enforcement actions table and downloads each consent order PDF. Text is extracted with pypdf.
2. **Tagger** (`ama/tag.py`). Counts failure keywords across each order's full text. A tag counts only when its terms appear at least twice. The eight tags are KYC/CDD, EDD on high-risk customers, beneficial ownership, transaction monitoring, alert backlog, SAR filing failures, sanctions/PEP/adverse media, and staffing. Each tag maps to a "why Sphinx fits" note. The tagger also pulls the assessed civil money penalty and a quote around any mention of a backlog.
3. **Outputs.** `samples/fincen_aml_actions.csv` has one row per action: firm, date, sector, penalty, tags, why Sphinx fits, backlog quote, and source PDF. `samples/summary.json` has the counts.

## Results

- **17 firm actions** from January 2021 to October 2026, with $6.85bn in penalties as stated in the orders. By sector, that is 8 banks, 4 money services businesses (mostly crypto), 2 broker-dealers, 1 casino, and 2 unlisted.
- **What goes wrong, across all 17:**
  - SAR filing failures appear in 15
  - transaction monitoring in 13
  - KYC/CDD in 12
  - sanctions, PEP, or adverse media in 10
  - EDD on high-risk customers in 9
  - staffing in 6
  - beneficial ownership in 5
- **Since 2023 (11 actions):** KYC/CDD shows up in 9, and every 2026 order (Bank of America, UBS, and Canaccord) carries KYC/CDD, EDD, beneficial ownership, and screening tags together.
- **Backlogs are explicit in 3 orders:**
  - USAA FSB (2022): "a total backlog of around 90,000 un-reviewed alerts and 6,900 un-reviewed cases" at the end of 2021, expected to grow to 120,000 alerts
  - Shinhan Bank America (2023): "a 17-month backlog of alerts"
  - TD Bank (2024): "backlogs from insufficient staffing" while AML spending stayed flat

That backlog of unreviewed alerts is the work Sphinx says its agents take off analysts' desks.

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install requests pandas pypdf pytest
curl -s -A "research" https://www.fincen.gov/news/enforcement-actions/ -o data/raw/fincen_list.html
.venv/bin/python -c "from ama import fincen; import json; json.dump([r for r in fincen.rows() if r['date']>='2021-01-01'], open('data/raw/fincen_rows.json','w'))"
.venv/bin/python -m ama.tag
.venv/bin/python -m pytest -q
```

## Limits

- FinCEN only. OCC, Federal Reserve, FDIC, and NYDFS orders carry most bank AML cases, but their public data came as HTML lists or a search app with no bulk export, which was not workable in one evening. The Fed's bulk JSON stops in 2018. Adding OCC and NYDFS orders is the obvious next step.
- Tags come from keyword counts, not a reading of each order. Mentions of a statute or of FinCEN guidance can trigger a tag.
- Penalties are parsed from the order text. Several are global settlements in which FinCEN credits amounts paid to other agencies.
- An enforcement action is a lead signal, not a statement that a firm still has the problem.
