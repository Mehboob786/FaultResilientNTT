from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_csv(path: Path):
    rows = []
    with path.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def plot_overhead(rows, title: str, out_path: Path):
    baseline = None
    detected = None
    for row in rows:
        if row["mode"] == "baseline":
            baseline = float(row["seconds_per_call"])
        elif row["mode"] == "checksum_recompute":
            detected = float(row["seconds_per_call"])

    if baseline is None or detected is None:
        raise ValueError("missing baseline or checksum_recompute")

    overhead = (detected / baseline - 1.0) * 100.0

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(["baseline", "checksum+recompute"], [baseline, detected], color=["#4C78A8", "#F58518"])
    ax.set_ylabel("Seconds per call")
    ax.set_title(title)
    ax.text(1, detected, f"overhead: {overhead:.1f}%", ha="center", va="bottom")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    results_dir = Path("results")
    py_rows = load_csv(results_dir / "bench_python.csv")
    plot_overhead(py_rows, "Python NTT Overhead", results_dir / "python_overhead.png")

    c_rows = load_csv(results_dir / "bench_c.csv")
    plot_overhead(c_rows, "C NTT Overhead", results_dir / "c_overhead.png")


if __name__ == "__main__":
    main()
