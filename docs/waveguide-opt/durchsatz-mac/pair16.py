"""--pair (PR 14, e011ca6) on the mesh up to 16 kHz with the learning finder: alone, two at a time, alone again."""
import json, os, re, statistics, subprocess, sys, time
H = os.path.expanduser; K = H("~/Desktop/beat-engine-pair"); PY = H("~/Desktop/boundary-lab/lab/.venv/bin/python")
D = H("~/Desktop/boundary-lab/lab/durchsatz/pair16"); os.makedirs(D)  # must be new
ENV = dict(os.environ, PYTHONPATH=f"{K}/src:{K}", PATH=H("~/.juliaup/bin") + ":" + os.environ["PATH"])
for name in ("OPENBLAS_NUM_THREADS", "BLAB_METAL_PAIR_KERNEL", "BLAB_METAL_FIELD_CHUNKS"): ENV.pop(name, None)
log = open(f"{D}/system.jsonl", "a")
def run(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def command(name, seed, *extra): return [PY, "-m", "waveguide_opt", "model", f"{D}/{name}", "--backend", "metal", "--seed", str(seed), "--budget", "20", *extra]
def search(*a): return subprocess.Popen(command(*a), cwd=K, env=ENV, stdout=open(f"{D}/{a[0]}.log", "w"), stderr=subprocess.STDOUT)
def records(name):
    path = f"{D}/{name}/evaluations.jsonl"
    return [json.loads(l) for l in open(path) if l.endswith("\n")] if os.path.exists(path) else []
def watch(names, procs, limit=None, extra=None):
    while any(p.poll() is None for p in procs):
        free = int(re.search(r"(\d+)%", run("memory_pressure", "-Q"))[1]); level = int(run("sysctl", "-n", "kern.memorystatus_vm_pressure_level"))
        swap = run("sysctl", "-n", "vm.swapusage").split("used = ")[1].split()[0]
        therm = " ".join(l.strip() for l in run("pmset", "-g", "therm").splitlines() if "No " not in l and l.strip())
        rss = [l.split(None, 1) for l in run("ps", "-axo", "rss,comm").splitlines()[1:]]
        gb = {k: round(sum(int(r) for r, c in rss if k in c.lower()) / 1e6, 2) for k in ("julia", "python")}
        log.write(json.dumps({"t": time.time(), "lauf": names, "free_pct": free, "level": level, "swap": swap, "therm": therm, **gb}) + "\n"); log.flush()
        why = None
        if level >= 4 or free < 10: why = f"Speicher: frei {free} %, Stufe {level}"
        if any(p.poll() not in (None, 0) for p in procs): why = f"Fehlercode {[p.poll() for p in procs]}"
        if limit:
            late = [[r["timings"]["total_s"] for r in records(n)[1:]] for n in names]
            if any(len(t) >= 2 and statistics.median(t) > limit for t in late): why = f"Durchsatz bricht ein: {late}, Grenze {limit:.1f} s"
        if why:
            say("ABBRUCH", why); [p.terminate() for p in procs if p.poll() is None]; sys.exit(1)
        if extra and all(len(records(n)) >= 2 for n in names): extra(); extra = None
        time.sleep(3)
    if any(p.poll() for p in procs): say("ABBRUCH Fehlercode", [p.poll() for p in procs]); sys.exit(1)
def third():
    for name, extra in (("dritter_pair", ["--pair"]), ("dritter_ohne", [])):
        t = time.time()
        try: r = subprocess.run(command(name, 3, *extra), cwd=K, env=ENV, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired: say("ABBRUCH", name, "wurde nicht abgelehnt"); os._exit(1)
        say(name, "Exit", r.returncode, f"nach {time.time() - t:.1f} s:", (r.stdout + r.stderr).strip()[-200:], "Ordner angelegt:", os.path.exists(f"{D}/{name}"))
say("allein"); watch(["allein"], [search("allein", 1)])
single = statistics.median(r["timings"]["total_s"] for r in records("allein")[1:])
say(f"Median {single:.2f} s"); say("paar")  # above twice the single time two runs do less than one
watch(["paar_1", "paar_2"], [search("paar_1", 1, "--pair"), search("paar_2", 2, "--pair")], 2 * single, third)
say("allein_2"); watch(["allein_2"], [search("allein_2", 1)])
say("FERTIG")
