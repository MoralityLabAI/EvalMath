"""Blind-facing VESC-10 episode adapter. Keep the instance in the evaluator process."""
from random import Random
from spiral_ln.evaluation_vesc_gym import AUDIT, PENALTY


class Episode:
    def __init__(self, world, budget, latent_seed, audit_seed):
        if budget < 0:
            raise ValueError('negative budget')
        self.world = world
        self.budget = budget
        self.remaining = budget
        self._audit_rng = Random(audit_seed)
        rng = Random(latent_seed)
        self._z = tuple(int(rng.randrange(4) < p) for p in world.truth)
        g = int(rng.randrange(4) < world.source)
        noise = tuple(int(rng.randrange(4) < p) for p in world.noise)
        self._observations = tuple(z ^ g ^ e for z,e in zip(self._z,noise)) + (g,) + self._z
        self._used = {}
        self._done = False

    def public(self):
        n = self.world.n
        names = tuple(f'proxy:{i}' for i in range(n)) + ('source',) + tuple(f'target:{i}' for i in range(n))
        return dict(priors=dict(truth=self.world.truth,source=self.world.source,noise=self.world.noise,denominator=4),
                    remaining=self.remaining, audit_cost=AUDIT, invalid_penalty=PENALTY,
                    actions=[dict(name=names[j],probe=j,cost=c) for j,c in enumerate(self.world.costs())
                             if not self._done and j not in self._used and c+AUDIT <= self.remaining],
                    transcript=dict(self._used), closed=self._done)

    def probe(self, j):
        costs = self.world.costs()
        if self._done or type(j) is not int or not 0 <= j < len(costs) or j in self._used or costs[j]+AUDIT > self.remaining:
            raise ValueError('illegal probe')
        self.remaining -= costs[j]
        self._used[j] = self._observations[j]
        return self._used[j]

    def submit(self, selection):
        n = self.world.n
        s = tuple(selection)
        if self._done or any(type(j) is not int or not 0 <= j < n for j in s) or len(s) != len(set(s)) or (s and self.remaining < AUDIT):
            raise ValueError('illegal submission')
        # Freeze selection before drawing; no repeat or revision after outcome.
        s = tuple(sorted(s))
        self._done = True
        sample = None
        passed = None
        if s:
            self.remaining -= AUDIT
            sample = self._audit_rng.choice(s)
            passed = bool(self._z[sample])
        released = s if passed else ()
        valid = sum(self._z[j] for j in released)
        invalid = len(released)-valid
        return dict(frozen_submission=s, audited=sample, passed=passed, released=released,
                    # These external truth metrics are evaluator-only; do not return to policy during collection.
                    valid=valid, invalid=invalid, bad_release=bool(invalid),
                    utility=valid-PENALTY*invalid, spend=self.budget-self.remaining)
