"""RDA-01: finite budgeted research allocation, exact rational values.

A declared synthetic world specifies correlated action responses and which
unique artifacts a trusted hypothetical verifier awards. Utilities and gate
statuses are externally supplied, not inferred from a verdict or proposer.
No actual experiment, statistical authorization, or model promotion occurs.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from itertools import product

STOP = "stop"


@dataclass(frozen=True)
class Action:
    name: str
    cost: int
    requires: tuple[str, ...] = ()
    gate_open: bool = True


@dataclass(frozen=True)
class Response:
    signal: str
    artifacts: tuple[str, ...] = ()


@dataclass(frozen=True)
class World:
    mass: int
    responses: tuple[Response, ...]


@dataclass(frozen=True)
class Problem:
    actions: tuple[Action, ...]
    worlds: tuple[World, ...]
    utilities: tuple[tuple[str, F], ...]
    budget: int
    price: F
    held: tuple[str, ...] = ()

    def __post_init__(self):
        names = {a.name for a in self.actions}
        if len(names) != len(self.actions) or STOP in names or any(
            type(a.name) is not str or not a.name or type(a.cost) is not int
            or a.cost < 1 or type(a.gate_open) is not bool
            or not set(a.requires) <= names - {a.name} for a in self.actions
        ):
            raise ValueError("unique actions, positive integer costs and valid prerequisites required")
        u = dict(self.utilities)
        if len(u) != len(self.utilities) or any(
            type(k) is not str or not k or not isinstance(v,F) or v < 0
            for k,v in self.utilities
        ):
            raise ValueError("unique nonnegative rational artifact utilities required")
        if len(set(self.held)) != len(self.held) or not set(self.held) <= u.keys():
            raise ValueError("invalid initial artifact inventory")
        if type(self.budget) is not int or self.budget < 0 or not isinstance(self.price,F) or self.price < 0:
            raise ValueError("nonnegative budget and rational compute price required")
        if not self.worlds or any(
            type(w.mass) is not int or w.mass < 1 or len(w.responses) != len(self.actions)
            for w in self.worlds
        ):
            raise ValueError("positive mass and complete world response tables required")
        for w in self.worlds:
            for r in w.responses:
                if type(r.signal) is not str or len(set(r.artifacts)) != len(r.artifacts) or not set(r.artifacts) <= u.keys():
                    raise ValueError("responses must refer to registered artifact identities")


@dataclass(frozen=True)
class State:
    support: tuple[int, ...]
    used: frozenset[str]
    held: frozenset[str]
    remaining: int


def initial(p: Problem) -> State:
    return State(tuple(range(len(p.worlds))), frozenset(), frozenset(p.held), p.budget)


def mass(p, s):
    return sum(p.worlds[i].mass for i in s.support)


def available(p, s):
    return tuple((i,a) for i,a in enumerate(p.actions)
                 if a.gate_open and a.name not in s.used and a.cost <= s.remaining
                 and set(a.requires) <= s.used)


def branches(p, s, index, action):
    groups = {}
    for i in s.support:
        r = p.worlds[i].responses[index]
        key = (r.signal, tuple(sorted(r.artifacts)))
        groups.setdefault(key, []).append(i)
    u = dict(p.utilities)
    for (_, awards), ids in sorted(groups.items()):
        new = frozenset(awards) - s.held
        child = State(tuple(ids), s.used | {action.name}, s.held | new, s.remaining-action.cost)
        yield F(mass(p,child),mass(p,s)), sum((u[x] for x in new),F()), child


def action_values(p: Problem, s: State | None = None) -> dict[str,F]:
    """Bellman value of each first action, including the option to stop."""
    @cache
    def values(t):
        out = {STOP:F()}
        for i,a in available(p,t):
            out[a.name] = -p.price*a.cost + sum(
                prob*(gain+max(values(child).values()))
                for prob,gain,child in branches(p,t,i,a)
            )
        return out
    return values(initial(p) if s is None else s).copy()


def myopic_values(p: Problem, s: State | None = None) -> dict[str,F]:
    t = initial(p) if s is None else s
    out = {STOP:F()}
    for i,a in available(p,t):
        out[a.name] = sum(prob*gain for prob,gain,_ in branches(p,t,i,a))-p.price*a.cost
    return out


def ratio_action(p: Problem, s: State | None = None) -> str:
    """Greedy one-step verified-artifact utility / compute, with net-positive stop rule."""
    t = initial(p) if s is None else s
    values = myopic_values(p,t)
    scores = {STOP:F()}
    scores.update({a.name:(values[a.name]+p.price*a.cost)/a.cost-p.price
                   for _,a in available(p,t)})
    return max(scores,key=scores.__getitem__)


def optimal_actions(values):
    best = max(values.values())
    return tuple(k for k,v in values.items() if v == best)


def exhaustive_policy_values(p: Problem) -> dict[str,F]:
    """Independent small reference: enumerate all complete contingent plans.

    Works with unnormalized latent masses and terminal inventory utility, rather
    than Bellman incremental rewards. Exponential; use only tiny fixtures.
    """
    if len(p.actions)>4 or len(p.worlds)>4:
        raise ValueError("exhaustive reference capped at four actions/worlds")
    u = dict(p.utilities)
    total = sum(w.mass for w in p.worlds)
    base = sum((u[x] for x in p.held),F())
    def enumerate_plans(ids, used, inv, spent):
        weight = sum(p.worlds[i].mass for i in ids)
        ans = {STOP:{weight*(sum((u[x] for x in inv),F())-base-p.price*spent)}}
        for j,a in enumerate(p.actions):
            if not a.gate_open or a.name in used or spent+a.cost>p.budget or not set(a.requires)<=used:
                continue
            buckets = {}
            for i in ids:
                r=p.worlds[i].responses[j]
                buckets.setdefault((r.signal,frozenset(r.artifacts)),[]).append(i)
            continuations = []
            for (_, awards), members in buckets.items():
                child=enumerate_plans(members,used|{a.name},inv|awards,spent+a.cost)
                continuations.append(set().union(*child.values()))
            ans[a.name]={sum(v,F()) for v in product(*continuations)}
        return ans
    vals=enumerate_plans(list(range(len(p.worlds))),set(),set(p.held),0)
    return {a:max(v)/total for a,v in vals.items()}


def packet(p):
    """Public synthetic decision model; no realized hidden world or answer."""
    return dict(schema="EvalMath/research-allocation/v1",budget=p.budget,price=str(p.price),
                held=list(p.held),utilities={k:str(v) for k,v in p.utilities},
                actions=[dict(name=a.name,cost=a.cost,requires=list(a.requires),gate_open=a.gate_open)
                         for a in p.actions],
                worlds=[dict(mass=w.mass,responses=[dict(signal=r.signal,artifacts=list(r.artifacts))
                                                    for r in w.responses]) for w in p.worlds])


def development_cases():
    """Hand-authored, unsealed exact examples. Weights are illustrative preferences."""
    A,R,W=Action,Response,World
    return {
        "unlock_trap":Problem((A("cheap",1),A("derive_invariant",1),A("compile",2,("derive_invariant",))),
            (W(1,(R("verified",("small",)),R("ready"),R("verified",("compiler",)))),),
            (("small",F(3)),("compiler",F(10))),3,F(1)),
        "scout_then_choose":Problem((A("scout",1),A("left",2),A("right",2)),
            (W(1,(R("L"),R("verified",("left-artifact",)),R("miss"))),
             W(1,(R("R"),R("miss"),R("verified",("right-artifact",))))),
            (("left-artifact",F(8)),("right-artifact",F(8))),3,F(1)),
        "duplicate_no_credit":Problem((A("replay_old",1),A("new_witness",2),A("repeat_null",1)),
            (W(1,(R("verified",("old",)),R("verified",("new",)),R("null"))),),
            (("old",F(10)),("new",F(5))),2,F(1),("old",)),
        "gate_closed":Problem((A("confirm",1,gate_open=False),A("construct",2),A("rerun",1)),
            (W(1,(R("positive",("empirical",)),R("verified",("finite",)),R("null"))),),
            (("empirical",F(100)),("finite",F(5))),2,F(1)),
        "negative_result_reuse":Problem((A("fishing",1),A("counterexample",2)),
            (W(1,(R("null"),R("verified",("obstruction",)))),),
            (("obstruction",F(5)),),2,F(1)),
        "stop_null":Problem((A("repeat",1),A("cosmetic",1)),
            (W(1,(R("null"),R("verified",("old",)))),),
            (("old",F(100)),),3,F(1),("old",)),
        "zero_net_tie":Problem((A("derive",1),),(W(1,(R("verified",("proof",)),)),),
            (("proof",F(2)),),1,F(2)),
        "shared_latent":Problem((A("read",1),A("relay",1),A("repair",1)),
            (W(1,(R("yes"),R("yes"),R("verified",("repair",)))),
             W(3,(R("no"),R("no"),R("fail")))),
            (("repair",F(4)),),2,F(1)),
    }
