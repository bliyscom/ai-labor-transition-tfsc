"""
Verifies all 48 bibliography entries via the open OpenAlex API (fast, reliable,
exact Crossref DOIs + bibliographic metadata) and merges with any Crossref OK hits.
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_JSON = os.path.join(BASE_DIR, "data", "processed", "verified_dois.json")


def token_overlap(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-z]{3,}", a.lower()))
    tb = set(re.findall(r"[a-z]{3,}", b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), 1)


def extract_title_guess(orig: str) -> str:
    # Remove trailing publisher/journal hints roughly: split on ', ' and take longest chunk containing title words
    parts = [p.strip() for p in re.split(r",\s+", orig)]
    # Usually author initials are short ("D. Acemoglu"), title is a long clause with >= 4 words
    candidates = [p for p in parts if len(p.split()) >= 4 and not re.search(r"University|Press|World Bank|Monetary Fund|Labour Organization", p)]
    return candidates[0] if candidates else orig[:100]


def query_openalex(title_guess: str, first_author_token: str, expected_yr):
    q = urllib.parse.quote(title_guess)
    url = f"https://api.openalex.org/works?search={q}&per-page=5"
    req = urllib.request.Request(url, headers={"User-Agent": "TFSC-DOI-Verifier/1.0 (mailto:research-verify@walailak.example)"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        items = json.loads(resp.read().decode("utf-8")).get("results", [])
    best = None
    best_score = -1.0
    for it in items:
        t = it.get("display_name") or ""
        yr = it.get("publication_year")
        doi = (it.get("doi") or "").replace("https://doi.org/", "").strip()
        auths = [((a.get("author") or {}).get("display_name") or "") for a in it.get("authorships", [])]
        bib = it.get("biblio") or {}
        src = ((it.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        ov = token_overlap(t, title_guess)
        ah = any(first_author_token.lower() in a.lower() for a in auths[:4]) if len(first_author_token) >= 3 else True
        yh = (expected_yr is not None and yr == expected_yr)
        score = ov + (0.35 if ah else 0.0) + (0.20 if yh else 0.0) + (0.10 if doi else 0.0)
        if score > best_score:
            best_score = score
            pg = f"{bib.get('first_page','')}-{bib.get('last_page','')}" if bib.get("first_page") else ""
            best = {
                "doi": doi,
                "landing_url": (it.get("primary_location") or {}).get("landing_page_url") or "",
                "oa_title": t[:110],
                "oa_year": yr,
                "oa_authors": ", ".join(auths[:3]),
                "oa_source": src[:55],
                "oa_volume": bib.get("volume") or "",
                "oa_page": pg,
                "overlap": round(ov, 2),
                "author_hit": ah,
                "yr_hit": yh,
                "score": round(score, 2),
            }
    return best


def main():
    data = json.load(open(OUT_JSON, encoding="utf-8"))
    for r in data:
        if r["status"] == "OK" and r["match"].get("doi"):
            # Keep verified Crossref match
            continue
        orig = r["original"]
        title_guess = extract_title_guess(orig)
        fa_m = re.search(r"([A-Za-z]{4,})", r["label"])
        fa = fa_m.group(1) if fa_m else ""
        try:
            best = query_openalex(title_guess, fa, r["expected_year"])
        except Exception as exc:
            best = {"error": str(exc), "overlap": 0.0, "author_hit": False}

        if best and best.get("overlap", 0) >= 0.6 and best.get("author_hit"):
            r["status"] = "OK_OA"
            r["match"] = best
        else:
            r["match_oa"] = best
        m = r["match"] if r["status"] == "OK_OA" else (best or {})
        print(f"[{r['num']:02d}] {r['status']:5s} | {r['key']:18s} | exp={r['expected_year']} oa={m.get('oa_year','')} | vol={m.get('oa_volume','')} pg={m.get('oa_page','')} | ov={m.get('overlap',0):.2f} | {m.get('doi','')}")
        time.sleep(0.12)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    n_ok = sum(1 for r in data if r["status"].startswith("OK") and r["match"].get("doi"))
    print(f"\nTOTAL VERIFIED WITH REAL DOIs: {n_ok}/{len(data)}")


if __name__ == "__main__":
    main()
