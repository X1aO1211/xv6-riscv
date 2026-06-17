import re
import glob
import csv
from statistics import mean


def grab(pattern, text, cast=float, default=None):
    m = re.search(pattern, text, re.MULTILINE)
    if not m:
        return default
    return cast(m.group(1))


def count_section_entries(text, section_title, entry_pattern):
    sec = re.search(
        rf"=== {re.escape(section_title)} ===\n(.*?)(?=\n=== |\Z)",
        text,
        re.DOTALL,
    )
    if not sec:
        return 0

    body = sec.group(1)
    return len(re.findall(entry_pattern, body, re.MULTILINE))


def parse_report(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    return {
        "file": path,

        # Core counts
        "matched": grab(r"Matched requests\s*:\s*(\d+)", text, int, 0),
        "boundary_starts": grab(r"Boundary unmatched starts\s*:\s*(\d+)", text, int, 0),
        "boundary_ends": grab(r"Boundary unmatched ends\s*:\s*(\d+)", text, int, 0),
        "true_starts": grab(r"True unmatched starts\s*:\s*(\d+)", text, int, 0),
        "true_ends": grab(r"True unmatched ends\s*:\s*(\d+)", text, int, 0),
        "unparsed": grab(r"Unparsed lines\s*:\s*(\d+)", text, int, 0),

        # Latency stats
        "min": grab(r"Min latency\s*:\s*([0-9.]+)", text, float),
        "avg": grab(r"Average latency\s*:\s*([0-9.]+)", text, float),
        "p50": grab(r"p50 latency\s*:\s*([0-9.]+)", text, float),
        "p95": grab(r"p95 latency\s*:\s*([0-9.]+)", text, float),
        "p99": grab(r"p99 latency\s*:\s*([0-9.]+)", text, float),
        "max": grab(r"Max latency\s*:\s*([0-9.]+)", text, float),

        # Optional diagnostic counts
        "dup_issue_warns": count_section_entries(
            text,
            "Duplicate ISSUE Diagnostics",
            r"^\[PAIRING_WARN\]\s+duplicate ISSUE detected",
        ),
        "meta_warns": count_section_entries(
            text,
            "Metadata Warnings",
            r"^\[META_WARN\]",
        ),
        "latency_integrity_warns": count_section_entries(
            text,
            "Latency Integrity Warnings",
            r"^\[PAIRING_WARN\]",
        ),
    }


def avg_of(rows, key):
    vals = [r[key] for r in rows if r[key] is not None]
    return mean(vals) if vals else None


def safe_fmt(v, digits=2):
    return f"{v:.{digits}f}" if v is not None else "N/A"


def summarize(paths, out_csv, label):
    rows = [parse_report(p) for p in sorted(paths)]

    if not rows:
        print(f"\n=== {label} summary ===")
        print("No matching report files found.")
        return []

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "file",
                "matched",
                "boundary_starts",
                "boundary_ends",
                "true_starts",
                "true_ends",
                "unparsed",
                "dup_issue_warns",
                "meta_warns",
                "latency_integrity_warns",
                "min",
                "avg",
                "p50",
                "p95",
                "p99",
                "max",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n=== {label} per-run summary ===")
    for r in rows:
        print(
            f"{r['file']}: "
            f"matched={r['matched']} "
            f"true_unmatched={r['true_starts'] + r['true_ends']} "
            f"dup_issue={r['dup_issue_warns']} "
            f"avg={safe_fmt(r['avg'])} "
            f"p95={safe_fmt(r['p95'])} "
            f"p99={safe_fmt(r['p99'])} "
            f"max={safe_fmt(r['max'])}"
        )

    print(f"\n=== {label} aggregate summary ===")
    print(f"runs                      : {len(rows)}")
    print(f"avg matched               : {safe_fmt(avg_of(rows, 'matched'))}")
    print(f"avg boundary starts       : {safe_fmt(avg_of(rows, 'boundary_starts'))}")
    print(f"avg boundary ends         : {safe_fmt(avg_of(rows, 'boundary_ends'))}")
    print(f"avg true starts           : {safe_fmt(avg_of(rows, 'true_starts'))}")
    print(f"avg true ends             : {safe_fmt(avg_of(rows, 'true_ends'))}")
    print(f"avg unparsed lines        : {safe_fmt(avg_of(rows, 'unparsed'))}")
    print(f"avg duplicate ISSUE warns : {safe_fmt(avg_of(rows, 'dup_issue_warns'))}")
    print(f"avg metadata warns        : {safe_fmt(avg_of(rows, 'meta_warns'))}")
    print(f"avg latency integrity warn: {safe_fmt(avg_of(rows, 'latency_integrity_warns'))}")
    print(f"avg min latency           : {safe_fmt(avg_of(rows, 'min'))}")
    print(f"avg mean latency          : {safe_fmt(avg_of(rows, 'avg'))}")
    print(f"avg p50 latency           : {safe_fmt(avg_of(rows, 'p50'))}")
    print(f"avg p95 latency           : {safe_fmt(avg_of(rows, 'p95'))}")
    print(f"avg p99 latency           : {safe_fmt(avg_of(rows, 'p99'))}")
    print(f"avg max latency           : {safe_fmt(avg_of(rows, 'max'))}")
    print(f"\nSaved CSV to {out_csv}")

    return rows


def compare_groups(normal_rows, abnormal_rows, out_csv):
    if not normal_rows or not abnormal_rows:
        print("\n=== NORMAL vs ABNORMAL comparison ===")
        print("Comparison skipped: one of the groups is empty.")
        return

    metrics = [
        "matched",
        "true_starts",
        "true_ends",
        "avg",
        "p50",
        "p95",
        "p99",
        "max",
    ]

    metric_names = {
        "matched": "Matched requests",
        "true_starts": "True unmatched starts",
        "true_ends": "True unmatched ends",
        "avg": "Mean latency",
        "p50": "p50 latency",
        "p95": "p95 latency",
        "p99": "p99 latency",
        "max": "Max latency",
    }

    rows = []
    for key in metrics:
        normal_val = avg_of(normal_rows, key)
        abnormal_val = avg_of(abnormal_rows, key)

        if normal_val in (None, 0):
            delta = None
            pct = None
        else:
            delta = abnormal_val - normal_val
            pct = (delta / normal_val) * 100

        rows.append({
            "metric": metric_names[key],
            "normal": normal_val,
            "abnormal": abnormal_val,
            "delta": delta,
            "delta_percent": pct,
        })

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["metric", "normal", "abnormal", "delta", "delta_percent"],
        )
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "metric": r["metric"],
                "normal": "" if r["normal"] is None else f"{r['normal']:.2f}",
                "abnormal": "" if r["abnormal"] is None else f"{r['abnormal']:.2f}",
                "delta": "" if r["delta"] is None else f"{r['delta']:.2f}",
                "delta_percent": "" if r["delta_percent"] is None else f"{r['delta_percent']:.2f}",
            })

    print("\n=== NORMAL vs ABNORMAL comparison ===")
    for r in rows:
        print(
            f"{r['metric']:<24} "
            f"normal={safe_fmt(r['normal']):>10} "
            f"abnormal={safe_fmt(r['abnormal']):>10} "
            f"delta={safe_fmt(r['delta']):>10} "
            f"delta%={safe_fmt(r['delta_percent']):>8}"
        )

    print(f"\nSaved comparison CSV to {out_csv}")


if __name__ == "__main__":
    # adjust these patterns if your filenames are different
    normal_paths = glob.glob("analyzer_report_normal_*.txt")
    abnormal_paths = glob.glob("analyzer_report_abnormal_*.txt")

    normal_rows = summarize(normal_paths, "normal_latency_summary.csv", "NORMAL")
    abnormal_rows = summarize(abnormal_paths, "abnormal_latency_summary.csv", "ABNORMAL")

    compare_groups(normal_rows, abnormal_rows, "normal_vs_abnormal_comparison.csv")