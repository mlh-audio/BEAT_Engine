#!/bin/bash
# whole sweeps: original engine 0.10.0 against a copy with another pair kernel, alternating, one Metal solve at a time
B=~/Desktop/boundary-lab/lab/kernel_sweep; cd $B; rm -f fertig
P=~/Desktop/boundary-lab/.venv/bin/python; export PATH="$HOME/.juliaup/bin:$PATH"
st=
m() { v=$1; c=$2; n=$3; o=$B/${v}_$c
  echo "$(date +%H:%M:%S) start $v $c x$n"
  caffeinate -ims $P fork_$v/scripts/metal_umbau/bench.py run --engines original,fork --cases $c --repeats $n --out $o > $o.run.log 2>&1; r=$?
  $P fork_$v/scripts/metal_umbau/bench.py check $o --cases $c --mode reorder > $o.reorder.log 2>&1; q=$?
  $P fork_$v/scripts/metal_umbau/bench.py check $o --cases $c --mode accuracy > $o.accuracy.log 2>&1; a=$?
  echo "$(date +%H:%M:%S) $v $c run $r reorder $q accuracy $a"; st="$st $v/$c:$r/$q/$a"; }
for v in msl julia; do m $v viertel 5; done
for c in druckhorn voll; do for v in msl julia; do m $v $c 3; done; done
for v in msl julia; do m $v cram 1; done
echo "$st" > fertig
