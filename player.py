"""
The animated player on the web page.

Python runs the algorithm and prepares every clock value, vector clock,
causality relation, position, and explanation. player.js only draws them,
so it never calculates a clock.

Restart Streamlit after editing player.js or player.css.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from clock import EventKind
from diagram import make_layout, message_label
from main import calculation, description
from simulator import Simulation
from vector import vector_timestamps

RULES = {
    EventKind.LOCAL: "Rule 1 (local event): C = C + 1",
    EventKind.SEND: "Rule 2 (send): C = C + 1, and the message carries C",
    EventKind.RECEIVE: "Rule 3 (receive): C = max(C, ts) + 1",
}

VECTOR_RULES = {
    EventKind.LOCAL: "Vector rule (local event): V[i] = V[i] + 1",
    EventKind.SEND: "Vector rule (send): V[i] = V[i] + 1, message carries V",
    EventKind.RECEIVE: "Vector rule (receive): V = max(V, ts), then V[i] = V[i] + 1",
}

HTML = """
<div class="player" tabindex="0" aria-label="Lamport logical clock simulation player">
  <div class="layout">
    <div class="controls">
      <div class="buttons">
        <button data-do="restart" type="button">Restart</button>
        <button data-do="back" type="button">Back</button>
        <button data-do="next" type="button">Next</button>
        <button data-do="play" type="button" class="primary">Play</button>
      </div>
      <div class="row toolbar">
        <div class="mode-group" role="group" aria-label="Clock display mode">
          <button data-mode="lamport" type="button" aria-pressed="true">Lamport</button>
          <button data-mode="vector" type="button" aria-pressed="false">Vector</button>
          <button data-mode="both" type="button" aria-pressed="false">Both</button>
        </div>
        <button data-do="export" type="button" class="small-btn">Save SVG</button>
      </div>
      <div class="row">
        <label for="step">Step <output></output></label>
        <label>Speed
          <select>
            <option value="3000">Slow</option>
            <option value="1800" selected>Normal</option>
            <option value="900">Fast</option>
          </select>
        </label>
      </div>
      <input id="step" type="range" min="0" step="any">
      <div class="clocks"></div>
      <div class="notes"></div>
      <div class="inspect" hidden></div>
    </div>
    <div class="picture">
      <svg role="img" aria-label="Space-time diagram"></svg>
      <p>Click any event dot to highlight its causal past, future, and
      concurrent events. Shortcuts: Space (play/pause), Left/Right (step),
      Esc (clear selection).</p>
    </div>
  </div>
</div>
"""


def read(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


mount = st.components.v2.component(
    "lamport_player", html=HTML, css=read("player.css"), js=read("player.js"))


def _fmt_vec(vec: tuple[int, ...], compact: bool = False) -> str:
    sep = "," if compact else ", "
    return "(" + sep.join(str(x) for x in vec) + ")"


def _jump_info(event) -> tuple[str, str]:
    if event.kind is not EventKind.RECEIVE:
        return "", ""
    if event.carried_ts > event.before:
        return (
            "raised",
            f"Clock jumped from {event.before} to {event.clock} "
            f"(message ts={event.carried_ts} > C={event.before}).",
        )
    return (
        "kept",
        f"Local clock stayed ahead (C={event.before} >= ts={event.carried_ts}), "
        f"ticked to {event.clock}.",
    )


def player_data(sim: Simulation) -> dict:
    """Everything the animation needs. SVG units: 100 per inch, y down."""
    layout = make_layout(sim)
    stamps = vector_timestamps(sim)
    zero_vec = (0,) * len(sim.pids)
    prev_vec = {pid: zero_vec for pid in sim.pids}
    pid_index = {pid: i + 1 for i, pid in enumerate(sim.pids)}

    def svg(point) -> list[float]:
        return [round(point[0] * 100, 2), round(-point[1] * 100, 2)]

    events_data = []
    for e in sim.events:
        vec = stamps[e.uid]
        before_v = prev_vec[e.pid]
        prev_vec[e.pid] = vec
        vec_str = _fmt_vec(vec, compact=False)
        vec_compact = _fmt_vec(vec, compact=True)
        idx = pid_index[e.pid]
        if e.kind is EventKind.RECEIVE:
            carried_v = stamps[sim.messages[e.msg_id][0].uid]
            vec_sum = (f"V = max({_fmt_vec(before_v, True)}, "
                       f"{_fmt_vec(carried_v, True)}) + e{idx} = {vec_str}")
        else:
            vec_sum = f"V = {_fmt_vec(before_v, True)} + e{idx} = {vec_str}"
        jump, jump_note = _jump_info(e)
        past = [other.step for other in sim.events
                if sim.happens_before(other, e)]
        future = [other.step for other in sim.events
                  if sim.happens_before(e, other)]
        concurrent = [other.step for other in sim.events
                      if sim.concurrent(e, other)]
        events_data.append({
            "name": e.name,
            "pid": e.pid,
            "clock": e.clock,
            "vec": vec_str,
            "vecCompact": vec_compact,
            "at": svg(layout.dots[e.uid]),
            "side": layout.sides[e.uid],
            "title": f"Event {e.name} on {e.pid}: {description(e)}",
            "rule": RULES[e.kind],
            "sum": f"C = {calculation(e)}",
            "vecRule": VECTOR_RULES[e.kind],
            "vecSum": vec_sum,
            "jump": jump,
            "jumpNote": jump_note,
            "past": past,
            "future": future,
            "concurrent": concurrent,
        })

    crowded = len(sim.events) > 12
    messages_data = []
    for msg_id, (sent, received) in sim.messages.items():
        ts_vec = _fmt_vec(stamps[sent.uid], compact=True)
        messages_data.append({
            "label": message_label(sim, msg_id),
            "vecLabel": msg_id if crowded else f"{msg_id} {ts_vec}",
            "ts": sent.clock,
            "tsVec": ts_vec,
            "sent": sent.step,
            "received": received.step,
            "start": svg(layout.dots[sent.uid]),
            "control": svg(layout.arrows[msg_id].control),
            "end": svg(layout.dots[received.uid]),
            "spot": svg(layout.arrows[msg_id].label),
        })

    return {
        "title": sim.title,
        "pids": sim.pids,
        "zeroVec": _fmt_vec(zero_vec, compact=False),
        "zeroVecCompact": _fmt_vec(zero_vec, compact=True),
        "xScale": layout.x_scale * 100,
        "yScale": layout.y_scale * 100,
        "events": events_data,
        "messages": messages_data,
    }


def show_player(sim: Simulation) -> None:
    mount(data=player_data(sim), key="player")
