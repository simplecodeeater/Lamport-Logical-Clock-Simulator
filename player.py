"""
The animated player on the web page.

Python runs the algorithm and prepares every clock value, position and
explanation. player.js only draws them, so it never calculates a clock.

Restart Streamlit after editing player.js or player.css.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from clock import EventKind
from diagram import make_layout, message_label
from main import calculation, description
from simulator import Simulation

RULES = {
    EventKind.LOCAL: "Rule 1 (local event): C = C + 1",
    EventKind.SEND: "Rule 2 (send): C = C + 1, and the message carries C",
    EventKind.RECEIVE: "Rule 3 (receive): C = max(C, ts) + 1",
}

HTML = """
<div class="player">
  <div class="layout">
    <div class="controls">
      <div class="buttons">
        <button data-do="restart">Restart</button>
        <button data-do="back">Back</button>
        <button data-do="next">Next</button>
        <button data-do="play" class="primary">Play</button>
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
    </div>
    <div class="picture">
      <svg role="img" aria-label="Space-time diagram"></svg>
      <p>Labels show event: clock. The newest event is orange. A blue tag is
      a message on its way, carrying the sender's clock.</p>
    </div>
  </div>
</div>
"""


def read(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding="utf-8")


mount = st.components.v2.component(
    "lamport_player", html=HTML, css=read("player.css"), js=read("player.js"))


def player_data(sim: Simulation) -> dict:
    """Everything the animation needs. SVG units: 100 per inch, y down."""
    layout = make_layout(sim)

    def svg(point) -> list[float]:
        return [round(point[0] * 100, 2), round(-point[1] * 100, 2)]

    return {
        "pids": sim.pids,
        "xScale": layout.x_scale * 100,
        "yScale": layout.y_scale * 100,
        "events": [{
            "name": e.name, "pid": e.pid, "clock": e.clock,
            "at": svg(layout.dots[e.uid]), "side": layout.sides[e.uid],
            "title": f"Event {e.name} on {e.pid}: {description(e)}",
            "rule": RULES[e.kind], "sum": f"C = {calculation(e)}",
        } for e in sim.events],
        "messages": [{
            "label": message_label(sim, msg_id), "ts": sent.clock,
            "sent": sent.step, "received": received.step,
            "start": svg(layout.dots[sent.uid]),
            "control": svg(layout.arrows[msg_id].control),
            "end": svg(layout.dots[received.uid]),
            "spot": svg(layout.arrows[msg_id].label),
        } for msg_id, (sent, received) in sim.messages.items()],
    }


def show_player(sim: Simulation) -> None:
    mount(data=player_data(sim), key="player")
