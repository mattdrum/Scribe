"""ADIF band names and inclusive MHz ranges used by the log importer and receivers."""
import json

from .resources import RESOURCE_ROOT

BANDS = [tuple(row) for row in json.loads((RESOURCE_ROOT / "spec/equipment/adif-bands.json").read_bytes())]


def band_for_mhz(mhz):
    return next((name for name, low, high in BANDS if low <= mhz <= high), None)
