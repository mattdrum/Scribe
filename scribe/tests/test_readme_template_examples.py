"""The README's measured template demonstrations track their native vectors."""
import subprocess
import sys
from pathlib import Path


def test_template_measurements_and_vectors():
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, "tools/build_readme_templates.py", "--check"],
                   cwd=root, check=True, capture_output=True)
