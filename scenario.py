"""
Scenarios: the fixed event lists that the simulator replays.

A scenario lists, for each process, the actions it performs in order.
Nothing in this file knows about clocks.

    local(name)                an internal event
    send(name, msg_id, dest)   send a message to another process
    recv(name, msg_id)         wait for that message, then receive it

To try your own example, add an entry to SCENARIOS and run
    python main.py --scenario <key>
"""

from __future__ import annotations

from dataclasses import dataclass

from clock import EventKind


@dataclass(frozen=True)
class Action:
    kind: EventKind
    name: str
    msg_id: str | None = None
    dest: str | None = None


def local(name: str) -> Action:
    return Action(EventKind.LOCAL, name)


def send(name: str, msg_id: str, dest: str) -> Action:
    return Action(EventKind.SEND, name, msg_id, dest)


def recv(name: str, msg_id: str) -> Action:
    return Action(EventKind.RECEIVE, name, msg_id)


@dataclass(frozen=True)
class Scenario:
    title: str
    processes: dict[str, list[Action]]


SCENARIOS: dict[str, Scenario] = {
    "classic": Scenario(
        title="Three processes, three messages (P1 -> P2 -> P3 -> P1)",
        processes={
            "P1": [local("a"), send("b", "m1", "P2"),
                   recv("f", "m3"), local("g")],
            "P2": [recv("c", "m1"), local("d"), send("e", "m2", "P3")],
            "P3": [local("h"), recv("i", "m2"), send("j", "m3", "P1")],
        },
    ),
    "simple": Scenario(
        title="Two processes, one request and one reply",
        processes={
            "P1": [local("a"), send("b", "m1", "P2"), recv("e", "m2")],
            "P2": [recv("c", "m1"), send("d", "m2", "P1")],
        },
    ),
    "skew": Scenario(
        title="Clock jump: busy process pulls a quiet one forward",
        processes={
            "P1": [local("a"), local("b"), local("c"), send("d", "m1", "P2"),
                   local("e")],
            "P2": [local("f"), recv("g", "m1"), send("h", "m2", "P3")],
            "P3": [local("i"), recv("j", "m2"), local("k")],
        },
    ),
    "concurrent": Scenario(
        title="Four processes: concurrent bursts and clock ties",
        processes={
            "P1": [local("a"), send("b", "m1", "P2"), recv("m", "m3"),
                   local("c")],
            "P2": [local("d"), recv("e", "m1"), send("f", "m2", "P3")],
            "P3": [local("g"), recv("h", "m2"), local("i")],
            "P4": [local("j"), local("k"), send("l", "m3", "P1")],
        },
    ),
}


# --- Custom scenarios: choose the number of computers and the messages ----

MIN_COMPUTERS, MAX_COMPUTERS = 2, 6
MIN_MESSAGES, MAX_MESSAGES = 1, 8


def default_routes(computers: int, messages: int) -> list[tuple[str, str]]:
    """Pass messages around in a circle: P1 -> P2 -> ... -> P1 -> ..."""
    return [(f"P{i % computers + 1}", f"P{(i + 1) % computers + 1}")
            for i in range(messages)]


def _event_names():
    """Yield a, b, ..., z, then a1, b1, ... so large custom runs never fail."""
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    suffix = 0
    while True:
        tag = "" if suffix == 0 else str(suffix)
        for ch in alphabet:
            yield f"{ch}{tag}"
        suffix += 1


def custom_scenario(computers: int, routes: list[tuple[str, str]],
                    local_per_process: int = 1) -> Scenario:
    """
    Build a scenario from a list of messages, given as (sender, receiver).

    Every computer starts with `local_per_process` local events. The messages
    then follow in the order given. Each send is listed before its receive, so
    a custom scenario can never deadlock.
    """
    names = _event_names()
    processes = {
        f"P{i + 1}": [local(next(names)) for _ in range(local_per_process)]
        for i in range(computers)
    }
    for i, (sender, receiver) in enumerate(routes, start=1):
        processes[sender].append(send(next(names), f"m{i}", receiver))
        processes[receiver].append(recv(next(names), f"m{i}"))
    return Scenario(f"Custom: {computers} processes, {len(routes)} messages",
                    processes)
