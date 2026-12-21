"""Exact finite-horizon quotes for a binary settlement price.

An envelope is a tuple of (left endpoint, plan) pairs on [0, 1].
Plan payoffs at horizon t are in units of 1 / 6**t ticks.
"""
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from typing import NamedTuple

LIMIT = 2
ACTIONS = ("pass", "bid", "ask", "both")


class Plan(NamedTuple):
    low: int
    high: int
    action: str

    @property
    def slope(self):
        return self.high - self.low

    def value(self, prior):
        return self.low + self.slope * prior


class Event(NamedTuple):
    change: int  # inventory change, zero for no fill
    low: int     # counts out of six, conditional on settlement
    high: int


def events(action):
    """An order on an unquoted side is indistinguishable from no arrival."""
    if action not in ACTIONS:
        raise ValueError(f"unknown action {action!r}")
    low = high = 6
    if action in ("bid", "both"):
        yield Event(1, 4, 1)
        low -= 4
        high -= 1
    if action in ("ask", "both"):
        yield Event(-1, 1, 4)
        low -= 1
        high -= 4
    yield Event(0, low, high)


def legal(action, inventory):
    return action in ACTIONS and all(abs(inventory + e.change) <= LIMIT for e in events(action))


def envelope(plans):
    """Upper hull of affine payoffs. At a switch, prefer the line to its right."""
    hull = []
    for plan in sorted(plans, key=lambda a: (a.slope, -a.low)):
        if hull and plan.slope == hull[-1][1].slope:
            continue  # the largest intercept came first
        while hull:
            start, last = hull[-1]
            cross = Fraction(last.low - plan.low, plan.slope - last.slope)
            if cross > start:
                break
            hull.pop()
        if not hull:
            hull.append((Fraction(0), plan))
        elif cross < 1:
            hull.append((cross, plan))
    return tuple(hull)


def backup(action, inventory, remaining):
    """Sweep the child policies' switch points in the parent's prior.

    Each observation has its own continuation. A switch changes just one
    of those terms, so we never form the Cartesian product of child plans.
    """
    scale = 6 ** (remaining - 1)
    changes = defaultdict(lambda: [0, 0])
    for change, low, high in events(action):
        # Cash increases by one tick on either fill. Mark the new unit
        # to settlement now, so an old position never gets counted twice.
        changes[0][0] += low * (abs(change) - 2 * change) * scale
        changes[0][1] += high * (abs(change) + 2 * change) * scale
        last_low = last_high = 0
        for p, plan in policy(remaining - 1, inventory + change):
            # Invert Bayes' rule at the child's left endpoint.
            left = p * low / (p * low + (1 - p) * high)
            changes[left][0] += low * (plan.low - last_low)
            changes[left][1] += high * (plan.high - last_high)
            last_low, last_high = plan.low, plan.high

    total_low = total_high = 0
    for left in sorted(changes):
        dl, dh = changes[left]
        total_low += dl
        total_high += dh
        yield Plan(total_low, total_high, action)


@lru_cache(maxsize=None, typed=True)
def policy(remaining, inventory=0):
    """Optimal incremental P&L for every prior, excluding existing holdings."""
    if type(remaining) is not int or remaining < 0:
        raise ValueError("remaining must be a nonnegative integer")
    if type(inventory) is not int or abs(inventory) > LIMIT:
        raise ValueError("inventory must be an integer within the limit")
    if remaining == 0:
        return ((Fraction(0), Plan(0, 0, "pass")),)
    return envelope(plan for action in ACTIONS if legal(action, inventory)
                    for plan in backup(action, inventory, remaining))


def quote(remaining, inventory, prior):
    """Return the optimal first action and expected incremental profit in ticks."""
    if not 0 <= prior <= 1:
        raise ValueError("prior must be a probability")
    pieces = policy(remaining, inventory)
    i = bisect_right(pieces, prior, key=lambda pair: pair[0]) - 1
    plan = pieces[i][1]
    return plan.action, plan.value(Fraction(prior)) / 6**remaining
