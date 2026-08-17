"""Small, deterministic inferential summaries using only the standard library."""
from __future__ import annotations

from random import Random
from statistics import mean
from dataclasses import replace

from .simulation import ExperimentConfig, Variant, evaluate_variant


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    return ordered[round((len(ordered) - 1) * p)]


def bootstrap_mean_ci(values: list[float], draws: int = 2000, seed: int = 20260817) -> tuple[float, float]:
    """Deterministic percentile 95% CI for the mean; no distributional claim."""
    rng = Random(seed)
    n = len(values)
    samples = [mean([values[rng.randrange(n)] for _ in range(n)]) for _ in range(draws)]
    return percentile(samples, 0.025), percentile(samples, 0.975)


def paired_comparison(config: ExperimentConfig, left: Variant, right: Variant, metric: str = "accuracy") -> dict[str, float]:
    """Paired seed-level difference: left minus right, plus bootstrap CI."""
    diffs = [evaluate_variant(config, left, seed)[metric] - evaluate_variant(config, right, seed)[metric]
             for seed in config.seeds]
    lo, hi = bootstrap_mean_ci(diffs)
    return {"mean_difference": mean(diffs), "ci_low": lo, "ci_high": hi, "n": float(len(diffs))}


def sensitivity_conditions(config: ExperimentConfig) -> dict[str, ExperimentConfig]:
    """Predefined severity blocks, evaluated on the same seeds and mechanisms."""
    return {
        "Low pressure": replace(config, untrusted_noise_rate=.10, contradiction_rate=.10, memory_capacity=30),
        "Medium pressure": config,
        "High pressure": replace(config, untrusted_noise_rate=.50, contradiction_rate=.55, memory_capacity=8),
    }
