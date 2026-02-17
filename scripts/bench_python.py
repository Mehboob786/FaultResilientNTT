from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path
from typing import List

from ntt import KYBER_N, KYBER_Q, ntt_forward, detect_fault


def make_poly(seed: int) -> List[int]:
    # simple deterministic generator
    return [((i * 37 + seed * 17) % KYBER_Q) for i in range(KYBER_N)]


def bench(fn, iterations: int) -> float:
    t0 = time.perf_counter()
    for i in range(iterations):
        poly = make_poly(i)
        fn(poly)
    t1 = time.perf_counter()
    return (t1 - t0) / iterations


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Python NTT implementations.")
    parser.add_argument("--iterations", type=int, default=2000)
    parser.add_argument("--out", type=Path, default=Path("results/bench_python.csv"))
    args = parser.parse_args()

    baseline = bench(ntt_forward, args.iterations)
    detected = bench(lambda p: detect_fault(p, ntt_forward)[0], args.iterations)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["impl", "mode", "iterations", "seconds_per_call"])
        writer.writerow(["python", "baseline", args.iterations, f"{baseline:.9f}"])
        writer.writerow(["python", "checksum_recompute", args.iterations, f"{detected:.9f}"])

    print("impl,mode,iterations,seconds_per_call")
    print(f"python,baseline,{args.iterations},{baseline:.9f}")
    print(f"python,checksum_recompute,{args.iterations},{detected:.9f}")


if __name__ == "__main__":
    main()
