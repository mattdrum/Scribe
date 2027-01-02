"""Check unconditional module-level imports in the installed Python package."""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTIONS = {"PIL": "pillow", "HersheyFonts": "hershey-fonts", "cairo": "pycairo",
                 "zxingcpp": "zxing-cpp"}


def names(requirements):
    return {re.match(r"[\w.-]+", req)[0].lower().replace("_", "-") for req in requirements}


def hard_imports():
    for path in (ROOT / "scribe/scribe").rglob("*.py"):
        if "tests" in path.parts:
            continue
        for stmt in ast.parse(path.read_bytes()).body:
            if isinstance(stmt, ast.Import):
                yield from (alias.name.split(".")[0] for alias in stmt.names)
            elif isinstance(stmt, ast.ImportFrom) and not stmt.level:
                yield stmt.module.split(".")[0]


if __name__ == "__main__":
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    requirements = (ROOT / "scribe/requirements.txt").read_text().splitlines()
    required = {DISTRIBUTIONS.get(mod, mod.lower()) for mod in set(hard_imports()) - sys.stdlib_module_names - {"scribe"}}
    for filename, deps in (("pyproject.toml", project["dependencies"]),
                           ("requirements.txt", [line for line in requirements if line and not line.startswith("#")])):
        if missing := required - names(deps):
            sys.exit(f"{filename} lacks hard dependencies: {sorted(missing)}")
    print("Hard imports are declared in both dependency lists.")
