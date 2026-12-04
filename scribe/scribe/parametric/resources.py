import json
from functools import lru_cache
from ..resources import RESOURCE_ROOT


@lru_cache(maxsize=16)
def registry(name):
    path = RESOURCE_ROOT / "spec/parametric/reference" / (name + ".json")
    return json.loads(path.read_bytes())


def rows(name, field):
    return registry(name)[field]
