"""Round horns on the CPU (axibem v3, numba) in a loop until STOP exists. One line per batch: end time, horns, seconds."""
import os, sys, time
import numpy as np
LAB = os.path.expanduser("~/Desktop/boundary-lab/lab/axibem"); sys.path.insert(0, LAB + "/v3")
import wg_batch as W
stop, limit = sys.argv[1], float(sys.argv[2])
rng = np.random.default_rng(42)
lo, hi = np.array([0, 30, 0.08, 0.2, 2, 0.005]), np.array([20, 60, 0.16, 1.0, 5, 0.03])
pool = [tuple(p) for p in lo + rng.random((200, 6)) * (hi - lo) if W.build_geom(tuple(p), 0.012) is not None][:24]
W.evaluate_raw(pool[:4], backend="numba")
print("bereit", time.time(), flush=True)
end = time.time() + limit
while time.time() < end and not os.path.exists(stop):
    t = time.time(); W.evaluate_raw(pool, backend="numba"); print(time.time(), len(pool), round(time.time() - t, 3), flush=True)
