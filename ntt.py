"""Kyber NTT implementation with simple fault detection.

Based on the official Kyber reference constants and NTT structure.
"""
from __future__ import annotations

from typing import Callable, List, Tuple, Optional

KYBER_Q = 3329
KYBER_N = 256
QINV = -3327  # q^-1 mod 2^16
MONT = -1044  # 2^16 mod q

# Zetas copied from Kyber reference implementation (ref/ntt.c)
ZETAS = [
    -1044, -758, -359, -1517, 1493, 1422, 287, 202,
    -171, 622, 1577, 182, 962, -1202, -1474, 1468,
    573, -1325, 264, 383, -829, 1458, -1602, -130,
    -681, 1017, 732, 608, -1542, 411, -205, -1571,
    1223, 652, -552, 1015, -1293, 1491, -282, -1544,
    516, -8, -320, -666, -1618, -1162, 126, 1469,
    -853, -90, -271, 830, 107, -1421, -247, -951,
    -398, 961, -1508, -725, 448, -1065, 677, -1275,
    -1103, 430, 555, 843, -1251, 871, 1550, 105,
    422, 587, 177, -235, -291, -460, 1574, 1653,
    -246, 778, 1159, -147, -777, 1483, -602, 1119,
    -1590, 644, -872, 349, 418, 329, -156, -75,
    817, 1097, 603, 610, 1322, -1285, -1465, 384,
    -1215, -136, 1218, -1335, -874, 220, -1187, -1659,
    -1185, -1530, -1278, 794, -1510, -854, -870, 478,
    -108, -308, 996, 991, 958, -1460, 1522, 1628,
]


def montgomery_reduce(a: int) -> int:
    """Montgomery reduction: returns a * R^-1 mod q."""
    u = (a * QINV) & 0xFFFF
    if u & 0x8000:
        u -= 0x10000
    t = u * KYBER_Q
    t = a - t
    t >>= 16
    return t


def barrett_reduce(a: int) -> int:
    """Barrett reduction: returns a mod q (centered around 0)."""
    v = ((1 << 26) + KYBER_Q // 2) // KYBER_Q
    t = (v * a + (1 << 25)) >> 26
    t *= KYBER_Q
    return a - t


def fqmul(a: int, b: int) -> int:
    """Montgomery multiplication in Z_q."""
    return montgomery_reduce(a * b)


def _check_poly(poly: List[int]) -> None:
    if len(poly) != KYBER_N:
        raise ValueError(f"poly must have length {KYBER_N}")


def ntt_forward(poly: List[int]) -> List[int]:
    """Forward NTT (in-place style, returns new list)."""
    _check_poly(poly)
    r = list(poly)
    k = 1
    length = 128
    while length >= 2:
        for start in range(0, KYBER_N, 2 * length):
            zeta = ZETAS[k]
            k += 1
            for j in range(start, start + length):
                t = fqmul(zeta, r[j + length])
                r[j + length] = r[j] - t
                r[j] = r[j] + t
        length //= 2
    return r


def ntt_inverse(poly: List[int]) -> List[int]:
    """Inverse NTT (returns new list)."""
    _check_poly(poly)
    r = list(poly)
    k = 127
    length = 2
    while length <= 128:
        for start in range(0, KYBER_N, 2 * length):
            zeta = ZETAS[k]
            k -= 1
            for j in range(start, start + length):
                t = r[j]
                r[j] = barrett_reduce(t + r[j + length])
                r[j + length] = r[j + length] - t
                r[j + length] = fqmul(zeta, r[j + length])
        length *= 2
    f = 1441  # mont^2 / 128
    for j in range(KYBER_N):
        r[j] = fqmul(r[j], f)
    return r


def from_montgomery(x: int) -> int:
    """Convert Montgomery representation to standard representation."""
    return montgomery_reduce(x)


def ntt_inverse_normal(poly: List[int]) -> List[int]:
    """Inverse NTT with output in standard (non-Montgomery) domain."""
    r = ntt_inverse(poly)
    return [from_montgomery(x) for x in r]


def checksum(poly: List[int]) -> int:
    """Checksum modulo q for fault detection."""
    return sum(x % KYBER_Q for x in poly) % KYBER_Q


def detect_fault(
    poly: List[int],
    ntt_function: Callable[[List[int]], List[int]],
    fault_fn: Optional[Callable[[List[int]], List[int]]] = None,
) -> Tuple[List[int], bool]:
    """Detect faults using checksum + recomputation.

    Returns (output, detected).
    """
    _check_poly(poly)
    out1 = ntt_function(poly)
    if fault_fn is not None:
        out1 = fault_fn(list(out1))
    c1 = checksum(out1)

    out2 = ntt_function(poly)
    c2 = checksum(out2)

    detected = c1 != c2
    return out1, detected
