"""Checks on a finished simulation: the clock condition and its limits."""

from __future__ import annotations

from itertools import combinations, permutations

from clock import Event
from simulator import Simulation


def check_clock_condition(sim: Simulation):
    """For every pair a -> b, test C(a) < C(b). Returns (pairs, violations)."""
    pairs = [(a, b) for a, b in permutations(sim.events, 2)
             if sim.happens_before(a, b)]
    violations = [(a, b) for a, b in pairs if not a.clock < b.clock]
    return pairs, violations


def converse_failures(sim: Simulation):
    """Pairs with C(a) < C(b) although a did NOT happen before b."""
    return [(a, b) for a, b in permutations(sim.events, 2)
            if a.clock < b.clock and not sim.happens_before(a, b)]


def concurrent_pairs(sim: Simulation):
    return [(a, b) for a, b in combinations(sim.events, 2)
            if sim.concurrent(a, b)]


def total_order(sim: Simulation) -> list[Event]:
    """Lamport's total order: sort by clock, break ties by process id."""
    rank = {pid: i for i, pid in enumerate(sim.pids)}
    return sorted(sim.events, key=lambda e: (e.clock, rank[e.pid]))
