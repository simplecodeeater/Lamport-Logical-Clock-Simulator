"""
Lamport's logical clock -- the algorithm itself.

Reference: L. Lamport, "Time, Clocks, and the Ordering of Events in a
Distributed System", Communications of the ACM, 21(7), 1978.

Each process keeps one integer counter C. Three rules maintain it:

    Rule 1 (local event)   C = C + 1
    Rule 2 (send)          C = C + 1, then transmit (message, C)
    Rule 3 (receive)       C = max(C, ts) + 1
                           where ts is the timestamp on the message

An event's Lamport timestamp is the value of C after its rule is applied.
Together the rules guarantee the clock condition:

    if a -> b (a happens-before b) then C(a) < C(b)

The converse does NOT hold; verify.py demonstrates that.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EventKind(Enum):
    LOCAL = "local"
    SEND = "send"
    RECEIVE = "receive"


@dataclass
class Event:
    """One event in the execution, with the timestamp its clock gave it."""

    uid: str                       # unique id, e.g. "P1:b"
    name: str                      # short name, e.g. "b"
    pid: str                       # owning process, e.g. "P1"
    kind: EventKind
    clock: int                     # Lamport timestamp
    step: int                      # order in which the simulator ran it
    msg_id: str | None = None      # set for SEND and RECEIVE
    peer: str | None = None        # destination (SEND) or source (RECEIVE)
    before: int = 0                # clock value just before the event
    carried_ts: int | None = None  # timestamp travelling with the message


class LamportClock:
    """A single integer counter."""

    def __init__(self) -> None:
        self.value = 0

    def tick(self) -> int:
        """Rules 1 and 2: advance the clock for a local or send event."""
        self.value += 1
        return self.value

    def update(self, received_ts: int) -> int:
        """Rule 3: merge in the timestamp carried by a message."""
        self.value = max(self.value, received_ts) + 1
        return self.value


class Process:
    """A process owns a clock and applies one rule per event."""

    def __init__(self, pid: str) -> None:
        self.pid = pid
        self.clock = LamportClock()

    def local_event(self, name: str, step: int) -> Event:
        before = self.clock.value
        c = self.clock.tick()                                   # Rule 1
        return Event(f"{self.pid}:{name}", name, self.pid,
                     EventKind.LOCAL, c, step, before=before)

    def send(self, name: str, step: int, msg_id: str, dest: str) -> Event:
        before = self.clock.value
        c = self.clock.tick()                                   # Rule 2
        return Event(f"{self.pid}:{name}", name, self.pid,
                     EventKind.SEND, c, step, msg_id, dest,
                     before=before, carried_ts=c)

    def receive(self, name: str, step: int, msg_id: str, source: str,
                received_ts: int) -> Event:
        before = self.clock.value
        c = self.clock.update(received_ts)                      # Rule 3
        return Event(f"{self.pid}:{name}", name, self.pid,
                     EventKind.RECEIVE, c, step, msg_id, source,
                     before=before, carried_ts=received_ts)
