"""Throughput test: one and two searches at a time, and round horns on the CPU next to one search. Changes no code."""
import json, os, re, subprocess, sys, time
H = os.path.expanduser; D = H("~/Desktop/boundary-lab/lab/durchsatz"); B = H("~/Desktop/metal-shader-pruefung")
PY = H("~/Desktop/boundary-lab/lab/.venv/bin/python"); N = 10
ENV = dict(os.environ, PYTHONPATH=f"{B}/engine/src:{B}/formenfinder", BLAB_METAL_PAIR_KERNEL="msl", PYTHONDONTWRITEBYTECODE="1",
           PATH=H("~/.juliaup/bin") + ":" + os.environ["PATH"])
AENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", NUMBA_CACHE_DIR=f"{D}/numba")
log = open(f"{D}/system.jsonl", "a")
def run(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def watch(name, procs, stop=lambda: False):
    while any(p.poll() is None for p in procs) and not stop():
        free = int(re.search(r"(\d+)%", run("memory_pressure", "-Q"))[1]); level = int(run("sysctl", "-n", "kern.memorystatus_vm_pressure_level"))
        swap = run("sysctl", "-n", "vm.swapusage").split("used = ")[1].split()[0]
        therm = " ".join(l.strip() for l in run("pmset", "-g", "therm").splitlines() if "No " not in l and l.strip())
        gb = sum(int(l.split()[0]) for l in run("ps", "-axo", "rss,comm").splitlines()[1:] if "julia" in l) / 1e6
        log.write(json.dumps({"t": time.time(), "lauf": name, "free_pct": free, "level": level, "swap": swap, "therm": therm, "julia_rss_gb": round(gb, 2)}) + "\n"); log.flush()
        if level >= 4 or free < 10 or any(p.poll() not in (None, 0) for p in procs):
            print("ABBRUCH", name, free, level, [p.poll() for p in procs], flush=True)
            [p.terminate() for p in procs if p.poll() is None]; sys.exit(1)
        time.sleep(3)
    bad = [p.poll() for p in procs if p.poll() not in (None, 0)]
    if bad: print("ABBRUCH Fehlercode", name, bad, flush=True); sys.exit(1)
def tmp(name):  # own lock file: waveguide_opt refuses a second Metal run, which is what this test measures on purpose
    os.makedirs(f"{D}/tmp/{name}", exist_ok=True); return f"{D}/tmp/{name}"
def search(name, *extra):
    return subprocess.Popen([PY, "-m", "waveguide_opt", "ga", f"{D}/{name}", "--backend", "metal", "--seed", "1", "--budget", str(N), *extra],
                            cwd=B, env=dict(ENV, TMPDIR=tmp(name)), stdout=open(f"{D}/{name}.log", "w"), stderr=subprocess.STDOUT)
def axi(name, limit, threads):
    return subprocess.Popen([PY, f"{D}/axi.py", f"{D}/{name}.stop", str(limit)], env=dict(AENV, NUMBA_NUM_THREADS=str(threads)), cwd=D,
                            stdout=open(f"{D}/{name}.log", "w"), stderr=subprocess.STDOUT)
def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
# second part: the first two steps showed two OpenBLAS pools fighting for the cores (solve 4.5 -> 61 s), so fewer BLAS threads
ENV["OPENBLAS_NUM_THREADS"] = "4"
say("zwei, je 4 Threads, 4 BLAS"); watch("zwei_blas4", [search("zwei_blas4_a", "--threads", "4"), search("zwei_blas4_b", "--threads", "4")])
del ENV["OPENBLAS_NUM_THREADS"]
say("allein 2"); watch("allein_2", [search("allein_2")])
for threads in (10, 4):
    say("rund allein", threads); watch(f"rund_allein_{threads}", [axi(f"rund_allein_{threads}", 20, threads)])
    say("rund neben Metal", threads); s, a = search(f"neben_{threads}"), axi(f"rund_neben_{threads}", 600, threads)
    watch(f"neben_{threads}", [s, a], stop=lambda: s.poll() is not None)
    open(f"{D}/rund_neben_{threads}.stop", "w").close(); a.wait()
say("FERTIG")
