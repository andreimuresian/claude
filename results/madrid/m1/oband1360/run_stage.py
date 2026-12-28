"""usage: run_stage.py jobs_file out_file   4 parallel FEM runs, resumable, keyed on job id."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
os.chdir(os.path.dirname(os.path.abspath(__file__))); jobs, out = sys.argv[1:3]; lock = Lock()
done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()
def run(j):
    jid, g, b, cw, ch, m, w = j.split()
    for nm in ("10", "24"):                                   # second try: more eigenmodes
        env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", MS="1.4", WL="1.36", NMODES=nm, NGUESS="1.94", NWIN="0.03", WG=w)
        p = subprocess.run([sys.executable, "run_m1.py", g, b, cw, ch, m], cwd="..", env=env, capture_output=True, text=True, timeout=2400)
        r = [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT")]
        if r:
            with lock: open(out, "a").write(json.dumps(dict(id=jid, **json.loads(r[0]))) + "\n")
            return
    with lock: open("fails.txt", "a").write(j.strip() + " | " + (p.stderr.strip().splitlines() or ["?"])[-1][:200] + "\n")
todo = [l for l in open(jobs) if l.split()[0] not in done]; print(len(todo), "to run", flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(run, todo))
print("DONE", sum(1 for _ in open(out)), "results")
