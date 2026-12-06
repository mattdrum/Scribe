"""Run sim_real.py jobs in parallel. jobs file: one JSON list per line [mode, scen, nframes, snrs, extra_json, tag]."""
import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
jobs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
npar = int(sys.argv[2]) if len(sys.argv) > 2 else 7
os.makedirs("logs", exist_ok=True)
env = dict(os.environ, OMP_NUM_THREADS="1")
def run(j):
    m, s, nf, snrs, extra, tag = j
    with open(f"logs/{m}_{tag}.log", "w") as fo:
        subprocess.run([sys.executable, "sim_real.py", m, s, str(nf), snrs, extra, tag], stdout=fo, stderr=subprocess.STDOUT, env=env)
with ThreadPoolExecutor(npar) as ex: list(ex.map(run, jobs))
