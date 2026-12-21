"""
The simulation engine and the happens-before relation.

Processes take turns in a fixed round-robin order, one action per turn.
A receive waits until its message has been sent. Because the order is
fixed, every run produces exactly the same timestamps.
"""

from __future__ import annotations

from dataclasses import dataclass

from clock import Event, EventKind, Process
from scenario import Scenario


@dataclass
class Simulation:
    title: str
    pids: list[str]
    events: list[Event]                     # in execution order
    messages: dict[str, tuple[Event, Event]]  # msg_id -> (send, receive)
    reach: dict[str, set[str]]              # uid -> uids it happens-before

    def happens_before(self, a: Event, b: Event) -> bool:
        return b.uid in self.reach[a.uid]

    def concurrent(self, a: Event, b: Event) -> bool:
        return (a.uid != b.uid
                and not self.happens_before(a, b)
                and not self.happens_before(b, a))


def validate(scenario: Scenario) -> None:
    """Reject scenarios with duplicate names or unmatched messages."""
    sends: dict[str, str] = {}
    recvs: dict[str, str] = {}
    for pid, actions in scenario.processes.items():
        names = [a.name for a in actions]
        if len(names) != len(set(names)):
            raise ValueError(f"{pid} uses the same event name twice")
        for a in actions:
            if a.kind is EventKind.LOCAL:
                continue
            table = sends if a.kind is EventKind.SEND else recvs
            if a.msg_id in table:
                raise ValueError(f"message {a.msg_id} is used twice")
            table[a.msg_id] = a.dest if a.kind is EventKind.SEND else pid
    if sends != recvs:
        raise ValueError("every message needs one send and one receive, "
                         "and must be received by the process it was sent to")


def run(scenario: Scenario) -> Simulation:
    validate(scenario)
    pids = list(scenario.processes)
    processes = {pid: Process(pid) for pid in pids}
    cursor = {pid: 0 for pid in pids}
    in_transit: dict[str, Event] = {}       # msg_id -> its send event
    messages: dict[str, tuple[Event, Event]] = {}
    events: list[Event] = []

    progress = True
    while progress:
        progress = False
        for pid in pids:
            actions = scenario.processes[pid]
            if cursor[pid] == len(actions):
                continue
            action, proc, step = actions[cursor[pid]], processes[pid], len(events)

            if action.kind is EventKind.LOCAL:
                event = proc.local_event(action.name, step)
            elif action.kind is EventKind.SEND:
                event = proc.send(action.name, step, action.msg_id, action.dest)
                in_transit[action.msg_id] = event
            elif action.msg_id in in_transit:
                sent = in_transit.pop(action.msg_id)
                event = proc.receive(action.name, step, action.msg_id,
                                     sent.pid, sent.carried_ts)
                messages[action.msg_id] = (sent, event)
            else:
                continue                    # message not sent yet: wait

            events.append(event)
            cursor[pid] += 1
            progress = True

    stuck = [p for p in pids if cursor[p] < len(scenario.processes[p])]
    if stuck:
        raise ValueError(f"deadlock: {', '.join(stuck)} wait for a message "
                         "that is never sent")

    return Simulation(scenario.title, pids, events, messages,
                      happens_before_relation(events, messages))


def happens_before_relation(events, messages) -> dict[str, set[str]]:
    """
    Lamport's definition of a -> b:
      1. a comes before b in the same process, or
      2. a sends a message and b receives it, or
      3. a -> x and x -> b for some x (transitivity).

    This never looks at clock values, so it is an independent reference
    against which the clocks can be checked.
    """
    direct: dict[str, set[str]] = {e.uid: set() for e in events}
    last: dict[str, Event] = {}
    for e in events:                                    # condition 1
        if e.pid in last:
            direct[last[e.pid].uid].add(e.uid)
        last[e.pid] = e
    for sent, received in messages.values():            # condition 2
        direct[sent.uid].add(received.uid)

    reach: dict[str, set[str]] = {}
    for uid in direct:                                  # condition 3
        seen: set[str] = set()
        stack = list(direct[uid])
        while stack:
            nxt = stack.pop()
            if nxt not in seen:
                seen.add(nxt)
                stack.extend(direct[nxt])
        reach[uid] = seen
    return reach
