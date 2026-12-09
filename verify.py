"""Verify stored diagnostics. Optionally rerun the hash-pinned upstream checker."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CHECKER_SHA256 = "a272f5fdebd3012e335daba9cfa833408f36a78a057580ef3003afb0f7945db2"


def verify(v, design, independent):
    r = design["radii"]
    assert len(r) == 19 and all(0.135 <= x <= 1 for x in r)
    assert sum(r) <= 7.88 and abs(sum(r)-v["sum_r"]) < 1e-12
    assert design["instance"] == v["instance"] == "P1-19"
    assert v["valid"] is True and v["improves_record"] is True
    assert v["record_J"] == 0.069905 and v["record_J"] - v["J"] >= 1e-4
    assert abs(v["J"] - design["claimed_J"]) < 1e-5
    c, f = (v["runs"][k] for k in ("h=0.01", "h=0.005"))
    assert c["J"] == v["J_h"] and f["J"] == v["J_h2"]
    assert abs(c["J"]-f["J"]) < 1e-5
    assert math.isclose((4*f["J"]-c["J"])/3, v["J"], abs_tol=1e-14)
    for run in (c, f):
        assert run["max_final_overlap"] <= 0 and run["max_final_approach_speed"] <= 0
        assert run["energy_error"] < 1e-6 and run["wall_episodes"] == 1
        assert run["t_last_wall"] < independent["horizon"] < run["t_end"]
    assert abs(independent["J"]-v["J"]) < 1e-7
    assert abs(independent["t_peak"]-v["t_peak"]) < 0.002


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checker", type=Path)
    args = parser.parse_args()
    design = json.loads((BASE/"submission.json").read_text())
    independent = json.loads((BASE/"independent_result.json").read_text())
    saved = json.loads((BASE/"verdict.json").read_text())
    verify(saved, design, independent)
    if args.checker:
        checker = args.checker.resolve()
        if hashlib.sha256(checker.read_bytes()).hexdigest() != CHECKER_SHA256:
            raise ValueError("Checker file differs from the pinned upstream code.")
        v = json.loads(subprocess.check_output([sys.executable, "-I", str(checker),
                                                str(BASE/"submission.json")]))
        verify(v, design, independent)
        assert abs(v["J"]-saved["J"]) < 1e-8
    print(f"19 feasible radii; sum {sum(design['radii']):.8f}")
    print(f"Official whole-event J {saved['J']:.12f}; required J <= 0.069805")
    print(f"Improvement over unrounded baseline {0.06990465993143806-saved['J']:.12f}")
    print(f"Independent first-pulse J {independent['J']:.12f}; end of audit window t=80")


if __name__ == "__main__":
    main()
