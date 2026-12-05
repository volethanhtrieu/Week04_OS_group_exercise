#!/usr/bin/env python3
"""Doc results/cpu<p>_thr<t>.txt, tinh trung vi (median), speedup, kiem tra
checksum, ghi results/results.csv (theo dung mau results_template.csv) va in bang.

Cach dung: python3 collect_results.py [thu_muc_ket_qua]   (mac dinh: results)
"""
import csv
import os
import re
import sys
from statistics import median

VCPUS = [1, 2, 4]
THREADS = [1, 2, 4, 8]
FIELDS = ["vcpus", "threads", "elapsed_s_run1", "elapsed_s_run2", "elapsed_s_run3",
          "median_elapsed_s", "median_cpu_s", "median_voluntary_switches",
          "median_involuntary_switches", "speedup", "checksum"]


def parse_runs(path):
    """Moi lan chay bat dau bang dong matrix_size=...; tra ve list dict."""
    runs, cur = [], None
    with open(path) as f:
        for line in f:
            m = re.match(r"^(\w+)=(\S+)$", line.strip())
            if not m:
                continue
            key, val = m.groups()
            if key == "matrix_size":
                cur = {}
                runs.append(cur)
            if cur is not None:
                cur[key] = val
    return [r for r in runs if "elapsed_s" in r]


def fmt(x, nd=6):
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "results"
    rows, baseline, checksums, sizes, missing = [], {}, set(), set(), []

    for p in VCPUS:
        for t in THREADS:
            path = os.path.join(folder, f"cpu{p}_thr{t}.txt")
            if not os.path.exists(path):
                missing.append(path)
                continue
            runs = parse_runs(path)
            if not runs:
                missing.append(path)
                continue
            el = [float(r["elapsed_s"]) for r in runs]
            row = {
                "vcpus": p, "threads": t,
                "elapsed": el,
                "median_elapsed_s": median(el),
                "median_cpu_s": median(float(r["cpu_s"]) for r in runs),
                "median_voluntary_switches": median(int(r["voluntary_switches"]) for r in runs),
                "median_involuntary_switches": median(int(r["involuntary_switches"]) for r in runs),
                "checksums": {r["checksum"] for r in runs},
            }
            checksums |= row["checksums"]
            sizes |= {r["matrix_size"] for r in runs}
            if t == 1:
                baseline[p] = row["median_elapsed_s"]
            rows.append(row)

    for r in rows:
        b = baseline.get(r["vcpus"])
        r["speedup"] = b / r["median_elapsed_s"] if b else None

    # Ghi CSV theo mau
    out_csv = os.path.join(folder, "results.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in rows:
            el = (r["elapsed"] + ["", "", ""])[:3]
            w.writerow([r["vcpus"], r["threads"], *[fmt(x) for x in el],
                        fmt(r["median_elapsed_s"]), fmt(r["median_cpu_s"]),
                        fmt(r["median_voluntary_switches"]),
                        fmt(r["median_involuntary_switches"]),
                        fmt(r["speedup"], 3) if r["speedup"] else "",
                        ";".join(sorted(r["checksums"]))])

    # In bang tom tat (them cot cpu/elapsed = so thread chay song song trung binh)
    print(f"Matrix size: {', '.join(sorted(sizes)) or '?'}")
    hdr = f"{'vCPU':>4} {'thr':>3} {'elapsed(s)':>10} {'cpu(s)':>8} {'cpu/elap':>8} " \
          f"{'vol':>6} {'invol':>7} {'speedup':>7}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        par = r["median_cpu_s"] / r["median_elapsed_s"]
        sp = f"{r['speedup']:.2f}" if r["speedup"] else "-"
        print(f"{r['vcpus']:>4} {r['threads']:>3} {r['median_elapsed_s']:>10.4f} "
              f"{r['median_cpu_s']:>8.4f} {par:>8.2f} {r['median_voluntary_switches']:>6g} "
              f"{r['median_involuntary_switches']:>7g} {sp:>7}")

    print()
    if len(sizes) > 1:
        print(f"WARNING: multiple matrix sizes were used: {sorted(sizes)}")
    if len(checksums) == 1:
        print(f"Checksum: all runs MATCH ({checksums.pop()})")
    elif checksums:
        print(f"WARNING: checksums DO NOT match: {sorted(checksums)}")
    if missing:
        print("Missing configurations (not run yet):")
        for m in missing:
            print("  -", m)
    print(f"Wrote: {out_csv}")


if __name__ == "__main__":
    main()
