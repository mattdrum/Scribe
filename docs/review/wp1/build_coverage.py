"""Regenerate the S1 coverage and slot cost report from the pinned catalogs."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[1] / "research"
Q = (RESEARCH / "QSL_STYLE_CATALOG_V1.md").read_text()
T = (RESEARCH / "TEMPLATE_CATALOG_V1.md").read_text()
ranges = {
    1: [1,2,3,4,5,13,16,17,18,19,23,29,32,33,35,38,39,40,41,42,47,49],
    2: [24,25,26,27,28,29,30,31,32,34,35,36,37,44,50,51],
    3: [6,7,8,9,10,11,12,14,15,16,17,18,19,20,21,22,23,42,46,49],
    4: [24,25,26,27,28,30,31,32,33,34,35,36,44,48,50,51],
    5: [16,28,29,37,50,51], 6: [44],
}
qslots = [
 ("address","literal text","bureau, postcard, station","2 + U(2+L) + 2+L (L≤96)"),
 ("email","str","station, address opt-in","2 + U(L) + L (L≤96)"),
 ("rsv_s","rsv","SSTV","3–4"), ("rsv_r","rsv","SSTV","3–4"),
 ("sstv_mode","enum","SSTV","3"), ("operators","calls","DX/club/contest","2 + U(B) + B, B=U(n)+Σ(U(L)+L)"),
 ("ref_name","literal text","portable/DX/bureau","2 + U(2+L) + 2+L (L≤96)"),
 ("qso_kind","enum","bureau, SWL","3"),
 ("prop_mode","enum","SAT/QSL","3"), ("eme_rpt","enum","EME","3"),
 ("station_kind","enum","mobile/portable/station","3"),
 ("platform_name","text","mobile/maritime/aero","2 + U(B) + B"),
 ("rank","uint","contest certificate","2 + U(v)"),
 ("rank_scope","enum","contest certificate","3"),
 ("cert_no","uint","award certificate","2 + U(v)"),
 ("heard_working","call","SWL","3 + L (L≤16)"),
 ("swl_id","str","SWL","2 + U(L) + L"),
 ("dmr_id","uint","DV","2 + U(v)"),
 ("talkgroup","uint","DV","2 + U(v)"),
 ("color_code","uint","DV","3"),
 ("reflector","str","DV","2 + U(L) + L"),
 ("wpm","uint","CW","2 + U(v)"),
 ("key_type","enum","CW","3"),
]
out = [
 "# WP1 coverage and provisional costs", "",
 "Source rows are coverage targets, not verified claims, fit verdicts or registry assignments. "
 "See both ratification boxes before interpreting any earlier ID. No catalog rows are copied into a production registry.", "",
 "## Gap → work package", "", "| Gap | Owner / follow-up | Disposition |", "|---|---|---|",
]
for i in range(1,52):
    wps = [f"WP{n}" for n, ids in ranges.items() if i in ids]
    if i in {6,7,8,9,10,11,12,14,15}:
        descr = "Reserved proposal only; S1 approval and a surviving WP3 style required."
    elif i == 43:
        descr = "Deferred; recurrence is not a V1 allocation."
    elif i == 45:
        descr = "Withdrawn in the catalog; no allocation."
    elif i in ranges[1]:
        descr = "WP1 proposal; no emission. See ADR 0013a."
    else:
        descr = "Owned by later WP; no implementation in S1."
    out.append(f"| G{i} | {', '.join(wps) or 'None'} | {descr} |")
out += [
 "", "D1–D14 mapping: D1 WP1/2/4; D2 WP2/4; D3 WP4; D4 WP1/2/5;"
 " D5 WP2/5; D6 WP4/5; D7–D8 WP2/4; D9 WP2/4/6; D10 WP2/5;"
 " D11 WP1/3; D12 WP1; D13 WP3; D14 WP2/5.", "",
 "## Slot cost table (all provisional)", "",
 "U is the unsigned encoded byte count; S is its existing signed analogue; L is UTF-8 bytes;"
 " B is the body length including its inner prefixes. Costs include the key and value, not "
 "a possible list-count boundary (measure by actual complete TPLREF). Absent = 0 B. "
 "Bounds/provisional enums not expressible by an existing scalar stay held for S1.", "",
 "| ID | Key | Type | Owner / template family | Present bytes | State |", "|---:|---|---|---|---|---|",
 "| 199 | drill | enum | EmComm, FORM, WX, STATUS | 3 | provisional; 2 B key |",
]
for i,(key,typ,owner,cost) in enumerate(qslots,200):
    state = "provisional" if i <= 206 else "reserved only"
    out.append(f"| {i} | {key} | {typ} | {owner} | {cost} | {state} |")
for i in range(223,231):
    out.append(f"| {i} | art{i-222} | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |")
sec = T.split("### 4.3 ",1)[1].split("### 4.4",1)[0]
n = 0
for row in sec.splitlines():
    m = re.match(r"\| (2\d+) \| ([^|]+)\| ([^|]+)\| [^|]+\| ([^|]+)\|",row)
    if not m: continue
    i,key,typ,owner = (v.strip() for v in m.groups())
    cost = ("2 + U(L) + L" if typ.startswith(("text","call")) else
            "2 + S(v)" if typ in ("s","temp") else "3" if typ.startswith("enum") or typ=="percent" else
            "3–12" if typ.startswith("flags") else "2 + U(v)")
    out.append(f"| {i} | {key} | {typ} | {owner} | {cost} | provisional |")
    n+=1
assert n==41
out += ["", "## Catalog rows → implementation and acceptance", "",
        "| Catalog / section | Catalog row | Work package / gate |", "|---|---|---|"]
seen=[]
for label,data,sec_rx in (("QSL",Q,r"^## (\d+)\."),("Templates",T,r"^### (2\.\d+)\b")):
    sec=""
    for line in data.splitlines():
        hit=re.match(sec_rx,line)
        if hit: sec=hit[1]
        if label=="Templates" and line.startswith("## 3."): break
        if not line.startswith("| "): continue
        cols=[x.strip() for x in line.strip("|").split("|")]
        if len(cols)<3: continue
        a,b,c=cols[:3]
        if label=="QSL" and sec=="2" and re.fullmatch(r"[A-Z]+-[EN]?\d+",a):
            item=f"{a} / {b}"
            gate="WP3 curation / coverage; WP1 only where a registry gap is cited"
        elif label=="Templates" and sec in {"2.1","2.2","2.3","2.4","2.5","2.6"} and (a.isdigit() or (sec=="2.2" and not a.startswith(("Form","-"))) or (sec=="2.5" and not a.startswith(("-","Contest")))):
            item=f"{a} / {b}"
            if sec=="2.3" and len(cols)>=7 and cols[6]!="A":
                gate="Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported"
            elif sec=="2.5": gate="WP3 registry and WP4 export; source rules before quoting"
            elif sec in {"2.1","2.2","2.3","2.4"}: gate="WP2 semantic ADR; WP4 descriptor and golden; WP5 editor"
            else: gate="WP3 style coverage; WP1 field reconciliation; WP4 if form-backed"
        elif label=="Templates" and sec=="2.7" and b.isdigit():
            item=f"{a} {b} / {c}"
            gate="WP2 layout and WP4 form goldens" if a=="FORM" else "WP3 curation / coverage"
        else: continue
        out.append(f"| {label} §{sec} | {item} | {gate} |")
        seen.append((label,sec))
for line in Q.splitlines():
    if line.startswith("| QSL-R2-"):
        _, key, family, *_ = (v.strip() for v in line.split("|"))
        out.append(f"| QSL §7 | {key} / {family} | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |")
        seen.append(("QSL","7"))
out += ["", "Enumerated rows: " + ", ".join(f"{a} §{b}: {seen.count((a,b))}"
                                         for a,b in dict.fromkeys(seen)) + ".", "",
 "### Source checks and outstanding proof", "",
 "- Used the [ARLHS rules](https://arlhs.com/awards/general-rules/) for lighthouse names and "
 "[ARRL IARU HF rules](https://www.arrl.org/iaru-hf-world-championship) for HQ society vs zone.",
 "- Mode and program labels, print/bureau margins, frame legibility, APRS sizes, third-party "
 "export formats, licensing, official form dimensions, and any contest/weather/satellite rules "
 "not checked against the primary source are not imported as conformance thresholds. Keep them "
 "on the workplan §6 verification list (WP2/3/4). No copied third-party forms or receiver claims.",
 "- Repo proof: WP0 production programs are not brought into this docs/test draft. Width/hash "
 "dependence, theme indices and additional ADR allocation remain integration gates; no cache or "
 "library version is finalized. The offline studies use only existing SCRIBE drawing operations.", ""]
(HERE / "coverage.md").write_text("\n".join(out))
