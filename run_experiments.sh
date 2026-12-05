#!/usr/bin/env bash
# Chay thi nghiem cho CAU HINH VM HIEN TAI (so vCPU lay tu nproc).
# Moi so thread (1 2 4 8) chay 3 lan, luu vao results/cpu<p>_thr<t>.txt
# Cach dung: ./run_experiments.sh [N] [RUNS]   (mac dinh N=1536, RUNS=3)
# Chay script nay 3 lan: sau khi cau hinh VM 1 vCPU, 2 vCPU va 4 vCPU.
set -euo pipefail
cd "$(dirname "$0")"
make -s

N="${1:-1536}"
RUNS="${2:-3}"
P=$(nproc)
OUT=results
mkdir -p "$OUT"

echo "=== Current VM: $P vCPU | N=$N | $RUNS runs per configuration ==="
{ echo "# nproc"; nproc; echo; echo "# lscpu"; lscpu; } > "$OUT/vm_cpu${P}_info.txt"

for t in 1 2 4 8; do
    f="$OUT/cpu${P}_thr${t}.txt"
    : > "$f"
    echo "--- $P vCPU, $t thread(s) -> $f"
    for r in $(seq 1 "$RUNS"); do
        ./matmul "$N" "$t" | tee -a "$f" | awk -F= -v r="$r" '
            /^elapsed_s=/ {e=$2} /^cpu_s=/ {c=$2}
            /^voluntary_switches=/ {v=$2} /^involuntary_switches=/ {iv=$2}
            /^checksum=/ {cs=$2}
            END {printf "  run %d: elapsed=%ss cpu=%ss vol=%s invol=%s checksum=%s\n", r, e, c, v, iv, cs}'
        echo "" >> "$f"
    done
done

echo
echo "Finished the $P vCPU configuration. Results are in $OUT/."
echo "After running on 1, 2 and 4 vCPU: python3 collect_results.py && python3 plot.py"
