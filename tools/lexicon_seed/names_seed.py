#!/usr/bin/env python3
"""One-off: build spec/lexicon/given_names.csv and surnames.csv from the public-domain sources.

    python tools/lexicon_seed/names_seed.py SSA_TOTALS_CSV CENSUS_SURNAMES_CSV

SSA_TOTALS_CSV: name,sex,n summed over 1880-2017 from the SSA national baby-name files (via the CC0 R package
`babynames` 1.0.1 on CRAN, which is the SSA data verbatim; ssa.gov refused a direct download from the build box).
CENSUS_SURNAMES_CSV: Names_2010Census.csv, US Census Bureau 2010 surnames (identical copy published by the CFPB at
github.com/cfpb/proxy-methodology; census.gov refused a direct download from the build box).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "spec" / "lexicon"
N_GIVEN, N_SUR = 5000, 10000


def title(n):
    """Census names are upper case with punctuation removed; Mc names get their usual inner capital."""
    t = n.capitalize()
    if t.startswith("Mc") and len(t) > 3:
        t = "Mc" + t[2:].capitalize()
    return t


def main(ssa, census):
    tot = defaultdict(lambda: [0, 0])
    allbirths = 0
    with open(ssa, newline="") as f:
        for r in csv.DictReader(f):
            n = int(float(r["n"]))
            tot[r["name"]][0 if r["sex"] == "F" else 1] += n
            allbirths += n
    ranked = sorted(tot.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), kv[0]))[:N_GIVEN]
    cover = sum(a + b for _, (a, b) in ranked)
    with open(OUT / "given_names.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "name", "count", "female", "male"])
        for i, (name, (fe, ma)) in enumerate(ranked, 1):
            w.writerow([i, name, fe + ma, fe, ma])
    rows = []
    with open(census, newline="") as f:
        for r in csv.DictReader(f):
            if r["name"] == "ALL OTHER NAMES":
                continue
            rows.append(r)
            if len(rows) == N_SUR:
                break
    with open(OUT / "surnames.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "name", "count", "prop100k", "cum_prop100k"])
        for r in rows:
            w.writerow([r["rank"], title(r["name"]), r["count"], r["prop100k"], r["cum_prop100k"]])
    (OUT / "names_coverage.txt").write_text(
        f"ssa_births_total {allbirths}\nssa_top{N_GIVEN}_births {cover}\n"
        f"census_top{N_SUR}_cum_prop100k {rows[-1]['cum_prop100k']}\n")
    print(f"given: top {N_GIVEN} cover {cover / allbirths:.2%} of SSA births 1880-2017; "
          f"surnames: top {N_SUR} cover {float(rows[-1]['cum_prop100k']) / 1000:.2f}% of the 2010 Census population")


if __name__ == "__main__":
    main(*sys.argv[1:3])
