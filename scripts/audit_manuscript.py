import re

path = r"d:\Research grants\IHS-AI-and-the-Workforce\manuscripts\manuscript_TFSC_anonymized.md"
text = open(path, encoding="utf-8").read()
lines = text.splitlines()

bt_count = sum(len(re.findall(r"`[^`]+`", l)) for l in lines)
bt_lines = [i + 1 for i, l in enumerate(lines) if "`" in l]
print(f"Backtick spans: {bt_count} across {len(bt_lines)} lines")

bold_body = 0
for i, l in enumerate(lines):
    s = l.strip()
    if s.startswith(("#", "|", "**Keywords", "**Proof", "> **Prop")):
        continue
    bs = re.findall(r"\*\*[^*]+\*\*", l)
    if bs:
        bold_body += len(bs)
print(f"Mid-sentence bold spans in body prose: {bold_body}")

body, refs_sec = text.split("## References")
cited = set()
first_seen = []
for m in re.finditer(r"\[([0-9,\s\u2013-]+)\]", body):
    parts = re.split(r",\s*", m.group(1))
    for p in parts:
        p = p.strip()
        if "\u2013" in p or "-" in p:
            toks = re.split(r"[\u2013-]", p)
            if len(toks) == 2 and toks[0].isdigit() and toks[1].isdigit():
                for k in range(int(toks[0]), int(toks[1]) + 1):
                    cited.add(k)
                    if k not in first_seen:
                        first_seen.append(k)
        elif p.isdigit():
            k = int(p)
            cited.add(k)
            if k not in first_seen:
                first_seen.append(k)

defined = set(int(m) for m in re.findall(r"^\[(\d+)\]", refs_sec, re.M))
print("Cited count:", len(cited), "| Defined count:", len(defined))
print("Defined but NEVER cited:", sorted(defined - cited))
print("Cited but NOT defined:", sorted(cited - defined))
ooo = [(idx + 1, val) for idx, val in enumerate(first_seen) if val != idx + 1]
print("Out-of-order first citations (position, ref#):", ooo)
print("Total first_seen:", len(first_seen))
print("Exclamation marks (non-image):", [i + 1 for i, l in enumerate(lines) if "!" in l and not l.strip().startswith("![")])
print("Table caption lines below table:", [i + 1 for i, l in enumerate(lines) if l.strip().startswith("*Table ")])
print("Check 'Table ' references:", re.findall(r"Table \d+", body))
print("Check 'Figure ' references:", re.findall(r"Figure \d+", body))
print("Check 'Eq.' references:", re.findall(r"Eqs?\.\s*\(?[\d\u2013-]+\)?", body))
print("Total eq tags:", re.findall(r"\\tag\{(\d+)\}", body))
