
import html
import re
import time
import feedparser
import pandas as pd
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import requests
from bs4 import BeautifulSoup

app = FastAPI(title="Landesbanken News Agent", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

KEYWORDS = [
    "Landesbanken","Landesbank","LBBW","BayernLB","Helaba","NordLB",
    "DekaBank","Landesbank Berlin","SaarLB","Bremer Landesbank",
    "Sparkassen-Finanzgruppe","DSGV","Berlin Hyp"
]

SOURCES = {
    "Yahoo Finance (RSS)": "https://finance.yahoo.com/news/rssindex",
    "Investing.com Stock Market (RSS)": "https://www.investing.com/rss/news_25.rss",
    "DW Business (RSS)": "https://rss.dw.com/rdf/rss-en-bus",
    "LBBW Press": "https://www.lbbw.de/group/news-and-service/media-center/press-releases/press-releases_7vvkby88q_e.html",
    "BayernLB Press": "https://www.bayernlb.com/internet/en/blb/resp/meta_6/about_us/presse_2/pressemeldungen_1/pressemeldungen_2.jsp",
    "Helaba Newsroom": "http://www.helaba-inform.de/int/press/news/",
    "NORD/LB Press": "https://www.nordlb.com/nordlb/press",
    "DekaBank Media": "https://www.deka.de/deka-group/media-research-en/media-releases",
    "SaarLB Press": "https://saarlb.de/en/category/press-release/",
    "DSGV Newsroom": "https://www.dsgv.de/newsroom/presse.html"
}

SUMMARY_INTRO_DE = "Aktuelle Meldungen zu den Landesbanken im ausgewählten Zeitraum:"
SUMMARY_EMPTY_DE = "Keine frei zugänglichen Neuigkeiten zu den Landesbanken im gewünschten Zeitraum gefunden."

DE_BANK_NAMES = {
    "LBBW": "LBBW (Landesbank Baden-Württemberg)",
    "BayernLB": "BayernLB",
    "Helaba": "Helaba (Landesbank Hessen-Thüringen)",
    "NordLB": "NORD/LB (Norddeutsche Landesbank)",
    "DekaBank": "DekaBank",
    "SaarLB": "SaarLB",
    "Sparkassen-Finanzgruppe": "Sparkassen‑Finanzgruppe (DSGV)",
    "Berlin Hyp": "Berlin Hyp",
    "Landesbanken": "Landesbanken"
}

def german_bucket_title(keyword: str) -> str:
    return DE_BANK_NAMES.get(keyword, keyword)

def _matches_keywords(text: str) -> bool:
    if not text: return False
    t = text.lower()
    return any(k.lower() in t for k in KEYWORDS)

def _clean_text(t: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", t or "").strip())

def fetch_rss(url: str, max_items: int = 50):
    feed = feedparser.parse(url)
    items = []
    for e in feed.entries[:max_items]:
        items.append({
            "source": feed.feed.get("title") or url,
            "title": _clean_text(e.get("title")),
            "link": e.get("link"),
            "published": e.get("published"),
            "summary": _clean_text(e.get("summary")),
            "lang": "de" if "de" in url else "en"
        })
    return items

def fetch_press_list(url: str):
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    items = []
    for a in soup.select("a"):
        title = _clean_text(a.get_text())
        href = a.get("href")
        if not href or not title: continue
        full = href if href.startswith("http") else requests.compat.urljoin(url, href)
        items.append({
            "source": url,
            "title": title,
            "link": full,
            "published": None,
            "summary": "",
            "lang": "de"
        })
    return items

@app.get("/landesbanken-news")
def get_news(days: int = Query(14, ge=1, le=90)):
    rows = []
    for name, url in SOURCES.items():
        try:
            if "rss" in url or "rdf" in url:
                for it in fetch_rss(url):
                    if _matches_keywords(f"{it['title']} {it['summary']}"):
                        rows.append(it | {"source": name})
            else:
                for it in fetch_press_list(url):
                    if _matches_keywords(it["title"]):
                        rows.append(it | {"source": name})
        except Exception as ex:
            rows.append({"source": name, "title": f"[Fehler] {ex}", "link": url, "published": None, "summary": "", "lang": ""})
        time.sleep(0.5)

    if not rows:
        return {"summary": SUMMARY_EMPTY_DE, "table_markdown": ""}

    df = pd.DataFrame(rows).drop_duplicates(subset=["title","source","link"])
    df["published_dt"] = pd.to_datetime(df["published"], errors="coerce", utc=True)
    df["date"] = df["published_dt"].dt.tz_convert("Europe/Berlin").dt.strftime("%Y-%m-%d %H:%M").fillna("")
    df = df.sort_values(by=["published_dt","title"], ascending=[False, True])

    buckets = {}
    for _, r in df.iterrows():
        txt = r.get("title","")
        link = r.get("link","")
        src = r.get("source","")
        for k in KEYWORDS:
            if k.lower() in txt.lower():
                buckets.setdefault(k, []).append((txt, link, src))
                break

    lines = [SUMMARY_INTRO_DE, ""]
    for k, items in buckets.items():
        lines.append(f"**{german_bucket_title(k)}**:")
        for (title, link, src) in items[:3]:
            lines.append(f"- {title}  
  Quelle: {src}  
  Link: {link}")
        lines.append("")

    view_cols = ["date","source","title","summary","link","lang"]
    table_md = df[view_cols].to_markdown(index=False)

    return {"summary": "
".join(lines).strip(), "table_markdown": table_md}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
