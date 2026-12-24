"""
Converts TFSC_Manuscript_Anonymized.tex (single source of truth) into a
publication-grade Elsevier-styled HTML + MathJax v3 document, then renders it
to PDF using headless Google Chrome.

Produces:
  - manuscripts/latex/TFSC_Manuscript_Anonymized.html
  - manuscripts/latex/TFSC_Manuscript_Anonymized.pdf
"""

import html
import os
import re
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(BASE_DIR, "latex")
TEX_PATH = os.path.join(TEX_DIR, "TFSC_Manuscript_Anonymized.tex")
HTML_PATH = os.path.join(TEX_DIR, "TFSC_Manuscript_Anonymized.html")
PDF_PATH = os.path.join(TEX_DIR, "TFSC_Manuscript_Anonymized.pdf")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def format_inline(txt: str, cite_map: dict, ref_map: dict) -> str:
    """Convert LaTeX inline markup (citations, refs, bold, italic, math) to HTML."""
    # Protect math spans ($...$ and \(...\)) first
    math_store = []

    def save_math(m):
        idx = len(math_store)
        math_store.append(m.group(0))
        return f"@@MATH{idx}@@"

    txt = re.sub(r"\$[^$]+\$", save_math, txt)

    # Resolve \eqref and \ref
    def repl_eqref(m):
        k = m.group(1).strip()
        return f"({ref_map.get(k, k)})"

    def repl_ref(m):
        k = m.group(1).strip()
        return str(ref_map.get(k, k))

    txt = re.sub(r"\\eqref\{([^}]+)\}", repl_eqref, txt)
    txt = re.sub(r"\\ref\{([^}]+)\}", repl_ref, txt)

    # Resolve \citep and \citet
    def compress_nums(nums):
        nums = sorted(set(nums))
        if not nums:
            return ""
        ranges = []
        s = e = nums[0]
        for n in nums[1:]:
            if n == e + 1:
                e = n
            else:
                ranges.append(f"{s}&ndash;{e}" if e - s >= 2 else (f"{s},{e}" if e > s else f"{s}"))
                s = e = n
        ranges.append(f"{s}&ndash;{e}" if e - s >= 2 else (f"{s},{e}" if e > s else f"{s}"))
        return ",".join(ranges)

    def repl_citep(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        nums = [cite_map[k][0] for k in keys if k in cite_map]
        return f"[{compress_nums(nums)}]"

    def repl_citet(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        parts = []
        for k in keys:
            if k in cite_map:
                num, author_yr = cite_map[k]
                author = author_yr.split("(")[0].strip()
                parts.append(f"{author} [{num}]")
        if len(parts) > 1:
            nums = [cite_map[k][0] for k in keys if k in cite_map]
            first_author = cite_map[keys[0]][1].split("(")[0].strip()
            if "Acemoglu" in first_author:
                return f"Acemoglu and Restrepo [{compress_nums(nums)}]"
        return ", ".join(parts)

    txt = re.sub(r"\\citep\{([^}]+)\}", repl_citep, txt)
    txt = re.sub(r"\\citet\{([^}]+)\}", repl_citet, txt)

    # LaTeX escaped symbols & accents
    txt = txt.replace("~", " ")
    txt = txt.replace(r"\&", "&amp;")
    txt = txt.replace(r"\%", "%")
    txt = txt.replace(r"\_", "_")
    txt = txt.replace(r"\$", "$")
    txt = txt.replace(r"\ ", " ")
    txt = txt.replace(r"\.", ".")
    txt = txt.replace(r"\'{n}", "ń").replace(r"\'{a}", "á").replace(r"\'{c}", "ć")
    txt = txt.replace(r"\L{}", "Ł").replace(r"\l{}", "ł")
    txt = txt.replace("---", "&mdash;").replace("--", "&ndash;")

    # \textbf, \emph, \textit, \mathbf
    for _ in range(3):
        txt = re.sub(r"\\textbf\{([^{}]+)\}", r"<strong>\1</strong>", txt)
        txt = re.sub(r"\\emph\{([^{}]+)\}", r"<em>\1</em>", txt)
        txt = re.sub(r"\\textit\{([^{}]+)\}", r"<em>\1</em>", txt)

    # Restore math spans cleanly (escaping < and > inside HTML text only)
    def restore_math(m):
        idx = int(m.group(1))
        ms = math_store[idx]
        ms = ms.replace("<", "&lt;").replace(">", "&gt;")
        return ms

    txt = re.sub(r"@@MATH(\d+)@@", restore_math, txt)
    return txt


def parse_bib(bib_block: str):
    cite_map = {}
    bib_html = []
    entries = re.findall(r"\\bibitem\[([^\]]*)\]\{([^}]+)\}\s*(.*?)(?=\\bibitem|\Z)", bib_block, re.S)
    for idx, (label, key, body) in enumerate(entries, start=1):
        cite_map[key.strip()] = (idx, label.strip())
        b = " ".join(body.strip().split())
        b = re.sub(r"\\href\{([^}]+)\}\{([^}]+)\}", lambda m: f'<a href="{m.group(1)}" style="color:#1d4ed8;text-decoration:none;">{m.group(2)}</a>', b)
        b = b.replace(r"\&", "&amp;").replace(r"\_", "_").replace(r"\ ", " ").replace("~", " ").replace("--", "&ndash;")
        b = b.replace(r"\'{n}", "ń").replace(r"\'{a}", "á").replace(r"\'{c}", "ć")
        b = b.replace(r"\L{}", "Ł").replace(r"\l{}", "ł")
        bib_html.append(f'<div class="bib-item"><span class="bib-num">[{idx}]</span><span>{b}</span></div>')
    return cite_map, "\n".join(bib_html)


def build_ref_map(tex: str) -> dict:
    ref_map = {}
    eq_n = 0
    for m in re.finditer(r"\\begin\{equation\}(.*?)\\end\{equation\}", tex, re.S):
        eq_n += 1
        lm = re.search(r"\\label\{([^}]+)\}", m.group(1))
        if lm:
            ref_map[lm.group(1)] = eq_n
    tb_n = 0
    for m in re.finditer(r"\\begin\{table\}(.*?)\\end\{table\}", tex, re.S):
        tb_n += 1
        lm = re.search(r"\\label\{([^}]+)\}", m.group(1))
        if lm:
            ref_map[lm.group(1)] = tb_n
    fg_n = 0
    for m in re.finditer(r"\\begin\{figure\}(.*?)\\end\{figure\}", tex, re.S):
        fg_n += 1
        lm = re.search(r"\\label\{([^}]+)\}", m.group(1))
        if lm:
            ref_map[lm.group(1)] = fg_n
    return ref_map


def read_braced(text: str, pos: int):
    """Given text[pos] == '{', return (inner_content, end_pos_after_closing_brace)."""
    assert text[pos] == "{"
    depth = 0
    for i in range(pos, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[pos + 1:i], i + 1
    return text[pos + 1:], len(text)


def parse_table(block: str, cite_map: dict, ref_map: dict, tab_num: int) -> str:
    cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", block, re.S)
    cap = format_inline(" ".join(cap_m.group(1).split()), cite_map, ref_map) if cap_m else ""

    # Locate \begin{tabular} or \begin{tabularx} with proper brace balancing
    start_m = re.search(r"\\begin\{(tabularx?)\}", block)
    if not start_m:
        return ""
    env = start_m.group(1)
    pos = start_m.end()
    # Skip optional {\textwidth} for tabularx
    while pos < len(block) and block[pos].isspace():
        pos += 1
    if env == "tabularx" and pos < len(block) and block[pos] == "{":
        _, pos = read_braced(block, pos)
    while pos < len(block) and block[pos].isspace():
        pos += 1
    if pos >= len(block) or block[pos] != "{":
        return ""
    spec_str, body_start = read_braced(block, pos)
    end_idx = block.find(f"\\end{{{env}}}", body_start)
    body = block[body_start:end_idx]

    # Extract simple alignment tokens from balanced spec_str
    aligns = []
    i = 0
    while i < len(spec_str):
        ch = spec_str[i]
        if ch in ("@", ">", "<"):
            j = i + 1
            if j < len(spec_str) and spec_str[j] == "{":
                _, i = read_braced(spec_str, j)
                continue
        elif ch == "p":
            aligns.append("left")
            j = i + 1
            if j < len(spec_str) and spec_str[j] == "{":
                _, i = read_braced(spec_str, j)
                continue
        elif ch in ("l", "X"):
            aligns.append("left")
        elif ch == "c":
            aligns.append("center")
        elif ch == "r":
            aligns.append("right")
        i += 1

    # Parse rows split by \\
    body = body.replace(r"\addlinespace", "").replace(r"\toprule", "").replace(r"\bottomrule", "")
    sections = body.split(r"\midrule")
    html_rows = []
    for s_idx, sec in enumerate(sections):
        raw_rows = [r.strip() for r in sec.split(r"\\") if r.strip()]
        for r_idx, raw_r in enumerate(raw_rows):
            cells = [c.strip() for c in re.split(r"(?<!\\)&", raw_r)]
            is_header = (s_idx == 0)
            tag = "th" if is_header else "td"
            row_cls = ""
            if s_idx == 2:
                row_cls = ' class="summary-row"'
            elif s_idx == 1 and r_idx == 0 and len(sections) == 3:
                row_cls = ' class="first-body-row"'
            tds = []
            for c_idx, c in enumerate(cells):
                al = aligns[c_idx] if c_idx < len(aligns) else "left"
                # Remove stray backslash escaping inside cell text
                c_fmt = format_inline(c, cite_map, ref_map)
                tds.append(f'<{tag} style="text-align:{al};">{c_fmt}</{tag}>')
            html_rows.append(f"<tr{row_cls}>" + "".join(tds) + "</tr>")

    notes_m = re.search(r"\\begin\{tablenotes\}.*?\\item\s*(.*?)\\end\{tablenotes\}", block, re.S)
    notes_html = ""
    if notes_m:
        nt = format_inline(" ".join(notes_m.group(1).split()), cite_map, ref_map)
        notes_html = f'<div class="table-notes">{nt}</div>'

    # Make Table 5 slightly tighter font to fit cleanly
    cls = "booktabs tight" if tab_num == 5 else "booktabs"
    return (
        f'<div class="table-wrap">'
        f'<div class="table-caption"><strong>Table {tab_num}.</strong> {cap}</div>'
        f'<table class="{cls}">{"".join(html_rows)}</table>'
        f'{notes_html}'
        f'</div>'
    )


def convert():
    tex = open(TEX_PATH, encoding="utf-8").read()

    # Extract title, abstract, keywords
    title_m = re.search(r"\\title\{(.*?)\}", tex, re.S)
    title = format_inline(" ".join(title_m.group(1).split()), {}, {})
    abs_m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S)
    abstract = format_inline(" ".join(abs_m.group(1).split()), {}, {})
    kw_m = re.search(r"\\begin\{keyword\}(.*?)\\end\{keyword\}", tex, re.S)
    keywords = "; ".join(k.strip() for k in kw_m.group(1).replace("--", "&ndash;").split(r"\sep"))

    # Bibliography
    bib_m = re.search(r"\\begin\{thebibliography\}\{[^}]*\}(.*?)\\end\{thebibliography\}", tex, re.S)
    cite_map, bib_html = parse_bib(bib_m.group(1))
    ref_map = build_ref_map(tex)

    # Extract body between \end{frontmatter} and \begin{thebibliography}
    body = tex.split(r"\end{frontmatter}")[1].split(r"\begin{thebibliography}")[0]
    # Strip ONLY unescaped LaTeX comments (preserve \% inside prose and tables!)
    body = re.sub(r"(?<!\\)%.*", "", body)

    # Replace blocks sequentially using placeholders
    blocks = []

    def stash(html_str):
        idx = len(blocks)
        blocks.append(html_str)
        return f"\n\n@@BLOCK{idx}@@\n\n"

    # Equations (numbered)
    eq_counter = [0]

    def repl_eq(m):
        eq_counter[0] += 1
        eq_body = re.sub(r"\\label\{[^}]+\}", "", m.group(1)).strip()
        eq_body = eq_body.replace("<", "&lt;").replace(">", "&gt;")
        return stash(f'<div class="eq-row"><div class="eq-math">\\[{eq_body}\\]</div><div class="eq-num">({eq_counter[0]})</div></div>')

    body = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", repl_eq, body, flags=re.S)

    # Tables
    tb_counter = [0]

    def repl_tb(m):
        tb_counter[0] += 1
        return stash(parse_table(m.group(1), cite_map, ref_map, tb_counter[0]))

    body = re.sub(r"\\begin\{table\}(?:\[[^\]]*\])?(.*?)\\end\{table\}", repl_tb, body, flags=re.S)

    # Figures
    fg_counter = [0]

    def repl_fg(m):
        fg_counter[0] += 1
        img_m = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", m.group(1))
        cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", m.group(1), re.S)
        src = img_m.group(1).strip() if img_m else ""
        cap = format_inline(" ".join(cap_m.group(1).split()), cite_map, ref_map) if cap_m else ""
        return stash(
            f'<figure><img src="{src}" alt="Figure {fg_counter[0]}"/>'
            f'<figcaption><strong>Fig. {fg_counter[0]}.</strong> {cap}</figcaption></figure>'
        )

    body = re.sub(r"\\begin\{figure\}(?:\[[^\]]*\])?(.*?)\\end\{figure\}", repl_fg, body, flags=re.S)

    # Propositions
    prop_counter = [0]

    def repl_prop(m):
        prop_counter[0] += 1
        ptitle = format_inline(m.group(1).strip(), cite_map, ref_map)
        pinner = m.group(2).strip()
        # Handle nested enumerate inside proposition
        def repl_enum_in(em):
            items = [it.strip() for it in em.group(1).split(r"\item") if it.strip()]
            lis = "".join(f"<li>{format_inline(' '.join(it.split()), cite_map, ref_map)}</li>" for it in items)
            return f"<ol>{lis}</ol>"
        pinner = re.sub(r"\\begin\{enumerate\}(.*?)\\end\{enumerate\}", repl_enum_in, pinner, flags=re.S)
        # Restore equation blocks inside proposition
        pinner = format_inline(pinner, cite_map, ref_map)
        return stash(f'<div class="proposition"><span class="prop-head">Proposition {prop_counter[0]} ({ptitle}).</span> {pinner}</div>')

    body = re.sub(r"\\begin\{proposition\}\[([^\]]+)\](.*?)\\end\{proposition\}", repl_prop, body, flags=re.S)

    # Proofs
    def repl_proof(m):
        pinner = format_inline(" ".join(m.group(1).split()), cite_map, ref_map)
        return stash(f'<div class="proof"><em>Proof.</em> {pinner} <span class="qed">&#9633;</span></div>')

    body = re.sub(r"\\begin\{proof\}(.*?)\\end\{proof\}", repl_proof, body, flags=re.S)

    # Lists (enumerate / itemize)
    def repl_list(m, tag):
        items = [it.strip() for it in m.group(1).split(r"\item") if it.strip()]
        lis = "".join(f"<li>{format_inline(' '.join(it.split()), cite_map, ref_map)}</li>" for it in items)
        return stash(f"<{tag}>{lis}</{tag}>")

    body = re.sub(r"\\begin\{enumerate\}(.*?)\\end\{enumerate\}", lambda m: repl_list(m, "ol"), body, flags=re.S)
    body = re.sub(r"\\begin\{itemize\}(.*?)\\end\{itemize\}", lambda m: repl_list(m, "ul"), body, flags=re.S)

    # Sections and subsections in ONE sequential pass so numbering is 1, 2, 2.1, 2.2, ...
    sec_n = [0]
    sub_n = [0]

    def repl_heading(m):
        kind, htitle = m.group(1), m.group(2)
        if kind == "section":
            sec_n[0] += 1
            sub_n[0] = 0
            return stash(f"<h2>{sec_n[0]}. {format_inline(htitle, cite_map, ref_map)}</h2>")
        else:
            sub_n[0] += 1
            return stash(f"<h3>{sec_n[0]}.{sub_n[0]}. {format_inline(htitle, cite_map, ref_map)}</h3>")

    body = re.sub(r"\\(section|subsection)\{([^}]+)\}", repl_heading, body)

    # Remaining paragraphs
    chunks = [c.strip() for c in re.split(r"\n\s*\n", body) if c.strip()]
    out_parts = []
    for ch in chunks:
        if re.fullmatch(r"@@BLOCK\d+@@", ch):
            out_parts.append(ch)
        else:
            out_parts.append(f"<p>{format_inline(' '.join(ch.split()), cite_map, ref_map)}</p>")

    html_body = "\n".join(out_parts)
    # Restore nested blocks (up to 3 passes)
    for _ in range(4):
        html_body = re.sub(r"@@BLOCK(\d+)@@", lambda m: blocks[int(m.group(1))], html_body)

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<script>
window.MathJax = {{
  tex: {{
    inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],
    displayMath: [['\\\\[', '\\\\]']]
  }},
  svg: {{ fontCache: 'global' }}
}};
</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
<style>
  @page {{
    size: A4;
    margin: 21mm 19mm 22mm 19mm;
    @top-left {{
      content: "Technological Forecasting and Social Change (Double-Anonymized Manuscript)";
      font-family: "Georgia", "Times New Roman", serif;
      font-size: 7.5pt;
      color: #64748b;
    }}
    @bottom-center {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "Georgia", "Times New Roman", serif;
      font-size: 8pt;
      color: #475569;
    }}
  }}
  @page :first {{
    @top-left {{ content: ""; }}
  }}
  body {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.48;
    color: #0f172a;
    margin: 0;
    padding: 0;
  }}
  .journal-tag {{
    font-size: 8.5pt;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #475569;
    border-bottom: 1.5px solid #0f172a;
    padding-bottom: 4px;
    margin-bottom: 14px;
  }}
  h1.title {{
    font-size: 16pt;
    line-height: 1.25;
    font-weight: 700;
    margin: 0 0 8px 0;
    color: #0f172a;
  }}
  .anon-note {{
    font-size: 8.8pt;
    font-style: italic;
    color: #475569;
    margin-bottom: 12px;
  }}
  .abstract-box {{
    border-top: 1px solid #334155;
    border-bottom: 1px solid #334155;
    padding: 10px 0;
    margin: 12px 0 16px 0;
    font-size: 9.3pt;
    line-height: 1.44;
    text-align: justify;
  }}
  .abstract-box h2.abs-head {{
    font-size: 9.5pt;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin: 0 0 5px 0;
    border: none;
    padding: 0;
  }}
  .keywords {{
    margin-top: 8px;
    font-size: 8.9pt;
    color: #334155;
  }}
  h2 {{
    font-size: 11.8pt;
    font-weight: 700;
    margin: 18px 0 7px 0;
    padding-bottom: 2px;
    border-bottom: 0.6px solid #cbd5e1;
    color: #0f172a;
    break-after: avoid;
  }}
  h3 {{
    font-size: 10.3pt;
    font-weight: 700;
    font-style: italic;
    margin: 12px 0 5px 0;
    color: #1e293b;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 8px 0;
    text-align: justify;
    hyphens: auto;
  }}
  ul, ol {{
    margin: 4px 0 10px 0;
    padding-left: 20px;
  }}
  li {{
    margin-bottom: 4px;
    text-align: justify;
  }}
  .eq-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 9px 0;
    padding: 0 4px;
    break-inside: avoid;
  }}
  .eq-math {{
    flex: 1;
    text-align: center;
    font-size: 9.8pt;
  }}
  .eq-num {{
    width: 34px;
    text-align: right;
    font-size: 9.5pt;
    color: #334155;
  }}
  .proposition {{
    border-left: 2.5px solid #334155;
    background: #f8fafc;
    padding: 9px 12px;
    margin: 10px 0;
    font-style: italic;
    break-inside: avoid;
  }}
  .proposition .prop-head {{
    font-style: normal;
    font-weight: 700;
    color: #0f172a;
  }}
  .proposition .eq-row {{
    font-style: normal;
  }}
  .proof {{
    margin: 6px 0 11px 0;
    padding: 0 4px;
    text-align: justify;
  }}
  .proof .qed {{
    float: right;
    font-size: 10pt;
  }}
  .table-wrap {{
    margin: 14px 0;
    break-inside: avoid;
  }}
  .table-caption {{
    font-size: 8.9pt;
    margin-bottom: 5px;
    color: #0f172a;
    line-height: 1.32;
  }}
  table.booktabs {{
    width: 100%;
    border-collapse: collapse;
    border-top: 1.6px solid #0f172a;
    border-bottom: 1.6px solid #0f172a;
    font-size: 8.2pt;
    line-height: 1.3;
  }}
  table.booktabs.tight {{
    font-size: 7.4pt;
  }}
  table.booktabs th {{
    border-bottom: 0.9px solid #0f172a;
    padding: 5px 5px;
    font-weight: 700;
    background: #ffffff;
    vertical-align: bottom;
  }}
  table.booktabs td {{
    padding: 4px 5px;
    vertical-align: top;
  }}
  table.booktabs tr.summary-row td {{
    border-top: 0.7px solid #475569;
  }}
  table.booktabs tr.first-body-row td {{
    padding-top: 5px;
  }}
  .table-notes {{
    font-size: 7.6pt;
    color: #334155;
    margin-top: 4px;
    line-height: 1.3;
  }}
  figure {{
    margin: 14px 0;
    text-align: center;
    break-inside: avoid;
  }}
  figure img {{
    max-width: 100%;
    height: auto;
    border: 0.4px solid #e2e8f0;
  }}
  figcaption {{
    font-size: 8.3pt;
    color: #1e293b;
    margin-top: 5px;
    text-align: left;
    line-height: 1.32;
  }}
  .bib-item {{
    display: flex;
    gap: 8px;
    font-size: 8.4pt;
    line-height: 1.36;
    margin-bottom: 4px;
    text-align: justify;
    break-inside: avoid;
  }}
  .bib-num {{
    min-width: 26px;
    font-weight: 600;
    color: #0f172a;
  }}
