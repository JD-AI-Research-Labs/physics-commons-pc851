"""Independent time-domain audit of the main pulse using adaptive DOP853."""
import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp


def main():
    base = Path(__file__).resolve().parent
    r = np.r_[1.0, json.loads((base / "submission.json").read_text())["radii"]]
    mass = r**3
    stiffness = np.r_[np.sqrt(r[:-1]*r[1:] / (r[:-1]+r[1:])), 2*np.sqrt(r[-1])]
    n = len(r)
    initial = np.zeros(2*n)
    initial[n] = 1.0

    def derivative(_, state):
        x, v = state[:n], state[n:]
        compression = np.r_[x[:-1]-x[1:], x[-1]]
        forces = stiffness*np.maximum(compression, 0)**1.5
        return np.r_[v, (np.r_[0.0, forces[:-1]]-forces)/mass]

    def wall_turn(_, state):
        return state[-1]

    wall_turn.direction = -1
    sol = solve_ivp(derivative, (0.0, 80.0), initial, method="DOP853", events=wall_turn,
                    rtol=2e-10, atol=1e-12, max_step=0.025)
    if not sol.success:
        raise RuntimeError(sol.message)
    # Extremal force during a compressed contact occurs at zero wall-bead velocity.
    force_ref = 2*(5/8)**0.6
    peaks = stiffness[-1]*np.maximum(sol.y_events[0][:, n-1], 0)**1.5/force_ref
    i = int(np.argmax(peaks))
    result = {"method": "DOP853", "horizon": 80, "max_step": 0.025,
              "J": float(peaks[i]), "t_peak": float(sol.t_events[0][i])}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
