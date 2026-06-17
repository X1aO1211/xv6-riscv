import re
import csv
import math
import sys
from collections import deque, Counter

LOG_FILE = sys.argv[1] if len(sys.argv) > 1 else "dmamon.log"
OUTPUT_CSV = "analyzer_results.csv"
OUTPUT_REPORT = "analyzer_report.txt"

START_TYPES = {"ISSUE"}
END_TYPES = {"COMPLETE", "DONE", "INTR", "FINISH"}
KNOWN_DIRS = {"READS_MEM", "WRITES_MEM", "READ", "WRITE"}
KNOWN_LENS = {512, 1024, 2048, 4096}

BURST_WINDOW_TICKS = 20000
BURST_THRESHOLD = 20
WORKLOAD_NAME = "iogen"

line_pattern = re.compile(
    r"^(?:DMAMON\s+)?"
    r"seq=(?P<seq>\d+)\s+"
    r"ts=(?P<ts>\d+)\s+"
    r"pid=(?P<pid>\d+)\s+"
    r"name=(?P<name>\S*)\s+"
    r"type=(?P<type>\S+)\s+"
    r"dir=(?P<dir>\S+)\s+"
    r"blk=(?P<blk>-?\d+)\s+"
    r"len=(?P<len>\d+)\s+"
    r"addr=(?P<addr>0x[0-9A-Fa-f]+)\s*$"
)

