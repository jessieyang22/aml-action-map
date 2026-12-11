"""FinCEN enforcement actions: parse the public list, download each consent order PDF, extract text."""
import re, time, html
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
BASE = "https://www.fincen.gov"
UA = {"User-Agent": "aml-action-map research (public data)"}


def rows():
    h = (RAW / "fincen_list.html").read_text()
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", h, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 3:
            continue
        pdf = re.search(r'href="?([^" >]+\.pdf)', tr)
        cells = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))).strip() for t in tds]
        date = next((c for c in cells if re.fullmatch(r"\d{2}/\d{2}/\d{4}", c)), None)
        if not (pdf and date):
            continue
        title = cells[0]
        out.append(dict(source="FinCEN", title=title, date=f"{date[6:]}-{date[:2]}-{date[3:5]}", cells=cells, url=BASE + pdf.group(1)))
    return out


def text(url):
    from pypdf import PdfReader
    f = RAW / ("fincen_" + url.rsplit("/", 1)[-1])
    if not f.exists():
        r = requests.get(url, headers=UA, timeout=120)
        r.raise_for_status()
        f.write_bytes(r.content)
        time.sleep(0.5)
    return "\n".join((p.extract_text() or "") for p in PdfReader(str(f)).pages)
