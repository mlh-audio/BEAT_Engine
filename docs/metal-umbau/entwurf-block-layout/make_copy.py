"""Copy the engine and give the copy a compact block layout. The repository and the installation stay untouched.

    python make_copy.py ENGINE_DIR TARGET_DIR GROUP

ENGINE_DIR is <...>/beat_engine. Today the 24 values of a pair lie in 24 streams, one whole chunk apart. In the copy
the 24 values of GROUP neighbouring pairs (a power of two) lie next to each other. The arithmetic and the order of
every sum are the same, so the matrix must stay bitwise equal (layout.jl prints its checksum).
"""

import shutil
import sys
from pathlib import Path

source, target, group = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), int(sys.argv[3])
if group < 1 or group & (group - 1):
    raise SystemExit("GROUP must be a power of two")
shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
src = target / "julia_local" / "src"


def compact(name, pair):
    shift = group.bit_length() - 1
    return (
        f"{name} = {pair} - Int32(1)\n"
        f"{name} = ({name} >> {shift}) * Int32({24 * group}) + ({name} & Int32({group - 1})) + Int32(1)\n"
        f"pair_stride = Int32({group})\n"
    )


def replace(file, old, new):
    text = (src / file).read_text()
    if text.count(old) != 1:
        raise SystemExit(f"{file}: expected exactly once: {old}")
    (src / file).write_text(text.replace(old, new))


pair = "test_position + element_count * (trial_local - Int32(1))"
replace("BeatEngineMetalFusedKernels.jl", f"base = {pair}\n", compact("base", pair))
replace("BeatEngineMetalBurtonMiller.jl", f"pair = {pair}\n", compact("pair", pair))
replace(
    "BeatEngineMetalBurtonMiller.jl",
    "pair = test_position + column_base\n",
    compact("pair", "test_position + column_base"),
)
allocation = "_METAL_FUSED_COMPONENTS * length(device_cache.element_indices) * tables.chunk_size"
padded = f"_METAL_FUSED_COMPONENTS * (length(device_cache.element_indices) * tables.chunk_size + {group})"
replace("BeatEngineMetalBurtonMiller.jl", allocation, padded)
print(target)
