"""Publication card with live reading statistics from the BJID article page.

Run weekly by .github/workflows/pub-stats.yml:
    python pub-stats/build.py
Reads https://bjid.org.br/en-estadisticas-S1413867026009293 (a public table of monthly HTML views
and PDF downloads), keeps a cache in pub-stats/data.json and redraws assets/card-publication-*.svg.
The card counts closed months only (through the month before the read), because the BJID page keeps
counting the current month day by day. If the page can't be read, the card is rebuilt from the cache."""
import datetime as dt
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from brand import PALETTES, circle, frame, svg, text  # noqa: E402

URL = "https://bjid.org.br/en-estadisticas-S1413867026009293"
CACHE = HERE / "data.json"
OUT = HERE.parent / "assets"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]


class Rows(HTMLParser):
    """Collects every table row as a list of cell texts."""
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def parse(html):
    """Monthly rows as {"month": "YYYY-MM", "html": int, "pdf": int}, oldest first."""
    p = Rows()
    p.feed(html)
    cols = {"html": 1, "pdf": 2}
    for r in p.rows:  # header row tells which column is which, if present
        low = [c.lower() for c in r]
        if any("html" in c for c in low) and any("pdf" in c for c in low):
            cols = {"html": next(i for i, c in enumerate(low) if "html" in c),
                    "pdf": next(i for i, c in enumerate(low) if "pdf" in c)}
    out = {}
    for r in p.rows:
        if not r:
            continue
        m = re.fullmatch(r"(\d{4})\s*[-/.]\s*(\d{1,2})", r[0])
        if not m or len(r) <= max(cols.values()):
            continue
        try:
            h, d = (int(r[cols[k]].replace(",", "").replace(".", "")) for k in ("html", "pdf"))
        except ValueError:
            continue
        out[f"{m[1]}-{int(m[2]):02d}"] = {"html": h, "pdf": d}
    rows = [{"month": k, **v} for k, v in sorted(out.items())]
    if len(rows) < 2:
        raise ValueError("no monthly rows found")
    return rows


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (profile stats; github.com/kvpergentino)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return parse(r.read().decode("utf-8", "replace"))


def card(rows, theme, fetched):
    p, W, H = PALETTES[theme], 1200, 300
    # BJID counts the running month as it goes, so the card uses closed months only:
    # the total and the chart both stop at the month before the read.
    this_month = f"{fetched:%Y-%m}" if fetched else None
    done = [r for r in rows if this_month is None or r["month"] < this_month]
    total = sum(r["html"] + r["pdf"] for r in done)
    last = done[-1]["month"]
    through = f'{MONTHS_LONG[int(last[5:]) - 1]} {last[:4]}'
    full = done[-10:]
    x0, x1, base, step, unit = 724, 1160, 246, 7.0, 10
    gap = (x1 - x0) / max(1, len(full) - 1)
    b = [frame(W, H, p, r=14),
         text(36, 78, "PseudomonIA", 44, p["text"], weight=600),
         text(36, 120, "Grounded RAG for antimicrobial prescribing,", 25, p["text2"], family="Sans"),
         text(36, 152, "anchored in the WHO AWaRe antibiotic book.", 25, p["text2"], family="Sans"),
         circle(44, 213, 6, stroke=p["mid"], sw=2.4),
         text(60, 220, "Published in the Brazilian Journal of Infectious Diseases, 2026", 21, p["text2"], weight=500),
         text(60, 252, "with Dr. Luis Felipe Silva Visconde", 21, p["mid"]),
         text(716, 74, f"{total:,}", 40, p["teal_text"], weight=600),
         text(716, 100, f"views and downloads through {through}", 17, p["text2"], family="Sans")]
    for i, r in enumerate(full):
        x, n = x0 + i * gap, max(1, round((r["html"] + r["pdf"]) / unit))
        last = i == len(full) - 1
        for k in range(n):
            b.append(circle(x, base - k * step, 2.5, fill=p["text"] if last else p["mid"]))
        if last:
            b.append(circle(x, base - (n - 1) * step, 9, stroke=p["teal"], sw=2.4))
        b.append(text(x, 274, MONTHS[int(r["month"][5:]) - 1], 15, p["teal_text"] if last else p["mid"], anchor="middle"))
    b.append(text(1166, 100, "1 point = 10", 15, p["mid"], family="Sans", anchor="end"))
    title = ("PseudomonIA: grounded RAG for antimicrobial prescribing, anchored in the WHO AWaRe antibiotic book. "
             "Published in the Brazilian Journal of Infectious Diseases, 2026, with Dr. Luis Felipe Silva Visconde. "
             f"{total:,} views and downloads through {through}, by month.")
    return svg(W, H, "".join(b), title)


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {"fetched": None, "rows": []}
    try:
        cache = {"fetched": dt.date.today().isoformat(), "rows": fetch()}
        CACHE.write_text(json.dumps(cache, indent=1))
        print("fetched", len(cache["rows"]), "months")
    except Exception as e:  # keep the last good numbers and their date
        print("BJID fetch failed, using cache:", e)
        if not cache["rows"]:
            raise
    fetched = dt.date.fromisoformat(cache["fetched"]) if cache["fetched"] else None
    OUT.mkdir(exist_ok=True)
    for theme in ("dark", "light"):
        (OUT / f"card-publication-{theme}.svg").write_text(card(cache["rows"], theme, fetched), encoding="utf-8")


if __name__ == "__main__":
    main()
