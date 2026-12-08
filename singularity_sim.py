"""
Watts and Reality, Video 001: "I Simulated the Singularity in Python."

A deliberately simple, fully transparent toy model. It does NOT predict the
future. It asks one question: does a runaway "intelligence explosion" survive
contact with physics (energy, chip efficiency, construction speed)?

Model
-----
Effective AI compute (in FLOP/s):   I = A * eta * P
  P    power fed to AI computers                 [W]
  eta  hardware efficiency                       [FLOP/J]
  A    algorithmic efficiency multiplier         [dimensionless, 1 today]

Research speed (people-equivalents, 1 = today's human workforce):
  R = 1 + (I / I_crit) ** gamma
  i.e. once AI compute reaches I_crit, AI adds as much research as all humans.

Each driver improves at its historical rate, multiplied by research speed R,
and slows down as it approaches its physical ceiling (logistic in log space):
  d ln(eta)/dt = g_eta * R * (1 - ln(eta/eta0) / ln(eta_max/eta0))
  d ln(A)/dt   = g_A   * R * (1 - ln(A)        / ln(A_max))
  d ln(P)/dt   = min(g_P * R, g_P_max) * (1 - P / P_max)
Power is special: you cannot think a power plant into existence faster than
you can build it, so its growth rate is capped at g_P_max.

Scenario "Pure feedback" removes every ceiling and cap. Then d ln I/dt ~ I,
which is dI/dt ~ I^2: hyperbolic growth that reaches infinity in finite time.
That is the mathematical "singularity".

Every number below is either sourced (see SOURCES.md) or labelled ASSUMPTION.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict, replace
from pathlib import Path

import numpy as np

YEAR0 = 2026.0
SECONDS_PER_YEAR = 3.156e7

# --- Physical constants and reference points -------------------------------
K_B = 1.380649e-23                       # Boltzmann constant [J/K]
T_ROOM = 300.0                           # [K]
LANDAUER_J_PER_BIT = K_B * T_ROOM * np.log(2)   # ~2.87e-21 J per bit erased
BRAIN_FLOPS = 1e15                       # brain-equivalent compute, [FLOP/s] (Carlsmith 2020 central estimate; range 1e13-1e17)
BRAIN_WATTS = 20.0                       # [W]
HUMANS = 8.2e9
WORLD_ELECTRICITY_W = 30_000e12 / 8766   # ~30,000 TWh/yr -> average W (~3.4 TW)
SUNLIGHT_ON_EARTH_W = 1.73e17            # total solar power intercepted by Earth


@dataclass(frozen=True)
class Params:
    name: str
    # starting point (2026)
    P0: float = 50e9          # ASSUMPTION: ~50 GW of data-centre power (IEA: ~415 TWh in 2024 ~= 47 GW avg)
    eta0: float = 1.4e12      # H100-class: ~1e15 FLOP/s dense BF16 at ~700 W
    utilisation: float = 0.3  # ASSUMPTION: fraction of DC power doing useful AI FLOPs at good efficiency
    # historical improvement rates [1/yr]
    g_eta: float = np.log(2) / 2.6   # Koomey's law after 2000: efficiency doubles every ~2.6 yr
    g_A: float = np.log(2) / (8 / 12)  # algorithmic progress: compute needed halves every ~8 months (Epoch AI)
    g_P: float = 0.15                # data-centre electricity growth ~15%/yr (IEA projection to 2030)
    g_P_max: float = 0.40            # ASSUMPTION: power for AI can't grow faster than 40%/yr (build-out limit)
    # ceilings
    P_max: float = 0.10 * WORLD_ELECTRICITY_W  # ASSUMPTION: AI may use up to 10% of today's world electricity
    eta_max: float = 1e17     # ASSUMPTION: ~1,000 bit erasures per FLOP at the Landauer limit -> ~3.5e17; rounded down
    A_max: float = 1e6        # ASSUMPTION: algorithms can get at most a million times more efficient
    # feedback
    I_crit_mult: float = 100.0  # ASSUMPTION: AI equals the human research workforce at 100x today's compute
    gamma: float = 1.0
    # switches
    ceilings: bool = True

    @property
    def I0(self) -> float:
        return self.P0 * self.utilisation * self.eta0


def simulate(p: Params, years: float = 40.0, dt: float = 1 / 365, I_stop: float = 1e60):
    """Integrate in log space with RK4 on a fixed daily step."""
    I_crit = p.I_crit_mult * p.I0
    log_eta_span = np.log(p.eta_max / p.eta0)
    log_A_span = np.log(p.A_max)

    def deriv(y):
        ln_eta, ln_A, ln_P = y
        I = np.exp(ln_A) * np.exp(ln_eta) * np.exp(ln_P) * p.utilisation
        # Cap R only to keep the arithmetic finite (inf * 0 = NaN at a ceiling).
        R = min(1.0 + (I / I_crit) ** p.gamma, 1e30)
        if p.ceilings:
            d_eta = p.g_eta * R * max(0.0, 1 - (ln_eta - np.log(p.eta0)) / log_eta_span)
            d_A = p.g_A * R * max(0.0, 1 - ln_A / log_A_span)
            d_P = min(p.g_P * R, p.g_P_max) * max(0.0, 1 - np.exp(ln_P) / p.P_max)
        else:
            d_eta, d_A, d_P = p.g_eta * R, p.g_A * R, p.g_P * R
        return np.array([d_eta, d_A, d_P]), I, R

    y = np.array([np.log(p.eta0), 0.0, np.log(p.P0)])
    with np.errstate(over="ignore", invalid="ignore"):
        return _integrate(p, y, years, dt, I_stop, deriv)


def _integrate(p, y, years, dt, I_stop, deriv):
    t = 0.0
    out = []
    blowup_year = None
    while t <= years:
        d, I, R = deriv(y)
        out.append((YEAR0 + t, I, R, np.exp(y[0]), np.exp(y[1]), np.exp(y[2])))
        if I > I_stop or not np.isfinite(I):
            blowup_year = YEAR0 + t
            break
        k1 = d
        k2 = deriv(y + dt / 2 * k1)[0]
        k3 = deriv(y + dt / 2 * k2)[0]
        k4 = deriv(y + dt * k3)[0]
        y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if p.ceilings:
            # A driver cannot step past its physical ceiling, however fast research gets.
            y[0] = min(y[0], np.log(p.eta_max))
            y[1] = min(y[1], np.log(p.A_max))
            y[2] = min(y[2], np.log(p.P_max))
        t += dt
    arr = np.array(out)
    return {
        "year": arr[:, 0], "I": arr[:, 1], "R": arr[:, 2],
        "eta": arr[:, 3], "A": arr[:, 4], "P": arr[:, 5],
        "blowup_year": blowup_year,
    }


def first_year(res, mask):
    idx = np.argmax(mask)
    return float(res["year"][idx]) if mask.any() else None


def summarise(p: Params, res) -> dict:
    I = res["I"]
    humanity = HUMANS * BRAIN_FLOPS
    final = I[-1]
    # plateau: first year where I is within 1% of its final value (only meaningful with ceilings)
    plateau = first_year(res, I >= 0.99 * final) if p.ceilings else None
    return {
        "scenario": p.name,
        "I_2026_flops": float(I[0]),
        "I_2026_brains": float(I[0] / BRAIN_FLOPS),
        "blowup_year": res["blowup_year"],
        "year_exceeds_all_humans": first_year(res, I >= humanity),
        "year_research_doubles": first_year(res, res["R"] >= 2),
        "final_year": float(res["year"][-1]),
        "final_I_flops": float(final),
        "final_I_over_humanity": float(final / humanity),
        "plateau_year": plateau,
        "final_power_GW": float(res["P"][-1] / 1e9),
        "final_eta": float(res["eta"][-1]),
        "final_A": float(res["A"][-1]),
    }


SCENARIOS = {
    "pure_feedback": Params(name="Pure feedback (no physics)", ceilings=False),
    "no_feedback": Params(name="No feedback (history continues)", I_crit_mult=1e300),
    "physics": Params(name="Feedback + physics"),
    "physics_big_grid": Params(name="Feedback + physics, AI gets 100% of today's grid",
                               P_max=WORLD_ELECTRICITY_W),
    "physics_slow_build": Params(name="Feedback + physics, slow build-out (20%/yr max)",
                                 g_P_max=0.20),
}


def ceilings_table() -> dict:
    """Upper bounds that don't depend on the dynamics."""
    landauer_bits_per_J = 1 / LANDAUER_J_PER_BIT
    return {
        "landauer_J_per_bit": LANDAUER_J_PER_BIT,
        "landauer_bits_per_J": landauer_bits_per_J,
        "today_flop_per_J": 1.4e12,
        "brain_flop_per_J": BRAIN_FLOPS / BRAIN_WATTS,
        "world_electricity_TW": WORLD_ELECTRICITY_W / 1e12,
        "sunlight_on_earth_TW": SUNLIGHT_ON_EARTH_W / 1e12,
        "bit_ops_per_s_all_world_electricity_at_landauer": WORLD_ELECTRICITY_W * landauer_bits_per_J,
        "bit_ops_per_s_all_sunlight_at_landauer": SUNLIGHT_ON_EARTH_W * landauer_bits_per_J,
        "humanity_brain_flops": HUMANS * BRAIN_FLOPS,
    }


