"""
Fast parallel Crossref REST API verifier for all 48 \bibitem entries.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_PATH = os.path.join(BASE_DIR, "latex", "TFSC_Manuscript_Anonymized.tex")
OUT_JSON = os.path.join(BASE_DIR, "data", "processed", "verified_dois.json")
MAILTO = "research-verify@example.org"


def token_overlap(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-z]{3,}", a.lower()))
    tb = set(re.findall(r"[a-z]{3,}", b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), 1)


def verify_one(args):
    idx, label, key, body = args
    clean_b = " ".join(body.strip().split())
    clean_b = clean_b.replace(r"\&", "&").replace("~", " ").replace(r"\ ", " ").replace("--", "-")
    q_clean = re.sub(r"\\[a-zA-Z'`]+\{([^}]*)\}", r"\1", clean_b)
    q_clean = re.sub(r"\\[a-zA-Z]+", "", q_clean)

    yr_m = re.search(r"(19|20)\d{2}", label)
    expected_yr = int(yr_m.group(0)) if yr_m else None

    best = {"error": "no match", "overlap": 0.0, "author_hit": False, "score": 0.0}
    best_score = -1.0
    try:
        q = urllib.parse.quote(q_clean[:180])
        url = f"https://api.crossref.org/works?query.bibliographic={q}&rows=3&mailto={MAILTO}"
        req = urllib.request.Request(url, headers={"User-Agent": f"TFSC-Verifier/1.0 (mailto:{MAILTO})"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            items = json.loads(resp.read().decode("utf-8")).get("message", {}).get("items", [])
        for it in items:
            title = " ".join(it.get("title", [""]))
            authors = [a.get("family", "") for a in it.get("author", [])]
            cr_yr = None
            for dp in ["published-print", "published-online", "issued", "created"]:
                parts = it.get(dp, {}).get("date-parts", [[]])
                if parts and parts[0]:
                    cr_yr = parts[0][0]
                    break
            ov = token_overlap(title, q_clean)
            author_hit = any(a.lower() in q_clean.lower() for a in authors[:3] if len(a) >= 3)
            yr_hit = (expected_yr is not None and cr_yr == expected_yr)
            score = ov + (0.3 if author_hit else 0.0) + (0.2 if yr_hit else 0.0)
            if score > best_score:
                best_score = score
                best = {
                    "doi": it.get("DOI", ""),
                    "cr_title": title[:110],
                    "cr_year": cr_yr,
                    "cr_authors": ", ".join(authors[:3]),
                    "cr_container": " ".join(it.get("container-title", [""]))[:50],
                    "cr_volume": it.get("volume", ""),
                    "cr_page": it.get("page", ""),
                    "overlap": round(ov, 2),
                    "author_hit": author_hit,
                    "yr_hit": yr_hit,
                    "score": round(score, 2),
                }
    except Exception as exc:
        best = {"error": str(exc), "overlap": 0.0, "author_hit": False, "score": 0.0}

    status = "OK" if (best.get("overlap", 0) >= 0.55 and best.get("author_hit")) else "CHECK"
    return {
        "num": idx,
        "key": key.strip(),
        "label": label.strip(),
        "expected_year": expected_yr,
        "status": status,
        "original": clean_b,
        "match": best,
    }


def main():
    tex = open(TEX_PATH, encoding="utf-8").read()
    bib_m = re.search(r"\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}", tex, re.S)
    entries = re.findall(r"\\bibitem\[([^\]]*)\]\{([^}]+)\}\s*(.*?)(?=\\bibitem|\Z)", bib_m.group(1), re.S)
    tasks = [(i, l, k, b) for i, (l, k, b) in enumerate(entries, start=1)]

    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(verify_one, t) for t in tasks]
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            m = r["match"]
            print(f"[{r['num']:02d}] {r['status']:5s} | {r['key']:18s} | exp={r['expected_year']} cr={m.get('cr_year','')} | vol={m.get('cr_volume','')} pg={m.get('cr_page','')} | ov={m.get('overlap',0):.2f} | {m.get('doi','')}")

    results.sort(key=lambda x: x["num"])
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    n_ok = sum(1 for r in results if r["status"] == "OK")
    print(f"\nDONE! Verified OK: {n_ok}/{len(results)} | Saved: {OUT_JSON}")


if __name__ == "__main__":
    main()
