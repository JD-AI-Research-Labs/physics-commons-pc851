"""Fit the top of the force trace by successive, box-constrained linear programs."""
import argparse
import ctypes
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("initial", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--iterations", type=int, default=65)
    args = parser.parse_args()
    lib = ctypes.CDLL(str(args.library.resolve()))
    vector = np.ctypeslib.ndpointer(dtype=np.float64, ndim=1, flags="C_CONTIGUOUS")
    lib.screen.argtypes = [vector, ctypes.c_double, ctypes.c_int, ctypes.c_int, vector]
    lib.screen.restype = None

    def trace(r):
        peaks = np.zeros(150)
        lib.screen(r, 0.003, 150, len(peaks), peaks)
        return peaks

    initial = json.loads(args.initial.read_text())
    radii = initial.get("radii") if isinstance(initial, dict) else None
    # The native routine reads exactly 19 doubles. Check before crossing the ABI.
    if (not isinstance(radii, list) or len(radii) != 19
            or not all(type(x) in (int, float) and 0.135 <= x <= 1 for x in radii)
            or sum(radii) > 7.88 + 1e-12):
        parser.error("P1-19 requires 19 radii in [0.135, 1] with sum at most 7.88")
    r = np.array(radii, dtype=float)
    trust = 0.018
    for iteration in range(args.iterations):
        peaks = trace(r)
        score = max(peaks)
        jacobian = np.zeros((len(peaks), len(r)))
        for i in range(len(r)):
            trial = r.copy()
            delta = -0.00001 if r[i] > 0.99999 else 0.00001
            trial[i] += delta
            jacobian[:, i] = (trace(trial) - peaks) / delta
        # Bound the radius changes. The epigraph variable bounds every time bin.
        constraints = np.column_stack((jacobian, -np.ones(len(peaks))))
        constraints = np.vstack((constraints, [*np.ones(len(r)), 0.0]))
        bounds = [(max(0.135-x, -trust), min(1-x, trust)) for x in r]
        lp = linprog([*np.zeros(len(r)), 1.0], A_ub=constraints,
                     b_ub=np.r_[-peaks, 7.88-r.sum()], bounds=bounds+[(0, None)],
                     method="highs")
        if not lp.success:
            raise RuntimeError(lp.message)
        for scale in (1, 0.5, 0.25, 0.125, 0.0625):
            candidate = np.clip(r + scale * lp.x[:-1], 0.135, 1)
            new_score = max(trace(candidate))
            if new_score < score - 1e-10:
                r = candidate
                print(f"{iteration:3} {new_score:.10f} trust {trust:.6g} scale {scale}", flush=True)
                args.output.write_text(json.dumps({"instance": "P1-19", "radii": r.tolist()},
                                                   indent=2) + "\n")
                trust = min(0.035, trust * (1.3 if scale >= 0.5 else 0.65))
                break
        else:
            trust *= 0.4
        if trust < 2e-6:
            break


if __name__ == "__main__":
    main()
