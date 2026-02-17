from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path
from typing import List

from ntt import KYBER_N, KYBER_Q, ntt_forward, detect_fault


def random_poly(rng: random.Random) -> List[int]:
    return [rng.randrange(KYBER_Q) for _ in range(KYBER_N)]


def flip_single_bit(value: int, bit: int) -> int:
    u = value & 0xFFFF
    u ^= 1 << bit
    if u & 0x8000:
        return u - 0x10000
    return u


def make_fault_fn(rng: random.Random):
    def fault_fn(poly: List[int]) -> List[int]:
        idx = rng.randrange(KYBER_N)
        bit = rng.randrange(16)
        poly[idx] = flip_single_bit(poly[idx], bit)
        return poly

    return fault_fn


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate single-bit faults in NTT output.")
    parser.add_argument("--trials", type=int, default=500, help="Number of trials")
    parser.add_argument("--seed", type=int, default=1337, help="RNG seed")
    parser.add_argument("--out", type=Path, default=Path("results/fault_injection.csv"))
    args = parser.parse_args()

    rng = random.Random(args.seed)
    fault_fn = make_fault_fn(rng)

    detected = 0
    injected_faults = 0
    for _ in range(args.trials):
        poly = random_poly(rng)
        clean = ntt_forward(poly)
        faulty = fault_fn(list(clean))
        if faulty != clean:
            injected_faults += 1

        _, is_detected = detect_fault(poly, ntt_forward, fault_fn=fault_fn)
        if is_detected:
            detected += 1

    detection_rate = detected / args.trials if args.trials else 0.0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["trials", "injected_faults", "baseline_detected", "checksum_detected", "detection_rate"]
        )
        writer.writerow([args.trials, injected_faults, 0, detected, f"{detection_rate:.6f}"])

    print(f"Trials: {args.trials}")
    print(f"Injected faults: {injected_faults}")
    print(f"Baseline detected: 0")
    print(f"Checksum detected: {detected}")
    print(f"Detection rate: {detection_rate:.4f}")


if __name__ == "__main__":
    main()