def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    if len(values) == 1:
        return float(values[0])
    k = (len(values) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(values[int(k)])
    d0 = values[f] * (c - k)
    d1 = values[c] * (k - f)
    return float(d0 + d1)

def parse_line(line, lineno):
    m = line_pattern.match(line.strip())
    if not m:
        return None
    data = m.groupdict()
    data["seq"] = int(data["seq"])
    data["ts"] = int(data["ts"])
    data["pid"] = int(data["pid"])
    data["blk"] = int(data["blk"])
    data["len"] = int(data["len"])
    data["_lineno"] = lineno
    data["_raw"] = line.rstrip("\n")
    return data

def classify_event(event_type):
    t = event_type.upper()
    if t in START_TYPES:
        return "start"
    if t in END_TYPES:
        return "end"
    return None

def main():
    starts = {}
    completions = []
    unparsed_lines = []
    unmatched_end_events = []
    duplicate_issue_warnings = []
    metadata_warnings = []
    latency_integrity_warnings = []
    event_type_counter = Counter()
    issue_timestamps = deque()
    burst_warnings = []

    target_pid = None

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for lineno, raw_line in enumerate(f, start=1):
            raw_line = raw_line.strip()
            if not raw_line:
                continue

            event = parse_line(raw_line, lineno)
            if event is None:
                unparsed_lines.append((lineno, raw_line))
                continue

            event_type_counter[event["type"]] += 1
            kind = classify_event(event["type"])
            if kind is None:
                continue

            seq = event["seq"]
            ts = event["ts"]

            if kind == "start":
                # only track starts belonging to the target workload instance
                if event["name"] != WORKLOAD_NAME:
                    continue

                if target_pid is None:
                    target_pid = event["pid"]

                if event["pid"] != target_pid:
                    continue

                issue_timestamps.append(ts)
                while issue_timestamps and (ts - issue_timestamps[0] > BURST_WINDOW_TICKS):
                    issue_timestamps.popleft()

                if len(issue_timestamps) > BURST_THRESHOLD:
                    burst_warnings.append(
                        f"[WARN] burst detected near ts={ts}: "
                        f"{len(issue_timestamps)} ISSUE events within {BURST_WINDOW_TICKS} ticks"
                    )

                if seq in starts:
                    prev = starts[seq]
                    duplicate_issue_warnings.append(
                        "[PAIRING_WARN] duplicate ISSUE detected\n"
                        f"  previous: line {prev['_lineno']}: {prev['_raw']}\n"
                        f"  current : line {event['_lineno']}: {event['_raw']}"
                    )
                    continue

                starts[seq] = event

                if event["dir"] not in KNOWN_DIRS:
                    metadata_warnings.append(f"[META_WARN] seq={seq} unusual dir={event['dir']}")
                if event["len"] not in KNOWN_LENS:
                    metadata_warnings.append(f"[META_WARN] seq={seq} unusual len={event['len']}")
                if event["blk"] < 0:
                    metadata_warnings.append(f"[META_WARN] seq={seq} invalid blk={event['blk']}")

            elif kind == "end":
                # completion can lose name/pid identity; pair only by seq
                if seq not in starts:
                    continue

                start_event = starts.pop(seq)
                latency = ts - start_event["ts"]

                if latency < 0:
                    latency_integrity_warnings.append(
                        f"[PAIRING_WARN] seq={seq} negative latency: "
                        f"start={start_event['ts']} end={ts}"
                    )

                completions.append(
                    {
                        "seq": seq,
                        "pid": start_event["pid"],
                        "name": start_event["name"],
                        "dir": start_event["dir"],
                        "blk": start_event["blk"],
                        "len": start_event["len"],
                        "addr": start_event["addr"],
                        "start_ts": start_event["ts"],
                        "end_ts": ts,
                        "latency": latency,
                        "end_type": event["type"],
                    }
                )

    unmatched_starts = list(starts.values())
    latencies = [x["latency"] for x in completions if x["latency"] >= 0]

    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p50 = percentile(latencies, 50)
        p95 = percentile(latencies, 95)
        p99 = percentile(latencies, 99)
    else:
        avg_latency = min_latency = max_latency = p50 = p95 = p99 = None

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "seq","pid","name","dir","blk","len","addr",
            "start_ts","end_ts","latency","end_type"
        ])
        for item in completions:
            writer.writerow([
                item["seq"], item["pid"], item["name"], item["dir"],
                item["blk"], item["len"], item["addr"],
                item["start_ts"], item["end_ts"], item["latency"], item["end_type"]
            ])

    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write("=== DMA Broker Analyzer Report ===\n")
        f.write(f"Input log file            : {LOG_FILE}\n")
        f.write(f"Matched requests          : {len(completions)}\n")
        f.write(f"True unmatched starts     : {len(unmatched_starts)}\n")
        f.write(f"True unmatched ends       : {len(unmatched_end_events)}\n")
        f.write(f"Unparsed lines            : {len(unparsed_lines)}\n\n")

        if latencies:
            f.write("=== Latency Summary ===\n")
            f.write(f"Min latency               : {min_latency}\n")
            f.write(f"Average latency           : {avg_latency:.2f}\n")
            f.write(f"p50 latency               : {p50:.2f}\n")
            f.write(f"p95 latency               : {p95:.2f}\n")
            f.write(f"p99 latency               : {p99:.2f}\n")
            f.write(f"Max latency               : {max_latency}\n\n")

        f.write("=== Event Types Seen ===\n")
        for k, v in sorted(event_type_counter.items()):
            f.write(f"{k}: {v}\n")
        f.write("\n")

        if duplicate_issue_warnings:
            f.write("=== Duplicate ISSUE Diagnostics ===\n")
            for line in duplicate_issue_warnings:
                f.write(line + "\n")
            f.write("\n")

        if metadata_warnings:
            f.write("=== Metadata Warnings ===\n")
            for line in metadata_warnings:
                f.write(line + "\n")
            f.write("\n")

        if latency_integrity_warnings:
            f.write("=== Latency Integrity Warnings ===\n")
            for line in latency_integrity_warnings:
                f.write(line + "\n")
            f.write("\n")

        if unparsed_lines:
            f.write("=== Sample Unparsed Lines ===\n")
            for lineno, line in unparsed_lines[:10]:
                f.write(f"line {lineno}: {line}\n")

    print("=== DMA Broker Analyzer ===")
    print(f"Input file              : {LOG_FILE}")
    print(f"Matched requests        : {len(completions)}")
    print(f"True unmatched starts   : {len(unmatched_starts)}")
    print(f"True unmatched ends     : {len(unmatched_end_events)}")
    print(f"Unparsed lines          : {len(unparsed_lines)}")
    print(f"Duplicate ISSUE warnings: {len(duplicate_issue_warnings)}")
    if latencies:
        print("\n=== Latency Summary ===")
        print(f"Min latency            : {min_latency}")
        print(f"Average latency        : {avg_latency:.2f}")
        print(f"p50 latency            : {p50:.2f}")
        print(f"p95 latency            : {p95:.2f}")
        print(f"p99 latency            : {p99:.2f}")
        print(f"Max latency            : {max_latency}")

if __name__ == "__main__":
    main()