</style>
</head>
<body>
  <div class="journal-tag">Preprint submitted to <em>Technological Forecasting and Social Change</em></div>
  <h1 class="title">{title}</h1>
  <div class="anon-note">Double-anonymized manuscript for peer review (author details and declarations submitted in a separate Title Page file).</div>
  <div class="abstract-box">
    <h2 class="abs-head">Abstract</h2>
    <p style="margin:0;">{abstract}</p>
    <div class="keywords"><strong>Keywords:</strong> {keywords}</div>
  </div>
  {html_body}
  <h2>References</h2>
  {bib_html}
</body>
</html>
"""
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Wrote HTML: {HTML_PATH} ({len(full_html):,} bytes)")

    # Print to PDF via headless Chrome with virtual time budget so MathJax finishes rendering
    file_url = "file:///" + HTML_PATH.replace("\\", "/")
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--virtual-time-budget=15000",
        f"--print-to-pdf={PDF_PATH}",
        file_url,
    ]
    print("Rendering PDF via headless Chrome + MathJax ...")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        print("Chrome STDERR:", proc.stderr)
    if os.path.exists(PDF_PATH):
        sz = os.path.getsize(PDF_PATH)
        print(f"SUCCESS: {PDF_PATH} ({sz:,} bytes)")
    else:
        print("FAILED: PDF not created.")


if __name__ == "__main__":
    convert()
