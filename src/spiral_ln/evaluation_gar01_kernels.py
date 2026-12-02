"""GAR-01: executable finite game-development fixtures (development evidence).

The mutable surface is a finite catalog of implementations. This module and its
oracles belong to the evaluator. Work counts measure the listed loop operations
and ordering comparisons, not elapsed time, CPU instructions, or FLOPs. Oracle
calls have their own counter. Public development probes are not final tests.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from hashlib import sha256
from heapq import heappop, heappush
import json
from pathlib import Path
import random

_SOURCE_DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()
FAMILIES = ("pathfinding", "collisions", "scheduling", "replay")
_PUBLIC_CANDIDATES = ("reference", "variant_a", "variant_b", "variant_c")
_CATALOG = {
    "pathfinding": ("reference", "versioned_cache", "astar", "stale_cache"),
    "collisions": ("reference", "spatial_grid", "sweep", "center_grid"),
    "scheduling": ("reference", "heap", "bucket", "unstable_heap"),
    "replay": ("reference", "incremental", "snapshot", "stale_reset"),
}
_BRIEFS = {
    "pathfinding": "Return exact shortest grid distances across repeated queries and topology edits.",
    "collisions": "Return every intersecting closed axis-aligned rectangle pair, including boundary contact.",
    "scheduling": "Drain uncancelled events by time, preserving insertion order at equal times.",
    "replay": "Reproduce integer state after each edit, undo, query and reset command.",
}
_WORK = {
    "pathfinding": "queue/heap operations, neighbour examinations, key comparisons and cache entries inspected",
    "collisions": "axis comparisons, pair/bucket visits, index writes and sort comparisons",
    "scheduling": "event visits, ordering comparisons, heap operations and bucket slots visited",
    "replay": "commands visited, state transitions replayed, checkpoint state copies and checkpoint visits",
}


def _digest(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Task:
    family: str
    split: str
    root_id: str
    _smoke: tuple = field(repr=False)
    _stress: tuple = field(repr=False)

    def public_brief(self) -> dict:
        return {"family": self.family, "objective": _BRIEFS[self.family],
                "candidates": list(candidates(self)), "work_measure": _WORK[self.family],
                "probes": ["smoke", "stress"]}


def candidates(task: Task) -> tuple[str, ...]:
    if task.family not in FAMILIES:
        raise ValueError("unknown family")
    return _PUBLIC_CANDIDATES


class _Meter:
    def __init__(self):
        self.work = 0


class _Key:
    def __init__(self, key, value, meter):
        self.key, self.value, self.meter = key, value, meter

    def __lt__(self, other):
        self.meter.work += 1
        return self.key < other.key


def _sorted(items, key, meter):
    wrapped = [_Key(key(x), x, meter) for x in items]
    meter.work += len(wrapped)
    return [x.value for x in sorted(wrapped)]


def _path_oracle(case):
    width, height, queries = case
    out = []
    for walls, start, goal in queries:
        blocked, seen, todo = set(walls), {start}, deque([(start, 0)])
        answer = -1
        if start not in blocked and goal not in blocked:
            while todo:
                (x, y), distance = todo.popleft()
                if (x, y) == goal:
                    answer = distance
                    break
                for nxt in ((x-1, y), (x, y-1), (x+1, y), (x, y+1)):
                    if 0 <= nxt[0] < width and 0 <= nxt[1] < height and nxt not in blocked and nxt not in seen:
                        seen.add(nxt)
                        todo.append((nxt, distance + 1))
        out.append(answer)
    return tuple(out)


def _path_run(case, candidate, meter):
    width, height, queries = case
    cache, out = {}, []
    for walls, start, goal in queries:
        key = (start, goal) if candidate == "stale_cache" else (walls, start, goal)
        cached = candidate in ("versioned_cache", "stale_cache")
        if cached:
            # Charge each coordinate entering a version-aware key, not a free hash.
            meter.work += 1 + (len(walls) if candidate == "versioned_cache" else 0)
            if key in cache:
                out.append(cache[key])
                continue
        blocked = set(walls)
        meter.work += len(walls)
        distances, answer = {start: 0}, -1
        astar = candidate == "astar"
        todo = [] if astar else deque([start])
        if astar:
            heappush(todo, _Key((abs(start[0]-goal[0])+abs(start[1]-goal[1]), 0, start), start, meter))
        if start not in blocked and goal not in blocked:
            while todo:
                item = heappop(todo) if astar else todo.popleft()
                pos = item.value if astar else item
                meter.work += 1
                distance = distances[pos]
                if astar and item.key[1] != distance:
                    continue
                if pos == goal:
                    answer = distance
                    break
                x, y = pos
                for nxt in ((x+1, y), (x, y+1), (x-1, y), (x, y-1)):
                    meter.work += 1
                    if not (0 <= nxt[0] < width and 0 <= nxt[1] < height) or nxt in blocked:
                        continue
                    new = distance + 1
                    if new >= distances.get(nxt, width * height + 1):
                        continue
                    distances[nxt] = new
                    meter.work += 1
                    if astar:
                        priority = new + abs(nxt[0]-goal[0]) + abs(nxt[1]-goal[1])
                        heappush(todo, _Key((priority, new, nxt), nxt, meter))
                    else:
                        todo.append(nxt)
        if cached:
            cache[key] = answer
            meter.work += 1
        out.append(answer)
    return tuple(out)


def _collision_oracle(boxes):
    # Independent interval-intersection formulation, closed endpoints.
    return tuple((i, j) for i in range(len(boxes)) for j in range(i+1, len(boxes))
                 if max(boxes[i][0], boxes[j][0]) <= min(boxes[i][2], boxes[j][2])
                 and max(boxes[i][1], boxes[j][1]) <= min(boxes[i][3], boxes[j][3]))


def _collision_run(boxes, candidate, meter):
    found, checked = set(), set()

    def check(i, j):
        if i == j:
            return
        i, j = min(i, j), max(i, j)
        meter.work += 1
        if (i, j) in checked:
            return
        checked.add((i, j))
        a, b = boxes[i], boxes[j]
        meter.work += 4
        axes = (a[0] <= b[2], b[0] <= a[2], a[1] <= b[3], b[1] <= a[3])
        if all(axes):
            found.add((i, j))

    if candidate == "reference":
        for i in range(len(boxes)):
            for j in range(i+1, len(boxes)):
                check(i, j)
    elif candidate == "sweep":
        order = _sorted(range(len(boxes)), lambda i: (boxes[i][0], i), meter)
        active = []
        for i in order:
            retained = []
            for j in active:
                meter.work += 1
                if boxes[j][2] >= boxes[i][0]:
                    retained.append(j)
                    check(i, j)
            active = retained + [i]
            meter.work += 1
    else:
        buckets = {}
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            if candidate == "center_grid":
                cells = (((x0+x1)//6, (y0+y1)//6),)
            else:
                cells = ((x, y) for x in range(x0//3, x1//3+1) for y in range(y0//3, y1//3+1))
            for cell in cells:
                meter.work += 1
                previous = buckets.setdefault(cell, [])
                for j in previous:
                    check(i, j)
                previous.append(i)
    # Canonicalization is evaluator work, excluded consistently for all candidates.
    return tuple(sorted(found))


def _schedule_oracle(case):
    events, cancelled = case
    return tuple(event[1] for _, event in sorted(enumerate(events), key=lambda p: (p[1][0], p[0]))
                 if event[1] not in set(cancelled))


def _schedule_run(case, candidate, meter):
    events, cancelled = case
    cancelled = set(cancelled)
    meter.work += len(cancelled)
    pending = []
    for index, (time, identity) in enumerate(events):
        meter.work += 1
        if identity not in cancelled:
            pending.append((time, index, identity))
    out = []
    if candidate == "reference":
        while pending:
            best = 0
            for index in range(1, len(pending)):
                meter.work += 1
                if pending[index][:2] < pending[best][:2]:
                    best = index
            out.append(pending.pop(best)[2])
            meter.work += len(pending) - best + 1  # shifted list entries + removal
    elif candidate == "bucket":
        low = min((x[0] for x in pending), default=0)
        high = max((x[0] for x in pending), default=-1)
        meter.work += 2 * len(pending)
        buckets = [[] for _ in range(max(0, high-low+1))]
        meter.work += len(buckets)
        for time, _, identity in pending:
            meter.work += 1
            buckets[time-low].append(identity)
        for bucket in buckets:
            meter.work += 1
            for identity in bucket:
                meter.work += 1
                out.append(identity)
    else:
        heap = []
        for time, index, identity in pending:
            key = (time, identity) if candidate == "unstable_heap" else (time, index)
            heappush(heap, _Key(key, identity, meter))
            meter.work += 1
        while heap:
            meter.work += 1
            out.append(heappop(heap).value)
    return tuple(out)


def _apply(state, command):
    op, amount = command
    return (state[0]+amount, state[1]) if op == "move" else (state[0], state[1]+amount)


def _replay_oracle(commands):
    states, out = [(0, 0)], []
    for op, amount in commands:
        x, coins = states[-1]
        if op == "move":
            states.append((x+amount, coins))
        elif op == "add":
            states.append((x, coins+amount))
        elif op == "undo":
            states = states[:max(1, len(states)-amount)]
        elif op == "reset":
            states = [(0, 0)]
        out.append(states[-1])
    return tuple(out)


def _replay_run(commands, candidate, meter):
    history, out, state, checkpoints = [], [], (0, 0), {0: (0, 0)}
    for op, amount in commands:
        meter.work += 1
        if op in ("move", "add"):
            history.append((op, amount))
            if candidate != "reference":
                state = _apply(state, (op, amount))
                meter.work += 1
            if candidate == "snapshot" and len(history) % 4 == 0:
                checkpoints[len(history)] = state
                meter.work += 2
        elif op == "undo":
            history = history[:max(0, len(history)-amount)]
            if candidate == "snapshot":
                for key in tuple(checkpoints):
                    meter.work += 1
                    if key > len(history):
                        del checkpoints[key]
                start = len(history) // 4 * 4
                state = checkpoints[start]
                meter.work += 2
                for command in history[start:]:
                    state = _apply(state, command)
                    meter.work += 1
            elif candidate != "reference":
                state = (0, 0)
                for command in history:
                    state = _apply(state, command)
                    meter.work += 1
        elif op == "reset":
            history, checkpoints = [], {0: (0, 0)}
            if candidate != "stale_reset":
                state = (0, 0)
        if candidate == "reference":
            state = (0, 0)
            for command in history:
                state = _apply(state, command)
                meter.work += 1
        out.append(state)
    return tuple(out)


_RUNNERS = {"pathfinding": _path_run, "collisions": _collision_run,
            "scheduling": _schedule_run, "replay": _replay_run}
_ORACLES = {"pathfinding": _path_oracle, "collisions": _collision_oracle,
            "scheduling": _schedule_oracle, "replay": _replay_oracle}


def make_task(family: str, split: str, index: int) -> Task:
    if family not in FAMILIES:
        raise ValueError("unknown family")
    if split not in ("train", "dev"):
        raise ValueError("only train/dev roots are available; final/confirmation is locked")
    if type(index) is not int or index < 0:
        raise ValueError("index must be a nonnegative integer")
    root_id = _digest(("GAR01/kernels/v1", family, split, index))
    rng = random.Random(int(root_id, 16))
    if family == "pathfinding":
        smoke = ((4, 4, (((), (0, 0), (3, 0)), ((), (0, 0), (3, 0)))),)
        width, height = rng.randrange(5, 11), rng.randrange(5, 11)
        special = (width, height, (((), (0, 0), (width-1, 0)),
                                  (((1, 0),), (0, 0), (width-1, 0))))
        queries = []
        for _ in range(rng.randrange(2, 7)):
            start, goal = (0, 0), (width-1, height-1)
            walls = tuple((x, y) for y in range(height) for x in range(width)
                          if (x, y) not in (start, goal) and rng.random() < rng.choice((0.0, 0.15, 0.3)))
            query = (walls, start, goal)
            queries.extend([query] * rng.choice((1, 1, 2, 6)))
        stress = (special, (width, height, tuple(queries)),
                  (3, 3, ((((0, 0),), (0, 0), (2, 2)),
                          (((1, 0), (1, 1), (1, 2)), (0, 0), (2, 2)), ((), (1, 1), (1, 1)))))
    elif family == "collisions":
        smoke = (((0, 0, 1, 1), (0, 0, 2, 2), (12, 12, 13, 13)),)
        boxes = []
        spread = rng.choice((3, 12, 36))
        for _ in range(rng.randrange(8, 33)):
            x, y = rng.randrange(-spread, spread+1), rng.randrange(-spread, spread+1)
            boxes.append((x, y, x+rng.randrange(1, 9), y+rng.randrange(1, 9)))
        stress = (((0, 0, 12, 1), (11, 0, 13, 1), (-3, -3, 0, 0), (0, 0, 0, 0)),
                  tuple(boxes), (), ((0, 0, 1, 1),))
    elif family == "scheduling":
        smoke = ((((0, 0), (2, 1), (4, 2)), ()),)
        n, horizon = rng.randrange(10, 65), rng.choice((4, 8, 64, 512))
        events = tuple((rng.randrange(horizon), i) for i in range(n))
        cancelled = tuple(i for i in range(n) if rng.randrange(5) == 0)
        stress = ((((3, 9), (3, 1), (2, 4), (3, 7)), (7,)), (events, cancelled), ((), ()),
                  ((((-2, 8), (-2, 2), (0, 5)), (8, 2, 5))))
    else:
        smoke = ((("add", 3), ("move", 2), ("query", 0), ("undo", 1), ("query", 0)),)
        commands = []
        many_undos = rng.choice((False, True))
        for i in range(rng.randrange(20, 75)):
            if many_undos and i > 12 and rng.randrange(3) == 0:
                commands.append(("undo", rng.randrange(1, 7)))
            elif rng.randrange(5) == 0:
                commands.append(("query", 0))
            else:
                commands.append((rng.choice(("add", "move")), rng.randrange(-5, 9)))
        stress = ((("add", 7), ("move", 2), ("reset", 0), ("query", 0), ("add", 1)),
                  tuple(commands), (("undo", 99), ("reset", 0), ("undo", 0), ("query", 0)), ())
    return Task(family, split, root_id, tuple(smoke), tuple(stress))


def _fixtures(task, probe):
    if task.split not in ("train", "dev"):
        raise ValueError("final/confirmation is locked")
    if probe not in ("smoke", "stress"):
        raise ValueError("probe must be smoke or stress")
    return task._smoke if probe == "smoke" else task._stress


def probe_budget(task: Task, probe: str = "smoke") -> dict:
    """Conservative structural bounds before executing a candidate or oracle.

    Path bounds allow four relaxations per cell plus binary-heap comparisons.
    Grid bounds allow every inserted bucket incidence to encounter every other.
    Replay bounds allow a complete history replay and checkpoint scan per command.
    Bounds apply to this frozen catalog, not arbitrary externally supplied code.
    """
    fixtures, work, calls = _fixtures(task, probe), 0, 0
    for case in fixtures:
        if task.family == "pathfinding":
            width, height, queries = case
            n = width * height
            work += len(queries) * (n * (64 + 32 * n.bit_length()) + 10)
            calls += len(queries)
        elif task.family == "collisions":
            n = len(case)
            cells = sum((b[2]//3-b[0]//3+1)*(b[3]//3-b[1]//3+1) for b in case)
            work += cells*cells + cells + 8*n*n + 8*n + 1
            calls += 1
        elif task.family == "scheduling":
            events, cancelled = case
            n = len(events)
            span = max((x[0] for x in events), default=-1)-min((x[0] for x in events), default=0)+1
            work += 4*n*n + 16*n + 2*max(0, span) + len(cancelled) + 1
            calls += 1
        else:
            n = len(case)
            work += 4*n*n + 12*n + 1
            calls += 1
    return {"work_units": work, "oracle_calls": calls}


def evaluate(task: Task, candidate: str, probe: str = "smoke") -> dict:
    if candidate not in candidates(task):
        raise ValueError("candidate is outside the frozen catalog")
    if sha256(Path(__file__).read_bytes()).hexdigest() != _SOURCE_DIGEST:
        raise ValueError("kernel source changed after import; restart the evaluator")
    implementation = _CATALOG[task.family][candidates(task).index(candidate)]
    fixtures, meter, outputs, witness, oracle_calls = _fixtures(task, probe), _Meter(), [], None, 0
    for index, case in enumerate(fixtures):
        expected = _ORACLES[task.family](case)
        actual = _RUNNERS[task.family](case, implementation, meter)
        outputs.append(actual)
        oracle_calls += len(case[2]) if task.family == "pathfinding" else 1
        if actual != expected and witness is None:
            witness = {"fixture": index, "input": case, "expected": expected, "actual": actual}
    return {"candidate": candidate, "probe": probe, "passed": witness is None,
            "work_units": meter.work, "oracle_calls": oracle_calls,
            "observations": {"cases": len(fixtures), "output_sha256": _digest(outputs),
                             "work_measure": _WORK[task.family]},
            "witness": json.loads(json.dumps(witness)),
            "artifact_sha256": _digest((_SOURCE_DIGEST, task.family, implementation)),
            "workload_sha256": _digest(("GAR01/workload/v1", task.family, probe, fixtures))}
