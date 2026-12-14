# Size history

The no-growth ledger (ADR D16, `tools/size_ledger.py`) records exact sizes of the shipped sample cards and 12 canaries.
A card may only get bigger if its path is named below with the reason. Shrinking is always fine: rerun
`python tools/size_ledger.py --write`.

## 0.2 conversion (Slice 5)

Baseline ledger. 194 shipped sample cards, alpha (0.1) as committed on main 6e7e8eef against 0.2:

| | bytes |
|---|---:|
| alpha, as committed | 84,547 |
| alpha re-encoded without compression | 84,521 |
| 0.2 re-encoded without compression | 79,749 (-5.6%) |
| 0.2 as committed, robust compression | 68,233 (-19.3%) |

Per-card sizes are in `size-ledger.json`. Cards that are a few bytes bigger in 0.2 than in alpha (for example
`scribe/samples/p2/chart.sbrd`, 459 to 461) are fields-only or tiny cards where the 0.2 header costs more than the
removed H chunk saved.

## 0.2 on-air trims (Slice 6c)

The 194 shipped cards total 67,345 bytes, down 888 bytes from 68,233.
The regenerated files omit local metadata, duplicate contact fields and unused template slots.
The sample alias `conformance/valid/chart.sbrd` changed from 461 to 396 bytes.
