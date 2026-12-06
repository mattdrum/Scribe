"""Cold centered rig pilot with the same search widths and different frequency forecasts."""

from concurrent.futures import ProcessPoolExecutor
import csv
import sys
from unittest.mock import patch

import persistent
from quill.modem.hf250 import PeerCarrier


class KeepFirst(PeerCarrier):
    def observe(self, time_s, frequency_hz, marker_rate):
        if self.time_s is None:
            super().observe(time_s, frequency_hz, 0.0)


class KeepLast(PeerCarrier):
    def predict(self, time_s):
        return self.frequency_hz


def run(task):
    draw, cls = task
    with patch.object(persistent, "PeerCarrier", cls):
        results = persistent.one(("cold718_path", draw, 10e6, None, True))
    return [(cls.__name__, *row) for row in results if row[4] == "peer" and row[3] == -6]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["forecast", *persistent.PAIR_FIELDS])
    with ProcessPoolExecutor(3) as pool:
        for rows in pool.map(run, ((i, cls) for i in range(32) for cls in (KeepFirst, KeepLast))):
            w.writerows(rows)
            sys.stdout.flush()
