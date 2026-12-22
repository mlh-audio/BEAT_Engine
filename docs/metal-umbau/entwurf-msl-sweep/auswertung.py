"""Table of all whole-sweep runs in rohdaten/, run it in this folder: median (min to max) per engine, and the ratio of each neighbouring pair."""
import json, statistics as st
for c in ("viertel", "druckhorn", "voll", "cram"):
    for v in ("msl", "julia"):
        d = json.load(open(f"rohdaten/{v}_{c}.json")); R = d["rows"]
        w = {e: [r for r in R if r["engine"] == e and r["repeat"] > 0] for e in ("original", "fork")}
        out = [f"{c:9} {v:5}"]
        for k in ("wall_s", "assembly_s", "solve_s"):
            o, f = ([r[k] if k in r else r["timings_total_s"][k] for r in w[e]] for e in ("original", "fork"))
            if not o or not f: out.append(k + " ?"); continue
            out.append(f"{k[:-2]} {st.median(o):.2f} ({min(o):.1f}-{max(o):.1f}) / {st.median(f):.2f} ({min(f):.1f}-{max(f):.1f}) = {st.median(o)/st.median(f):.3f}x"
                       + (" pairs " + " ".join(f"{a/b:.3f}" for a, b in zip(o, f)) if k == "wall_s" else ""))
        print(" | ".join(out))
