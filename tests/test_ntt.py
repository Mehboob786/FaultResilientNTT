import json
from pathlib import Path

from ntt import KYBER_Q, ntt_forward, ntt_inverse, ntt_inverse_normal


def load_vectors():
    data = json.loads(Path("tests/test_vectors.json").read_text())
    return data


def test_forward_matches_vectors():
    for v in load_vectors():
        out = ntt_forward(v["input"])
        assert out == v["forward"], f"forward mismatch for {v['name']}"


def test_inverse_matches_vectors():
    for v in load_vectors():
        out = ntt_inverse(v["forward"])
        assert out == v["inverse"], f"inverse mismatch for {v['name']}"


def test_round_trip_mod_q():
    for v in load_vectors():
        out = ntt_inverse_normal(ntt_forward(v["input"]))
        out_mod = [x % KYBER_Q for x in out]
        assert out_mod == v["input_mod_q"], f"round-trip mismatch for {v['name']}"
