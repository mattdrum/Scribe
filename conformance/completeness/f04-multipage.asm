; Fictional reconstruction of the independent F04 report's multipage case.
; Nonconsecutive/nonascending IDs test traversal by stream order, not arithmetic.
.scribe {'version': 1, 'caps': 801, 'libset': 1, 'form': 'file'}
.chunk H {'w': 400, 'h': 240, 'bg': 16777215}
.chunk D {'pass_': 0}
TEXT (20, 35), 'Depot inventory'
TABLE (20, 50), (1, [110, 100], 24, [['Item', 'Count'], ['Paper lamps', '7'], ['Signal flags', '3']])
LINK (20, 145), 180, 35, 1, '9'
TEXT (20, 166), 'Go to chart'
.chunk G {'page': 9, 'title': 'Chart'}
.chunk D {'pass_': 0}
TEXT (20, 35), 'Supply counts'
CHART (20, 52), 330, 125, 3, 0
LINK (20, 196), 180, 30, 1, '4'
TEXT (20, 213), 'Go to notes'
.chunk G {'page': 4, 'title': 'Notes'}
.chunk D {'pass_': 0}
TEXT (20, 35), {'raw': 'Dépôt de l’Aurore'}
QR (20, 64), 3, 1, 'https://example.invalid/aurora'
LINK (165, 80), 180, 33, 1, '0'
TEXT (165, 103), 'Back to inventory'
.chunk r {}
DATASET 3, [('TITLE', 'Supply counts'), ('X0', 0), ('DX', 1)], [('lamps', [7, 8, 12])]
