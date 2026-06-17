import pandas as pd
import matplotlib.pyplot as plt


READ_CSV = "read_latency_summary.csv"
WRITE_CSV = "write_latency_summary.csv"
OUTPUT_PNG = "latency_summary_table.png"


def load_and_summarize(path: str, workload_name: str) -> dict:
    df = pd.read_csv(path)

    runs = len(df)

    avg_matched = df["matched"].mean()
    avg_true_unmatched = (df["true_starts"] + df["true_ends"]).mean()
    avg_mean = df["avg"].mean()
    avg_p50 = df["p50"].mean()
    avg_p95 = df["p95"].mean()
    avg_p99 = df["p99"].mean()
    avg_max = df["max"].mean()

    return {
        "Workload": workload_name,
        "Runs": f"{runs}",
        "Matched run": f"{avg_matched:.0f}",
        "True unmatched": f"{avg_true_unmatched:.0f}",
        "Mean": f"{avg_mean:.2f}",
        "p50": f"{avg_p50:.2f}",
        "p95": f"{avg_p95:.2f}",
        "p99": f"{avg_p99:.2f}",
        "Max": f"{avg_max:.2f}",
    }


def make_table_image(rows: list[dict], output_path: str) -> None:
    df = pd.DataFrame(rows)

    fig, ax = plt.subplots(figsize=(14, 2.8))
    ax.axis("off")

    table = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        cellLoc="center",
        loc="center",
    )

    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1.2, 2.0)

    # Style header and borders
    for (row, col), cell in table.get_celld().items():
        cell.set_linewidth(1.0)
        if row == 0:
            cell.set_text_props(weight="bold")
        else:
            cell.set_text_props(weight="normal")

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close()


def main():
    read_row = load_and_summarize(READ_CSV, "Read 64-block")
    write_row = load_and_summarize(WRITE_CSV, "Write 64-block")

    rows = [read_row, write_row]
    make_table_image(rows, OUTPUT_PNG)

    print("Saved:", OUTPUT_PNG)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()