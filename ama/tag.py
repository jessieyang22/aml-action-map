"""Tag each FinCEN consent order with the compliance failures it describes, and pull the penalty.

Tags are keyword counts over the full order text. A tag counts when its terms appear at least MIN_HITS times,
so a single boilerplate mention does not count. Each tag maps to the analyst work Sphinx's agents do.
"""
import json, re
from pathlib import Path
import pandas as pd
from . import fincen

ROOT = Path(__file__).resolve().parent.parent
MIN_HITS = 2
TAGS = {
    "kyc_cdd": r"customer due diligence|know your customer|\bkyc\b|\bcdd\b|customer identification program|\bcip\b",
    "edd_high_risk": r"enhanced due diligence|\bedd\b|high[- ]risk customer",
    "beneficial_ownership": r"beneficial owner",
    "transaction_monitoring": r"transaction monitoring|monitoring system|surveillance system",
    "alert_backlog": r"backlog",
    "sar_failures": r"(fail\w*|did not|late|untimely) (to )?(timely )?(file|report)\w* (sars?|suspicious activity)|unfiled sars?|failed to file",
    "sanctions_pep_media": r"\bofac\b|sanctioned|sanctions (list|screening|program|compliance|evasion)|politically exposed|\bpeps?\b|negative news|adverse media",
    "staffing": r"understaff|insufficient(ly)? staff|inadequate(ly)? staff|staffing|lack of (adequate )?resources|insufficient resources",
}
SPHINX = {  # what Sphinx's agents do, per its YC page: KYC decisions, adverse media, PEP, sanctions, UBO, false-alert reduction
    "kyc_cdd": "KYC/CDD reviews", "edd_high_risk": "EDD on high-risk customers", "beneficial_ownership": "UBO identification",
    "alert_backlog": "alert backlog triage", "transaction_monitoring": "alert review volume",
    "sanctions_pep_media": "sanctions, PEP, and adverse media screening", "staffing": "analyst capacity",
}
PEN = re.compile(r"(?:impos\w*|assess\w*|pay)\s+(?:a\s+)?(?:total\s+)?civil money penalty\s+(?:in the amount\s+)?(?:of\s+)?\$\s?([\d,\.]+)\s*(million|billion)?", re.I | re.S)


LOOSE = re.compile(r"civil money penalty[^$]{0,120}?\$\s?([\d,\.]+)\s*(million|billion)?", re.I | re.S)


def penalty(t):
    """Largest amount in 'impose/assess a civil money penalty of $X' or 'civil money penalty ... $X' phrasing.
    Statutory per-violation maximums in the legal background section are smaller, so the max is the assessed penalty."""
    vals = []
    for m in list(PEN.finditer(t)) + list(LOOSE.finditer(t)):
        v = float(m.group(1).replace(",", "").rstrip("."))
        mult = {"million": 1e6, "billion": 1e9}.get((m.group(2) or "").lower(), 1)
        vals.append(v * mult)
    return max(vals) if vals else None


def snippet(t, pat, width=160):
    m = re.search(pat, t, re.I)
    if not m:
        return None
    s = t[max(0, m.start() - width):m.end() + width]
    return re.sub(r"\s+", " ", s).strip()


def main():
    rows = json.loads((ROOT / "data" / "raw" / "fincen_rows.json").read_text())
    out = []
    for r in rows:
        if not re.search(r"Bank|Trust|Association|LLC|Inc|Corp|Limited|N\.A\.|LP|Casino|Company|Services|Paxful", r["title"]):
            continue  # an individual, not a firm
        t = re.sub(r"\s+", " ", fincen.text(r["url"]))
        low = t.lower()
        hits = {k: len(re.findall(p, low)) for k, p in TAGS.items()}
        tags = [k for k, n in hits.items() if n >= MIN_HITS]
        firm = re.sub(r"^In the Matter of ", "", r["title"]).strip()
        out.append(dict(firm=firm, date=r["date"], year=int(r["date"][:4]), sector=r["cells"][-1] if len(r["cells"]) > 3 else "",
                        penalty_usd=penalty(t), tags=";".join(tags),
                        sphinx_fit="; ".join(SPHINX[k] for k in tags if k in SPHINX),
                        backlog_quote=snippet(t, r"backlog"), url=r["url"], **{f"n_{k}": v for k, v in hits.items()}))
    df = pd.DataFrame(out).sort_values("date", ascending=False)
    df.to_csv(ROOT / "samples" / "fincen_aml_actions.csv", index=False)
    return df


if __name__ == "__main__":
    df = main()
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(df[["date", "firm", "sector", "penalty_usd", "tags"]].to_string())


def summary(df):
    out = {"actions": int(len(df)), "years": f"{df.year.min()}-{df.year.max()}",
           "total_penalties_usd": float(df.penalty_usd.sum()),
           "by_year": df.groupby("year").agg(n=("firm", "size"), penalties_usd=("penalty_usd", "sum")).reset_index().to_dict("records"),
           "by_sector": df.sector.fillna("").replace("", "Unlisted").value_counts().to_dict()}
    tags = df.tags.fillna("").str.split(";").explode()
    out["tag_counts"] = tags[tags != ""].value_counts().to_dict()
    rec = df[df.year >= 2023]
    t3 = rec.tags.fillna("").str.split(";").explode()
    out["tag_counts_2023_on"] = {"actions": int(len(rec)), **t3[t3 != ""].value_counts().to_dict()}
    return out
