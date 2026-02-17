from __future__ import annotations

import json
from pathlib import Path
from typing import List

from ntt import KYBER_N, KYBER_Q, ntt_forward, ntt_inverse


def mod_q(poly: List[int]) -> List[int]:
    return [x % KYBER_Q for x in poly]


def main() -> None:
    vectors = []

    zero = [0] * KYBER_N
    seq = list(range(KYBER_N))
    rnd = [(i * 17 + 93) % KYBER_Q for i in range(KYBER_N)]

    for name, poly in [
        ("zero", zero),
        ("sequential", seq),
        ("linear", rnd),
    ]:
        fwd = ntt_forward(poly)
        inv = ntt_inverse(fwd)
        vectors.append(
            {
                "name": name,
                "input": poly,
                "forward": fwd,
                "inverse": inv,
                "input_mod_q": mod_q(poly),
            }
        )

    out_json = Path("tests/test_vectors.json")
    out_json.write_text(json.dumps(vectors, indent=2))

    # C header for vectors
    header_lines = [
        "#ifndef KYBER_TEST_VECTORS_H",
        "#define KYBER_TEST_VECTORS_H",
        "#include <stdint.h>",
        f"#define TV_N {KYBER_N}",
        f"#define TV_Q {KYBER_Q}",
    ]

    header_lines.append("typedef struct { const char *name; int16_t input[TV_N]; int16_t forward[TV_N]; int16_t inverse[TV_N]; } tv_t;\n")

    for idx, v in enumerate(vectors):
        header_lines.append(f"static const tv_t tv_{idx} = {{\n    \"{v['name']}\",\n    {{ {', '.join(str(x) for x in v['input'])} }},\n    {{ {', '.join(str(x) for x in v['forward'])} }},\n    {{ {', '.join(str(x) for x in v['inverse'])} }}\n}};\n")

    header_lines.append(f"#define TV_COUNT {len(vectors)}")
    header_lines.append("static const tv_t* tv_all[TV_COUNT] = { " + ", ".join(f"&tv_{i}" for i in range(len(vectors))) + " };")
    header_lines.append("#endif")

    out_h = Path("tests/test_vectors.h")
    out_h.write_text("\n".join(header_lines))


if __name__ == "__main__":
    main()
