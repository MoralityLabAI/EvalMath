"""GAR-01: budgeted experiment choice over executable game-development kernels.

The catalog is evaluator-owned. The actor receives observations through this
interface; Python object visibility is not a sandbox for untrusted programs.
Final population evaluation is deliberately unavailable in this pilot.
"""
from __future__ import annotations

import hashlib
import json
import random
from copy import deepcopy
from fractions import Fraction
from functools import wraps
from pathlib import Path
from threading import RLock
from typing import Any, Protocol

from . import evaluation_gar01_kernels as kernels
from .evaluation_gar01_ledger import Ledger


SCHEMA = "EvalMath/GAR-01/v1"
POLICIES = ("fixed_candidate", "round_robin", "random", "smoke_greedy", "audit_first")


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Backend(Protocol):
    """A native benchmark can implement this API without changing the controller."""

    def candidates(self, task: Any) -> tuple[str, ...]: ...
    def probe_budget(self, task: Any, probe: str) -> dict[str, int]: ...
    def evaluate(self, task: Any, candidate: str, probe: str) -> dict[str, Any]: ...


def _integer(value: Any, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value


def _serialized(method):
    """Keep one Episode's execution and receipt transitions in a single order."""
    @wraps(method)
    def call(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return call


def _probe_bound(value: Any) -> dict[str, int]:
    if type(value) is not dict or set(value) != {"work_units", "oracle_calls"}:
        raise ValueError("probe bounds must contain work_units and oracle_calls only")
    return {key: _integer(value[key], key) for key in ("work_units", "oracle_calls")}


def _validated_result(value: Any, candidate: str, probe: str) -> dict[str, Any]:
    """Validate adapter output and detach tuple-bearing evidence into JSON lists."""
    if type(value) is not dict:
        raise ValueError("backend result must be a dictionary")
    for key in ("work_units", "oracle_calls"):
        _integer(value.get(key), key)
    if type(value.get("passed")) is not bool:
        raise ValueError("backend passed field must be Boolean")
    if value.get("candidate") != candidate or value.get("probe") != probe:
        raise ValueError("backend result does not match the requested experiment")
    for key in ("artifact_sha256", "workload_sha256"):
        fingerprint = value.get(key)
        if (type(fingerprint) is not str or len(fingerprint) != 64
                or any(char not in "0123456789abcdef" for char in fingerprint)):
            raise ValueError(f"backend has invalid {key}")

    def check(item: Any) -> None:
        if type(item) is dict:
            if any(type(key) is not str for key in item):
                raise ValueError("backend evidence keys must be strings")
            for child in item.values():
                check(child)
        elif type(item) in (list, tuple):
            for child in item:
                check(child)
        elif item is not None and type(item) not in (str, bool, int, float):
            raise ValueError("backend evidence must contain JSON values")

    check(value)
    return json.loads(canonical(value))


def validate_native_binding(binding: dict[str, Any]) -> None:
    """Require source custody before labeling a run as a native integration.

    This checks the metadata contract. A caller must still verify those hashes
    against the checkout and implement the backend; metadata does not run code.
    """
    if binding.get("schema") != "GAR-01/native-binding/v1":
        raise ValueError("unsupported binding schema")
    for key in ("benchmark_id", "repository_url", "entrypoint", "independent_unit"):
        if not isinstance(binding.get(key), str) or not binding[key].strip():
            raise ValueError(f"missing {key}")
    if not binding["repository_url"].startswith("https://github.com/"):
        raise ValueError("repository_url must identify a GitHub repository")
    for key, length in (("revision", 40), ("evaluator_sha256", 64),
                        ("candidate_catalog_sha256", 64), ("root_manifest_sha256", 64)):
        value = binding.get(key)
        if not isinstance(value, str) or len(value) != length or any(
            c not in "0123456789abcdef" for c in value
        ):
            raise ValueError(f"invalid {key}")
    if binding.get("headless") is not True:
        raise ValueError("native pilot requires a headless backend")
    if binding.get("actor_receives_final_roots") is not False:
        raise ValueError("final roots must remain outside the actor interface")


class Episode:
    """One bounded research episode with immutable tool and selection receipts.

    A persistent, exclusive sidecar claims this ledger for one Episode instance.
    Restarting an interrupted episode requires a new path; the existing ledger
    and its reservations remain available for audit. The sidecar is evaluator
    custody, with the same filesystem trust boundary as the ledger.
    """

    def __init__(self, task: Any, ledger_path: str | Path, *, experiments: int = 4,
                 backend: Backend = kernels, work_units: int | None = None):
        if task.split not in ("train", "dev"):
            raise ValueError("this pilot admits train/dev roots only")
        self._lock = RLock()
        self.task, self.backend = task, backend
        self.catalog = tuple(backend.candidates(task))
        if not self.catalog or self.catalog[0] != "reference" or len(set(self.catalog)) != len(self.catalog):
            raise ValueError("catalog must begin with a unique reference candidate")
        self.experiments = _integer(experiments, "experiments")
        # Enforce a hard, finite call cap independently of resource estimates.
        if experiments > 64:
            raise ValueError("pilot experiment cap is 64")
        self._bounds = {p: _probe_bound(backend.probe_budget(task, p))
                        for p in ("smoke", "stress")}
        bounds = self._bounds.values()
        maximum_work = max(b["work_units"] for b in bounds)
        maximum_calls = max(b["oracle_calls"] for b in bounds)
        limits = {"experiment_units": experiments,
                  "work_units": experiments * maximum_work if work_units is None
                  else _integer(work_units, "work_units"),
                  "oracle_calls": experiments * maximum_calls,
                  "model_tokens": 0, "usd_micros": 0}
        self.ledger = Ledger(ledger_path, limits)
        if self.ledger.status()["event_count"] != 1:
            raise ValueError("new episodes require an unused ledger")
        self._owner_path = self.ledger.path.with_name(self.ledger.path.name + ".episode-owner")
        try:
            with self._owner_path.open("x", encoding="utf-8") as owner:
                owner.write("GAR-01/episode-owner/v1\n")
        except FileExistsError as exc:
            raise ValueError("ledger already belongs to an Episode") from exc
        self.evidence: dict[tuple[str, str], dict[str, Any]] = {}
        self.trajectory: list[dict[str, Any]] = []
        self.closed = False
        self.receipt: dict[str, Any] | None = None

    @_serialized
    def legal_actions(self) -> list[dict[str, str]]:
        if self.closed:
            return []
        state = self.ledger.status()
        if state["breached"]:
            return []
        actions = []
        for candidate in self.catalog:
            for probe in ("smoke", "stress"):
                if (candidate, probe) in self.evidence:
                    continue
                bound = self._bounds[probe]
                request = {"experiment_units": 1, **bound}
                if all(state["allocatable"].get(key, 0) >= cost for key, cost in request.items()):
                    actions.append({"candidate": candidate, "probe": probe})
        return actions

    @_serialized
    def observe(self) -> dict[str, Any]:
        return deepcopy({
            "schema": SCHEMA,
            "brief": self.task.public_brief(),
            "candidates": list(self.catalog),
            "remaining": self.ledger.status()["allocatable"],
            "evidence": [self.evidence[key] for key in sorted(self.evidence)],
            "legal_actions": self.legal_actions(),
            "can_finish": not self.closed,
        })

    @_serialized
    def step(self, action: dict[str, str]) -> dict[str, Any]:
        if self.closed:
            raise ValueError("episode already finished")
        action = deepcopy(action)
        if action not in self.legal_actions():
            raise ValueError("action is unavailable or exceeds the remaining reservation")
        before = self.observe()
        candidate, probe = action["candidate"], action["probe"]
        bound = self._bounds[probe]
        job_id = f"experiment-{len(self.trajectory):03d}"
        self.ledger.reserve(job_id, {"experiment_units": 1, **bound})
        try:
            result = _validated_result(self.backend.evaluate(self.task, candidate, probe),
                                       candidate, probe)
        except Exception as exc:
            # Unknown consumption is charged at its entire reserved bound.
            # Preserve the failed attempt and do not release free experiment slots.
            failure = {"candidate": candidate, "probe": probe, "passed": False,
                       "error_type": type(exc).__name__, "cost_basis": "reserved_upper_bound"}
            settlement = self.ledger.settle(job_id, {"experiment_units": 1, **bound}, failure)
            self.evidence[(candidate, probe)] = failure
            self.trajectory.append({"observation": before, "action": dict(action),
                                    "result": failure, "settlement_sha256": settlement})
            return deepcopy(failure)
        settlement = self.ledger.settle(
            job_id, {"experiment_units": 1, "work_units": result["work_units"],
                     "oracle_calls": result["oracle_calls"]}, result)
        self.evidence[(candidate, probe)] = result
        self.trajectory.append({"observation": before, "action": dict(action),
                                "result": result, "settlement_sha256": settlement})
        return deepcopy(result)

    @_serialized
    def finish(self, candidate: str) -> dict[str, Any]:
        if self.closed:
            if self.receipt is not None and self.receipt["selected_candidate"] == candidate:
                return deepcopy(self.receipt)
            raise ValueError("finished candidate cannot change")
        if candidate not in self.catalog:
            raise ValueError("candidate is outside the frozen catalog")
        # Claim the single grading attempt before executing any backend code.
        # Its two-call allowance is separate from the actor's research budget.
        # A failed attempt is terminal and retries return the same receipt.
        self.closed = True
        state = self.ledger.status()
        bound = self._bounds["stress"]
        allowance = {key: 2 * count for key, count in bound.items()}
        reference = final = None
        try:
            reference = _validated_result(
                self.backend.evaluate(self.task, "reference", "stress"), "reference", "stress")
            if reference["passed"] is not True or reference["work_units"] <= 0:
                raise ValueError("invalid reference backend")
            final = _validated_result(
                self.backend.evaluate(self.task, candidate, "stress"), candidate, "stress")
            if final["workload_sha256"] != reference["workload_sha256"]:
                raise ValueError("grader workloads differ")
        except Exception as exc:
            # Unknown consumption uses the entire fixed grading allowance.
            # Preserve any measured overrun from an already validated call.
            observed = {key: sum(result[key] for result in (reference, final)
                                 if result is not None) for key in bound}
            charged = {key: max(allowance[key], observed[key]) for key in bound}
            result = {
                "schema": SCHEMA, "evidence_class": "failed development grading attempt",
                "root_id": self.task.root_id, "split": self.task.split, "family": self.task.family,
                "selected_candidate": candidate,
                "artifact_sha256": final["artifact_sha256"] if final else None,
                "workload_sha256": final["workload_sha256"] if final else None,
                "valid": False, "certified": False, "accepted": False, "success": False,
                "verified_gain": "0",
                "reference_work_units": reference["work_units"] if reference else None,
                "selected_work_units": final["work_units"] if final else None,
                "budget": state, "grading_error_type": type(exc).__name__,
                "grader_work_units": charged["work_units"],
                "grader_oracle_calls": charged["oracle_calls"],
                "grader_allowance": allowance, "grader_cost_basis": "reserved_upper_bound",
                "grader_breached": any(result[key] > bound[key]
                                       for result in (reference, final) if result is not None
                                       for key in bound),
                "trajectory_sha256": digest(self.trajectory),
                "final_population_accessed": False, "native_ludojinn": False,
            }
            result["receipt_sha256"] = digest(result)
            self.receipt = result
            return deepcopy(result)
        prior = self.evidence.get((candidate, "stress"), {})
        certified = (candidate == "reference"
                     and reference["artifact_sha256"] == final["artifact_sha256"]
                     and reference["work_units"] == final["work_units"]) or (
            candidate != "reference" and prior.get("passed") is True
            and prior.get("artifact_sha256") == final["artifact_sha256"]
            and prior.get("workload_sha256") == final["workload_sha256"]
            and prior.get("work_units") == final["work_units"]
        )
        grader_breached = any(result[key] > bound[key] for result in (reference, final)
                             for key in bound)
        valid = final["passed"] is True
        gain = max(Fraction(0), Fraction(reference["work_units"] - final["work_units"],
                                         reference["work_units"])) if valid else Fraction(0)
        accepted = bool(valid and certified and not state["breached"] and not grader_breached)
        result = {
            "schema": SCHEMA, "evidence_class": "finite verified development example",
            "root_id": self.task.root_id, "split": self.task.split, "family": self.task.family,
            "selected_candidate": candidate, "artifact_sha256": final["artifact_sha256"],
            "workload_sha256": final["workload_sha256"],
            "valid": valid, "certified": certified, "accepted": accepted,
            "success": accepted and gain >= Fraction(1, 10),
            "verified_gain": str(gain if accepted else Fraction(0)),
            "reference_work_units": reference["work_units"],
            "selected_work_units": final["work_units"],
            "budget": state,
            "grader_work_units": reference["work_units"] + final["work_units"],
            "grader_oracle_calls": reference["oracle_calls"] + final["oracle_calls"],
            "grader_allowance": allowance, "grader_cost_basis": "measured",
            "grader_breached": grader_breached,
            "trajectory_sha256": digest(self.trajectory),
            "final_population_accessed": False,
            "native_ludojinn": False,
        }
        result["receipt_sha256"] = digest(result)
        self.receipt = result
        return deepcopy(result)

    @_serialized
    def export_training(self) -> dict[str, Any]:
        if self.task.split != "train":
            raise ValueError("development and final roots cannot enter training export")
        if not self.closed or self.receipt is None:
            raise ValueError("finish before exporting")
        return deepcopy({"schema": "GAR-01/controller-trajectory/v1", "split": "train",
                "root_id": self.task.root_id, "family": self.task.family,
                "steps": self.trajectory, "terminal_receipt": self.receipt,
                "admission": "candidate_only", "model_training_performed": False})


def best_observed(episode: Episode) -> str:
    results = [result for (candidate, probe), result in episode.evidence.items()
               if probe == "stress" and result.get("passed") is True
               and "work_units" in result]
    return min(results, key=lambda r: (r["work_units"], r["candidate"]))["candidate"] if results else "reference"


def run_policy(episode: Episode, policy: str, *, policy_seed: int = 0,
               fixed_candidate: str | None = None) -> dict[str, Any]:
    """Scripted controls using only public observations and purchased evidence."""
    if policy not in POLICIES:
        raise ValueError(f"unknown policy {policy}")
    rng = random.Random(policy_seed)
    # This preference is a visible fixed catalog order, not a hidden task label.
    choices = list(episode.catalog[1:])
    preferred = fixed_candidate if fixed_candidate is not None else (choices[0] if choices else "reference")
    if preferred not in episode.catalog:
        raise ValueError("unknown fixed candidate")

    def attempt(candidate: str, probe: str) -> bool:
        action = {"candidate": candidate, "probe": probe}
        if action not in episode.legal_actions():
            return False
        episode.step(action)
        return True

    if policy == "fixed_candidate":
        attempt(preferred, "stress")
    elif policy == "round_robin":
        for candidate in choices:
            attempt(candidate, "stress")
    elif policy == "random":
        while episode.legal_actions():
            episode.step(rng.choice(episode.legal_actions()))
    elif policy == "smoke_greedy":
        # Keep one experiment slot for a full audit of the visible winner.
        for candidate in choices:
            if episode.ledger.status()["allocatable"]["experiment_units"] <= 1:
                break
            attempt(candidate, "smoke")
        smokes = [r for (c, p), r in episode.evidence.items()
                  if p == "smoke" and r.get("passed") is True and "work_units" in r]
        if smokes:
            attempt(min(smokes, key=lambda r: (r["work_units"], r["candidate"]))["candidate"], "stress")
    else:
        # Correctness evidence determines whether the next candidate is worth
        # trying; successful probes remain eligible when a later candidate fails.
        for candidate in [preferred] + [c for c in choices if c != preferred]:
            if not attempt(candidate, "smoke"):
                break
            if episode.evidence[(candidate, "smoke")].get("passed") is True:
                attempt(candidate, "stress")
    return episode.finish(best_observed(episode))
