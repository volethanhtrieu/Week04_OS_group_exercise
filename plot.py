#!/usr/bin/env python3
"""Ve do thi median elapsed time theo so thread, moi duong la mot cau hinh vCPU.

Doc results/results.csv (tao boi collect_results.py).
- Luon ghi results/elapsed_vs_threads.svg (chi dung thu vien chuan, mo bang trinh duyet).
- Neu co matplotlib, ghi them results/elapsed_vs_threads.png.

Cach dung: python3 plot.py [thu_muc_ket_qua]   (mac dinh: results)
"""
import csv
import os
import sys

COLORS = {1: "#d62728", 2: "#1f77b4", 4: "#2ca02c"}
MARKERS = {1: "o", 2: "s", 4: "^"}


def load(folder):
    data = {}
    with open(os.path.join(folder, "results.csv")) as f:
        for row in csv.DictReader(f):
            if not row["median_elapsed_s"]:
                continue
            p, t = int(row["vcpus"]), int(row["threads"])
            data.setdefault(p, []).append((t, float(row["median_elapsed_s"])))
    for p in data:
        data[p].sort()
    return data


def write_svg(data, path):
    W, H, L, R, T, B = 720, 460, 80, 150, 50, 60
    pw, ph = W - L - R, H - T - B
    xs = [1, 2, 4, 8]                       # truc x dat deu theo 1,2,4,8 (log2)
    ymax = max(e for pts in data.values() for _, e in pts) * 1.1

    def X(t):
        return L + xs.index(t) / (len(xs) - 1) * pw if t in xs else L

    def Y(v):
        return T + ph - v / ymax * ph

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'font-family="sans-serif" font-size="13">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="{W/2 - R/2 + L/2}" y="28" text-anchor="middle" font-size="16">'
         f'Median elapsed time vs. number of threads</text>']
    for i in range(6):                      # luoi + nhan truc y
        v = ymax * i / 5
        s.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{L+pw}" y2="{Y(v):.1f}" stroke="#ddd"/>')
        s.append(f'<text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v:.2f}</text>')
    for t in xs:
        s.append(f'<line x1="{X(t):.1f}" y1="{T}" x2="{X(t):.1f}" y2="{T+ph}" stroke="#eee"/>')
        s.append(f'<text x="{X(t):.1f}" y="{T+ph+20}" text-anchor="middle">{t}</text>')
    s.append(f'<rect x="{L}" y="{T}" width="{pw}" height="{ph}" fill="none" stroke="#333"/>')
    s.append(f'<text x="{L+pw/2}" y="{H-15}" text-anchor="middle">Number of computing threads</text>')
    s.append(f'<text x="20" y="{T+ph/2}" text-anchor="middle" '
             f'transform="rotate(-90 20 {T+ph/2})">Median elapsed time (s)</text>')
    for k, p in enumerate(sorted(data)):
        c = COLORS.get(p, "#555")
        pts = " ".join(f"{X(t):.1f},{Y(e):.1f}" for t, e in data[p])
        s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2.5"/>')
        for t, e in data[p]:
            s.append(f'<circle cx="{X(t):.1f}" cy="{Y(e):.1f}" r="4.5" fill="{c}"/>')
            s.append(f'<text x="{X(t)+6:.1f}" y="{Y(e)-8:.1f}" font-size="11" fill="{c}">{e:.2f}</text>')
        ly = T + 20 + k * 24
        s.append(f'<line x1="{L+pw+20}" y1="{ly}" x2="{L+pw+45}" y2="{ly}" stroke="{c}" stroke-width="3"/>')
        s.append(f'<text x="{L+pw+52}" y="{ly+4}">{p} vCPU</text>')
    s.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(s))


def write_png(data, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for p in sorted(data):
        ts = [t for t, _ in data[p]]
        es = [e for _, e in data[p]]
        ax.plot(ts, es, marker=MARKERS.get(p, "o"), color=COLORS.get(p), label=f"{p} vCPU")
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8])
    ax.set_xticklabels(["1", "2", "4", "8"])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Number of computing threads")
    ax.set_ylabel("Median elapsed time (s)")
    ax.set_title("Median elapsed time vs. number of threads")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    return True


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "results"
    data = load(folder)
    if not data:
        sys.exit("Khong co du lieu. Hay chay collect_results.py truoc.")
    svg = os.path.join(folder, "elapsed_vs_threads.svg")
    write_svg(data, svg)
    print(f"Wrote: {svg}")
    png = os.path.join(folder, "elapsed_vs_threads.png")
    if write_png(data, png):
        print(f"Wrote: {png}")
    else:
        print("(matplotlib not found -> SVG only. Install: sudo apt install python3-matplotlib)")


if __name__ == "__main__":
    main()
