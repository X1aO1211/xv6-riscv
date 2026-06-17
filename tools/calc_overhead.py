import re
import sys
import csv
from collections import defaultdict

import matplotlib.pyplot as plt

TICK_RE = re.compile(r"\bIOGEN\b.*?\bticks=(\d+)\b")
PHASE_RE = re.compile(r"\bphase=(\w+)\b")


def parse_log(path: str):
    total_ticks = 0
    total_lines = 0
    phase_totals = defaultdict(int)
    phase_counts = defaultdict(int)

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = TICK_RE.search(line)
            if not m:
                continue

            ticks = int(m.group(1))
            total_ticks += ticks
            total_lines += 1

            p = PHASE_RE.search(line)
            if p:
                phase = p.group(1)
                phase_totals[phase] += ticks
                phase_counts[phase] += 1

    phase_avgs = {}
    for phase in phase_totals:
        count = phase_counts.get(phase, 0)
        phase_avgs[phase] = phase_totals[phase] / count if count else 0

    return {
        "path": path,
        "total_ticks": total_ticks,
        "total_lines": total_lines,
        "phase_totals": dict(phase_totals),
        "phase_counts": dict(phase_counts),
        "phase_avgs": phase_avgs,
    }


def print_report(name: str, data: dict):
    print(f"=== {name} ===")
    print(f"file         : {data['path']}")
    print(f"IOGEN lines  : {data['total_lines']}")
    print(f"total ticks  : {data['total_ticks']}")

    if data["phase_totals"]:
        print("phase totals :")
        for phase in sorted(data["phase_totals"]):
            total = data["phase_totals"][phase]
            count = data["phase_counts"].get(phase, 0)
            avg = data["phase_avgs"].get(phase, 0)
            print(f"  {phase:<8} total={total:<6} count={count:<4} avg={avg:.2f}")
    print()


def save_summary_csv(off: dict, on: dict, overhead_ticks: int, overhead_pct: float, output_csv: str):
    rows = [
        {
            "mode": "OFF",
            "file": off["path"],
            "iogen_lines": off["total_lines"],
            "total_ticks": off["total_ticks"],
            "overhead_percent": "",
        },
        {
            "mode": "ON",
            "file": on["path"],
            "iogen_lines": on["total_lines"],
            "total_ticks": on["total_ticks"],
            "overhead_percent": "",
        },
        {
            "mode": "OVERHEAD",
            "file": "",
            "iogen_lines": "",
            "total_ticks": overhead_ticks,
            "overhead_percent": f"{overhead_pct:.2f}",
        },
    ]

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["mode", "file", "iogen_lines", "total_ticks", "overhead_percent"],
        )
        writer.writeheader()
        writer.writerows(rows)


def plot_total_ticks(off: dict, on: dict, overhead_pct: float, output_png: str):
    labels = ["Broker OFF", "Broker ON"]
    values = [off["total_ticks"], on["total_ticks"]]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, values)

    ax.set_title("Broker Runtime Overhead")
    ax.set_ylabel("Total ticks")

    ymax = max(values) * 1.22
    ax.set_ylim(0, ymax)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + ymax * 0.02,
            f"{value}",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
        )

    ax.text(
        0.5,
        ymax * 0.92,
        f"Overhead = {overhead_pct:.2f}%",
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
    )

    plt.tight_layout()
    plt.savefig(output_png, dpi=200, bbox_inches="tight")
    plt.close()


def main():
    if len(sys.argv) != 3:
        print("usage: python calc_overhead.py raw_broker_off.log raw_broker_on.log")
        sys.exit(1)

    off_path = sys.argv[1]
    on_path = sys.argv[2]

    off = parse_log(off_path)
    on = parse_log(on_path)

    print_report("BROKER OFF", off)
    print_report("BROKER ON", on)

    if off["total_lines"] == 0:
        print("ERROR: no IOGEN ticks found in OFF log")
        sys.exit(1)

    overhead_ticks = on["total_ticks"] - off["total_ticks"]
    overhead_pct = (overhead_ticks / off["total_ticks"]) * 100

    print("=== OVERHEAD ===")
    print(f"off total ticks : {off['total_ticks']}")
    print(f"on total ticks  : {on['total_ticks']}")
    print(f"extra ticks     : {overhead_ticks}")
    print(f"overhead %      : {overhead_pct:.2f}")

    summary_csv = "overhead_summary.csv"
    total_png = "overhead_total_ticks.png"

    save_summary_csv(off, on, overhead_ticks, overhead_pct, summary_csv)
    plot_total_ticks(off, on, overhead_pct, total_png)

    print()
    print(f"Saved summary CSV : {summary_csv}")
    print(f"Saved chart       : {total_png}")


if __name__ == "__main__":
    main()