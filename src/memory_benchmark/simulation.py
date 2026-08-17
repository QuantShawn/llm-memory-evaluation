"""Seeded factorial simulation for testing generic memory-management tradeoffs.

The simulation creates a small evolving world with scoped facts. Observations may
be authoritative updates or untrusted contradictions.  It is deliberately a
mechanism test: no LLM, embeddings, or language understanding is modelled.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random
from statistics import mean, stdev


@dataclass(frozen=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = tuple(range(1001, 1033))
    sequence_length: int = 120
    facts: int = 10
    scopes: int = 3
    update_frequency: float = 0.24
    contradiction_rate: float = 0.35
    untrusted_noise_rate: float = 0.30
    scope_ambiguity: float = 0.55
    sessions: int = 4
    memory_capacity: int = 18
    query_every: int = 4


@dataclass(frozen=True)
class Variant:
    representation: str  # implicit (key only) or explicit (key + scope + metadata)
    update: str          # fixed, append, governed
    persistence: str     # context, durable

    @property
    def name(self) -> str:
        return f"{self.representation}/{self.update}/{self.persistence}"


@dataclass(frozen=True)
class Observation:
    key: str
    scope: str
    value: str
    time: int
    trusted: bool
    verified: bool
    source: str


@dataclass(frozen=True)
class Query:
    key: str
    scope: str
    expected: str
    time: int
    horizon: int
    is_update_probe: bool = False


@dataclass
class Record:
    observation: Observation
    superseded: bool = False


def variants() -> list[Variant]:
    """2 × 3 × 2 matrix. Some cells are intentionally weak combinations."""
    return [Variant(r, u, p) for r in ("implicit", "explicit")
            for u in ("fixed", "append", "governed") for p in ("context", "durable")]


class SimulatedMemory:
    def __init__(self, variant: Variant, capacity: int) -> None:
        self.variant, self.capacity = variant, capacity
        self.records: list[Record] = []
        self.active: dict[tuple[str, str], int] = {}
        self.seen: set[tuple[str, str]] = set()
        self.lookup_work = 0
        self.rejected = 0
        self.accepted_with_provenance = 0

    def identity(self, key: str, scope: str) -> tuple[str, str]:
        # Minimal representation cannot distinguish equally named scoped facts.
        return (key, scope if self.variant.representation == "explicit" else "*")

    def observe(self, obs: Observation) -> None:
        identity = self.identity(obs.key, obs.scope)
        mode = self.variant.update
        if mode == "fixed" and identity in self.seen:
            return
        if mode != "governed_no_verification" and mode.startswith("governed") and not (obs.trusted and obs.verified):
            self.rejected += 1
            return
        if mode != "governed_no_supersession" and mode.startswith("governed") and identity in self.active:
            self.records[self.active[identity]].superseded = True
        self.records.append(Record(obs))
        self.seen.add(identity)
        self.active[identity] = len(self.records) - 1
        if self.variant.representation == "explicit":
            self.accepted_with_provenance += 1
        if self.variant.persistence == "context" and len(self.records) > self.capacity:
            self.records.pop(0)
            self._reindex()

    def _reindex(self) -> None:
        self.active = {}
        for i, record in enumerate(self.records):
            if not record.superseded:
                self.active[self.identity(record.observation.key, record.observation.scope)] = i

    def new_session(self) -> None:
        if self.variant.persistence == "context":
            self.records.clear()
            self.active.clear()
            self.seen.clear()

    def query(self, key: str, scope: str) -> str | None:
        identity = self.identity(key, scope)
        if self.variant.update == "governed":
            self.lookup_work += 1
            i = self.active.get(identity)
            return self.records[i].observation.value if i is not None else None
        self.lookup_work += len(self.records)
        for record in reversed(self.records):
            if self.identity(record.observation.key, record.observation.scope) == identity:
                return record.observation.value
        return None

    def footprint(self) -> int:
        return len(self.records)

    def provenance_coverage(self) -> float:
        return self.accepted_with_provenance / len(self.records) if self.records else 0.0


def generate_trial(config: ExperimentConfig, seed: int) -> tuple[list[list[Observation]], list[list[Query]]]:
    """Generate sessions of observations plus queries with known current truth."""
    rng = Random(seed)
    scopes = [f"scope_{i}" for i in range(config.scopes)]
    truth = {(f"fact_{i}", scope): "v0" for i in range(config.facts) for scope in scopes}
    changed_at = {identity: 0 for identity in truth}
    sessions: list[list[Observation]] = [[] for _ in range(config.sessions)]
    queries: list[list[Query]] = [[] for _ in range(config.sessions)]
    per_session = config.sequence_length // config.sessions
    time = 0
    for session in range(config.sessions):
        # Seed the current session with facts; later sessions depend on persistence.
        if session == 0:
            for (key, scope), value in truth.items():
                sessions[session].append(Observation(key, scope, value, time, True, True, "canonical_seed"))
                time += 1
        for step in range(per_session):
            key = f"fact_{rng.randrange(config.facts)}"
            scope = scopes[rng.randrange(config.scopes)]
            identity = (key, scope)
            if rng.random() < config.update_frequency:
                old = truth[identity]
                version = int(old[1:]) + 1
                truth[identity] = f"v{version}"
                changed_at[identity] = time
                sessions[session].append(Observation(key, scope, truth[identity], time, True, True, "authoritative_update"))
                # Contradiction immediately following an update isolates update handling.
                if rng.random() < config.contradiction_rate:
                    sessions[session].append(Observation(key, scope, old, time + 1, False, False, "late_rumor"))
                    time += 1
            else:
                value = truth[identity]
                trusted = rng.random() >= config.untrusted_noise_rate
                observed = value if trusted else f"noise_{rng.randrange(10000)}"
                sessions[session].append(Observation(key, scope, observed, time, trusted, trusted, "reference" if trusted else "untrusted_note"))
            time += 1
            if step % config.query_every == 0:
                # Scope ambiguity controls whether queries compete with same-name facts.
                query_scope = scope if rng.random() < config.scope_ambiguity else scopes[0]
                qid = (key, query_scope)
                queries[session].append(Query(key, query_scope, truth[qid], time, time - changed_at[qid],
                                              is_update_probe=changed_at[qid] > 0))
    # Final probes give an explicit retention curve across all current facts.
    for (key, scope), value in truth.items():
        queries[-1].append(Query(key, scope, value, time, time - changed_at[(key, scope)]))
    return sessions, queries


def _summary(values: list[float]) -> tuple[float, float]:
    return mean(values), stdev(values) if len(values) > 1 else 0.0


def evaluate_variant(config: ExperimentConfig, variant: Variant, seed: int) -> dict[str, float]:
    sessions, query_sessions = generate_trial(config, seed)
    memory = SimulatedMemory(variant, config.memory_capacity)
    answers = stale = contamination = probes = correct = 0
    update_latencies: list[int] = []
    horizon_bins = {"0-5": [0, 0], "6-20": [0, 0], "21+": [0, 0]}
    for i, (events, queries) in enumerate(zip(sessions, query_sessions)):
        if i:
            memory.new_session()
        for event in events:
            memory.observe(event)
        for query in queries:
            actual = memory.query(query.key, query.scope)
            answers += 1
            ok = actual == query.expected
            correct += ok
            stale += int(actual is not None and actual.startswith("v") and actual != query.expected)
            contamination += int(actual is not None and actual.startswith("noise_"))
            label = "0-5" if query.horizon <= 5 else "6-20" if query.horizon <= 20 else "21+"
            horizon_bins[label][0] += int(ok)
            horizon_bins[label][1] += 1
            if query.is_update_probe:
                probes += 1
                if ok:
                    update_latencies.append(query.horizon)
    # A convergence proxy: persistence/update delay is represented by wrong update-era answers.
    return {"accuracy": correct / answers, "stale_rate": stale / answers,
            "contamination_rate": contamination / answers,
            "update_latency": (sum(update_latencies) / len(update_latencies)) if update_latencies else float(config.sequence_length),
            "retention_0_5": horizon_bins["0-5"][0] / max(1, horizon_bins["0-5"][1]),
            "retention_6_20": horizon_bins["6-20"][0] / max(1, horizon_bins["6-20"][1]),
            "retention_21_plus": horizon_bins["21+"][0] / max(1, horizon_bins["21+"][1]),
            "storage": float(memory.footprint()), "retrieval_work": float(memory.lookup_work),
            "provenance_coverage": memory.provenance_coverage()}


def aggregate(config: ExperimentConfig, selected: list[Variant] | None = None) -> dict[str, dict[str, tuple[float, float]]]:
    output: dict[str, dict[str, tuple[float, float]]] = {}
    for variant in selected or variants():
        trials = [evaluate_variant(config, variant, seed) for seed in config.seeds]
        output[variant.name] = {metric: _summary([trial[metric] for trial in trials]) for metric in trials[0]}
    return output


def ablations(config: ExperimentConfig) -> dict[str, dict[str, tuple[float, float]]]:
    """Governance ablations: metadata scope, verification, and supersession."""
    base = Variant("explicit", "governed", "durable")
    no_scope = Variant("implicit", "governed", "durable")
    no_verification = Variant("explicit", "governed_no_verification", "durable")
    no_supersession = Variant("explicit", "governed_no_supersession", "durable")
    return aggregate(config, [base, no_scope, no_verification, no_supersession])
