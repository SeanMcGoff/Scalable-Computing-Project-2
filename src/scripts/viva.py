"""Claude used for QoL tooling around project"""

import copy
import json
import sys

from scripts.paths import GRADER_DIR, STUDENT_DIR

ATTEMPT_RATE_SCALE = 1.5


def scale_attempt_rates(params, factor):
    """Return a copy of params with every variant link's attempt_rate multiplied."""
    p = copy.deepcopy(params)
    for link in p["topology"]["links"]:
        link["attempt_rate"] *= factor
    return p


def run_seeds(params, seeds):
    """Run the variant scenario over the seeds, printing per-seed results."""
    from policy import make_policy
    from simulator import run_variant_scenario

    exp = params["experiment"]
    slo = params["slo"]
    sim_time_ms = params["grading"]["sim_time_ms"]
    seeds = seeds[: exp["seeds_per_point"]]

    print(
        f"{'seed':>6}  {'rate':>10}  {'fidelity':>8}  {'p95_ms':>8}  {'pairs/del':>9}  slo"
    )
    for seed in seeds:
        r = run_variant_scenario(params, sim_time_ms, seed, make_policy(params))
        ok = (
            r["rate"] >= slo["min_rate"]
            and r["mean_fidelity"] >= slo["min_fidelity"]
            and r["p95_latency_ms"] <= slo["max_p95_latency_ms"]
        )
        print(
            f"{seed:>6}  {r['rate']:>10.4f}  {r['mean_fidelity']:>8.4f}  "
            f"{r['p95_latency_ms']:>8.4f}  {r['pairs_consumed_per_delivery']:>9.4f}  "
            f"{'PASS' if ok else 'FAIL'}"
        )


def main() -> None:
    sys.path[:0] = [str(STUDENT_DIR), str(GRADER_DIR)]

    params = json.loads((GRADER_DIR / "variant_params.json").read_text())
    seeds = params["experiment"]["seeds"]
    scale = float(sys.argv[1]) if len(sys.argv) > 1 else ATTEMPT_RATE_SCALE

    print(f"SLO: {params['slo']}")
    print(f"seeds: {seeds}\n")

    configs = {
        "normal": params,
        f"attempt_rate x{scale}": scale_attempt_rates(params, scale),
    }
    for name, p in configs.items():
        rates = [link["attempt_rate"] for link in p["topology"]["links"]]
        print(
            f"== {name} (t2_ms {p['physics']['t2_ms']}, "
            f"link attempt rates: {[round(r, 4) for r in rates]})"
        )
        run_seeds(p, seeds)
        print()
