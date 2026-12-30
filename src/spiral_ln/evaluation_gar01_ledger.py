"""Transactional integer budgets for bounded GAR-01 experiments.

The evaluator owns this file. Reservations authorize amounts, while settlements
record actual consumption, including overruns. An overrun freezes further
reservations; it cannot undo resources already consumed. Job identifiers identify
one execution and must never be reused to launch another execution.

Events are append-only through SQLite triggers and form a SHA-256 chain. An
external copy of the head digest is required to detect a wholesale database
replacement by an actor with write access to the database and its schema.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from typing import Iterator


class LedgerConflict(ValueError):
    """An existing job or configuration conflicts with a retry."""


class BudgetExceeded(ValueError):
    """A reservation exceeds available resources or follows an overrun."""


class LedgerCorruption(ValueError):
    """The persisted event chain fails its structural or accounting checks."""


def _json(value: object) -> str:
    def validate(item: object) -> None:
        if type(item) is dict:
            if any(type(key) is not str for key in item):
                raise ValueError("JSON object keys must be strings")
            for child in item.values():
                validate(child)
        elif type(item) is list:
            for child in item:
                validate(child)
        elif type(item) is float:
            if not math.isfinite(item):
                raise ValueError("JSON numbers must be finite")
        elif item is not None and type(item) not in (str, bool, int):
            raise ValueError("receipt must contain JSON values")

    validate(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _counts(value: dict, limits: dict | None = None) -> dict[str, int]:
    if type(value) is not dict or (limits is None and not value):
        raise ValueError("resource counts must be a dictionary; limits must be nonempty")
    for key, count in value.items():
        if type(key) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key):
            raise ValueError("resource names must be nonempty identifiers")
        if type(count) is not int or count < 0:
            raise ValueError("resource counts must be nonnegative integers")
    if limits is None:
        return dict(sorted(value.items()))
    if set(value) - set(limits):
        raise ValueError("unconfigured resource: " + ", ".join(sorted(set(value) - set(limits))))
    return {key: value.get(key, 0) for key in limits}


def _job(value: str) -> None:
    if type(value) is not str or not value.strip() or len(value) > 512:
        raise ValueError("job_id must be a nonempty string of at most 512 characters")


def _digest(event: dict) -> str:
    return hashlib.sha256(_json(event).encode("utf-8")).hexdigest()


class Ledger:
    """Persistent resource reservations with atomic and idempotent settlement.

    Counts can include ``experiment_units``, ``cpu_ms``, ``model_tokens``,
    ``oracle_calls`` and ``usd_micros``. Only configured resources are accepted;
    omitted configured keys mean zero. All budget arithmetic uses integers.
    Each operation opens its own connection and verifies the complete event log.
    """

    def __init__(self, path: str | Path, limits: dict[str, int] | None = None):
        if str(path) == ":memory:":
            raise ValueError("use a filesystem path for a persistent ledger")
        self.path = Path(path)
        if limits is not None:
            limits = _counts(limits)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, job_id TEXT NOT NULL,
                payload TEXT NOT NULL, previous TEXT NOT NULL, digest TEXT NOT NULL UNIQUE
            )""")
            for operation in ("UPDATE", "DELETE"):
                con.execute(f"""CREATE TRIGGER IF NOT EXISTS events_no_{operation.lower()}
                    BEFORE {operation} ON events BEGIN
                    SELECT RAISE(ABORT, 'ledger events are append-only'); END""")
            state, events = self._read(con)
            if not events:
                if limits is None:
                    raise LedgerConflict("new ledger requires explicit limits")
                self._append(con, events, "configure", "", {"limits": limits})
            elif limits is not None and limits != state["limits"]:
                raise LedgerConflict("ledger limits are immutable")

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        try:
            con.execute("PRAGMA busy_timeout=30000")
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise
        finally:
            con.close()

    @staticmethod
    def _append(con: sqlite3.Connection, events: list[dict], kind: str,
                job_id: str, payload: dict) -> str:
        event = {"seq": len(events) + 1, "kind": kind, "job_id": job_id,
                 "payload": payload, "previous": events[-1]["digest"] if events else ""}
        digest = _digest(event)
        con.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)",
                    (event["seq"], kind, job_id, _json(payload), event["previous"], digest))
        return digest

    @staticmethod
    def _read(con: sqlite3.Connection) -> tuple[dict, list[dict]]:
        state: dict = {}
        events: list[dict] = []
        try:
            for seq, kind, job_id, encoded, previous, digest in con.execute(
                    "SELECT seq, kind, job_id, payload, previous, digest FROM events ORDER BY seq"):
                payload = json.loads(encoded)
                event = {"seq": seq, "kind": kind, "job_id": job_id,
                         "payload": payload, "previous": previous}
                if (seq != len(events) + 1 or encoded != _json(payload)
                        or previous != (events[-1]["digest"] if events else "")
                        or digest != _digest(event)):
                    raise LedgerCorruption("event digest, sequence or chain mismatch")
                if not events:
                    if kind != "configure" or job_id != "" or set(payload) != {"limits"}:
                        raise LedgerCorruption("first event must configure limits")
                    limits = _counts(payload["limits"])
                    state = {"limits": limits, "spent": dict.fromkeys(limits, 0),
                             "held": dict.fromkeys(limits, 0), "breached": False, "jobs": {}}
                else:
                    _job(job_id)
                    limits, jobs = state["limits"], state["jobs"]
                    if kind == "reserve" and set(payload) == {"request"}:
                        request = _counts(payload["request"], limits)
                        if (payload["request"] != request or job_id in jobs or state["breached"]
                                or any(request[k] > limits[k] - state["spent"][k] - state["held"][k]
                                       for k in limits)):
                            raise LedgerCorruption("invalid persisted reservation")
                        jobs[job_id] = {"request": request, "reserve_digest": digest, "settlement": None}
                        for key in limits:
                            state["held"][key] += request[key]
                    elif kind == "settle" and set(payload) == {"actual", "receipt"}:
                        actual = _counts(payload["actual"], limits)
                        if (actual != payload["actual"] or type(payload["receipt"]) is not dict
                                or job_id not in jobs or jobs[job_id]["settlement"] is not None):
                            raise LedgerCorruption("invalid persisted settlement")
                        job = jobs[job_id]
                        for key in limits:
                            state["held"][key] -= job["request"][key]
                            state["spent"][key] += actual[key]
                            state["breached"] |= actual[key] > job["request"][key]
                        job["settlement"], job["settle_digest"] = payload, digest
                    else:
                        raise LedgerCorruption("unknown or malformed event")
                events.append(dict(event, digest=digest))
        except (TypeError, KeyError, json.JSONDecodeError) as exc:
            raise LedgerCorruption("malformed ledger event") from exc
        except ValueError as exc:
            if isinstance(exc, LedgerCorruption):
                raise
            raise LedgerCorruption("invalid ledger value") from exc
        return state, events

    def reserve(self, job_id: str, request: dict[str, int]) -> str:
        """Reserve once; an identical retry returns the original event digest."""
        _job(job_id)
        with self._transaction() as con:
            state, events = self._read(con)
            request = _counts(request, state["limits"])
            job = state["jobs"].get(job_id)
            if job is not None:
                if request != job["request"]:
                    raise LedgerConflict("job already has a different reservation")
                return job["reserve_digest"]
            if state["breached"]:
                raise BudgetExceeded("ledger frozen after reservation overrun")
            for key, count in request.items():
                if count > state["limits"][key] - state["spent"][key] - state["held"][key]:
                    raise BudgetExceeded(f"insufficient allocatable {key}")
            return self._append(con, events, "reserve", job_id, {"request": request})

    def settle(self, job_id: str, actual: dict[str, int], receipt: dict) -> str:
        """Record measured consumption; conflicting retries cannot alter it."""
        _job(job_id)
        if type(receipt) is not dict:
            raise ValueError("receipt must be a JSON dictionary")
        # Canonicalize and detach mutable caller-owned objects before locking.
        receipt = json.loads(_json(receipt))
        with self._transaction() as con:
            state, events = self._read(con)
            actual = _counts(actual, state["limits"])
            payload = {"actual": actual, "receipt": receipt}
            job = state["jobs"].get(job_id)
            if job is None:
                raise LedgerConflict("cannot settle an unknown job")
            if job["settlement"] is not None:
                if _json(payload) != _json(job["settlement"]):
                    raise LedgerConflict("job already has a different settlement")
                return job["settle_digest"]
            return self._append(con, events, "settle", job_id, payload)

    def status(self) -> dict:
        """Return a verified snapshot; held resources remain reserved after restart."""
        with self._transaction() as con:
            state, events = self._read(con)
            limits, spent, held = state["limits"], state["spent"], state["held"]
            return {"limits": limits, "spent": spent, "held": held,
                    "allocatable": {k: max(0, limits[k] - spent[k] - held[k]) for k in limits},
                    "breached": state["breached"], "event_count": len(events),
                    "head_sha256": events[-1]["digest"],
                    "active_jobs": sorted(k for k, v in state["jobs"].items() if v["settlement"] is None)}

    def events(self) -> list[dict]:
        """Return decoded events after verifying the hash chain and accounting."""
        with self._transaction() as con:
            return self._read(con)[1]
