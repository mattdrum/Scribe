"""Minimal reproduce: encoder accepts a 2-tuple LIN offset without error, but the
resulting XOP-64 payload desyncs on decode (P1 robustness gap).

Run: .venv-scribe/bin/python research/card-gen/gen/repro_dims_desync.py
"""
from scribe import dims as D

# Correct form per _off_mode(): None | ('x'|'y'|'z', dist) | (dx, dy, dz)
good = D.encode_items([D.setup(), ("LIN", (0, 0, 0), (100, 0, 0), ("y", -48), None)])
bad = D.encode_items([D.setup(), ("LIN", (0, 0, 0), (100, 0, 0), (0, -48), None)])

print("good payload decodes to:", [i[0] for i in D.decode_items(good)])
print("bad  payload decodes to:", [i[0] for i in D.decode_items(bad)])
assert [i[0] for i in D.decode_items(good)] == ["SETUP", "LIN"]
assert any(i[0] == "STOP" for i in D.decode_items(bad)), "expected desync (unknown kind)"
print("reproduced: 2-tuple offset encodes without error, decodes as unknown kind -> STOP")
