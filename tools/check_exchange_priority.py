"""Replay the offline, pre-freeze priority scheduling comparison."""
import json
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def schedule(arrivals, marked):
    pending = list(arrivals)
    grants = []
    promotions = []
    for row in range(1, len(pending) + 1):
        prior = [(n, peer) for n, peer in promotions if row - n < 4]
        choice = pending[0]
        if not prior:
            choice = next((peer for peer in pending if peer in marked), choice)
        if choice != pending[0]:
            promotions.append((row, choice))
        pending.remove(choice)
        grants.append(choice)
    return grants, [n for n, _ in promotions]


def crc8(raw):
    crc = 0
    for byte in raw:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return crc


def check():
    data = json.loads((ROOT / 'docs/research/exchange-design/priority-counterfactual.json').read_text())
    arrivals = sorted(data['arrivals'], key=lambda a: a['decoded_s'])
    stations = [a['station'] for a in arrivals]
    for a in arrivals:
        plain, marked = (bytes.fromhex(a[k]) for k in ('ordinary_hex', 'marked_hex'))
        for b, field in ((plain, 0x10), (marked, 0x11)):
            assert len(b) == 8 and int.from_bytes(b[:4], 'big') == zlib.crc32(a['station'].encode())
            assert b[5] == field and b[6] == a['units'] <= 7 and b[7] == crc8(b[:-1])
        assert plain[:5] == marked[:5] and a['intent'] == 'chat'
    assert len(data['runs']) == 3
    for run in data['runs']:
        order, _ = schedule(stations, run['marks'])
        assert order == run['grant_order']
        waits = [round(data['row_starts_s'][order.index(a['station'])] - a['decoded_s'], 3) for a in arrivals]
        assert waits == [run['displaced_wait_s'], run['urgent_wait_from_decode_s']]
        assert round(170.05 - waits[1], 3) == run['saved_s']
        assert round(waits[0] - 88.05, 3) == run['displaced_delta_s']
    four = data['four_marked']
    assert len(set(four['marks'])) == 4
    assert schedule(four['arrivals'], four['marks']) == (four['grant_order'], four['promoted_rows'])
    print('Three timing comparisons and the four-marked rolling-cap case passed.')


if __name__ == '__main__':
    check()