def main(outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    results, summaries = {}, {}
    for key, p in SCENARIOS.items():
        res = simulate(p, years=40 if p.ceilings or key == "no_feedback" else 40)
        results[key] = res
        summaries[key] = summarise(p, res)
    # Sensitivity: when does pure feedback blow up as I_crit varies?
    sens = {}
    for mult in [10, 30, 100, 300, 1000, 10000]:
        p = replace(SCENARIOS["pure_feedback"], I_crit_mult=mult)
        sens[str(mult)] = simulate(p, years=80)["blowup_year"]
    data = {
        "params": {k: {kk: (vv if not isinstance(vv, float) else float(vv)) for kk, vv in asdict(v).items()}
                   for k, v in SCENARIOS.items()},
        "summaries": summaries,
        "blowup_year_vs_I_crit_mult": sens,
        "ceilings": ceilings_table(),
    }
    (outdir / "results.json").write_text(json.dumps(data, indent=2, default=float))
    np.savez_compressed(outdir / "trajectories.npz",
                        **{f"{k}_{f}": np.asarray(v[f]) for k, v in results.items()
                           for f in ("year", "I", "R", "eta", "A", "P")})
    return data, results


if __name__ == "__main__":
    import sys
    data, _ = main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "out")
    print(json.dumps(data["summaries"], indent=2, default=float))
    print(json.dumps(data["blowup_year_vs_I_crit_mult"], indent=2))
    print(json.dumps(data["ceilings"], indent=2, default=float))
