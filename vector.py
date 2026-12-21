"""
Vector clocks on the same execution, for comparison.

Each process i keeps a vector V with one entry per process:
    local or send   V[i] = V[i] + 1   (a send transmits a copy of V)
    receive         V = elementwise max(V, received), then V[i] = V[i] + 1

Unlike Lamport clocks, the test works in both directions:
    a -> b  if and only if  V(a) < V(b)
"""

from __future__ import annotations

from itertools import permutations

from clock import EventKind
from simulator import Simulation


def vector_timestamps(sim: Simulation) -> dict[str, tuple[int, ...]]:
    index = {pid: i for i, pid in enumerate(sim.pids)}
    current = {pid: [0] * len(sim.pids) for pid in sim.pids}
    carried: dict[str, tuple[int, ...]] = {}
    stamps: dict[str, tuple[int, ...]] = {}
    for e in sim.events:
        v = current[e.pid]
        if e.kind is EventKind.RECEIVE:
            v[:] = [max(x, y) for x, y in zip(v, carried[e.msg_id])]
        v[index[e.pid]] += 1
        stamps[e.uid] = tuple(v)
        if e.kind is EventKind.SEND:
            carried[e.msg_id] = tuple(v)
    return stamps


def less_than(v: tuple[int, ...], w: tuple[int, ...]) -> bool:
    return v != w and all(x <= y for x, y in zip(v, w))


def check_vector_condition(sim: Simulation, stamps):
    """Count ordered pairs where 'V(a) < V(b)' and 'a -> b' agree."""
    pairs = list(permutations(sim.events, 2))
    agree = sum(less_than(stamps[a.uid], stamps[b.uid])
                == sim.happens_before(a, b) for a, b in pairs)
    return agree, len(pairs)
