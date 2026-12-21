"""
Web version of the simulation. It uses the same modules as main.py.

    python -m streamlit run app.py
"""

from __future__ import annotations

import importlib.util
import random
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from diagram import save_png
from main import calculation, description
from player import show_player
from scenario import (MAX_COMPUTERS, MAX_MESSAGES, MIN_COMPUTERS,
                      MIN_MESSAGES, SCENARIOS, Scenario, custom_scenario)
from simulator import run
from vector import check_vector_condition, vector_timestamps
from verify import (check_clock_condition, concurrent_pairs,
                    converse_failures, total_order)


def shuffle_messages(computers: int, messages: int) -> None:
    """Pick a random sender and receiver for every custom message."""
    pids = [f"P{i + 1}" for i in range(computers)]
    for i in range(messages):
        sender, receiver = random.sample(pids, 2)
        st.session_state[f"custom_from_{computers}_{i}"] = sender
        st.session_state[f"custom_to_{computers}_{i}_{sender}"] = receiver


def build_custom(computers_box, messages_box, routes_box) -> Scenario:
    """Ask for the computers, the messages, and who sends to whom."""
    state = st.session_state
    state.setdefault("custom_computers", 3)
    state.setdefault("custom_messages", 4)
    computers = computers_box.number_input(
        "Computers", MIN_COMPUTERS, MAX_COMPUTERS, key="custom_computers")
    messages = messages_box.number_input(
        "Messages", MIN_MESSAGES, MAX_MESSAGES, key="custom_messages")

    pids = [f"P{i + 1}" for i in range(computers)]
    routes = []
    state.setdefault("custom_locals", 1)
    with routes_box.popover("Who sends to whom", width="stretch"):
        locals_count = st.number_input(
            "Starting local events per computer", 0, 3, key="custom_locals")
        st.button("Random messages", on_click=shuffle_messages,
                  args=(computers, messages), width="stretch")
        _, from_box, to_box = st.columns([1.5, 4, 4])
        from_box.caption("From")
        to_box.caption("To")
        for i in range(messages):
            name, from_box, to_box = st.columns([1.5, 4, 4],
                                                vertical_alignment="center")
            name.write(f"**m{i + 1}**")
            # By default the messages go around in a circle.
            from_key = f"custom_from_{computers}_{i}"
            state.setdefault(from_key, pids[i % computers])
            sender = from_box.selectbox(
                f"m{i + 1} from", pids, key=from_key,
                label_visibility="collapsed")
            to_key = f"custom_to_{computers}_{i}_{sender}"
            state.setdefault(to_key,
                             pids[(pids.index(sender) + 1) % computers])
            receiver = to_box.selectbox(
                f"m{i + 1} to", [pid for pid in pids if pid != sender],
                key=to_key, label_visibility="collapsed")
            routes.append((sender, receiver))
    return custom_scenario(computers, routes, local_per_process=locals_count)


def show_table(rows: list[dict]) -> None:
    """Show rows with their first column in place of a row number."""
    table = pd.DataFrame(rows)
    st.table(table.set_index(table.columns[0]))


st.set_page_config(page_title="Lamport Logical Clock", layout="wide")
st.title("Lamport Logical Clock Simulation")

# Streamlit forgets inputs that are not on the page. Setting them again keeps
# the custom setup while another example is shown.
for name in list(st.session_state):
    if name.startswith("custom_"):
        st.session_state[name] = st.session_state[name]

if st.session_state.get("choice") == "custom":
    choice_box, *custom_boxes = st.columns([2.6, 1.1, 1.1, 3],
                                           vertical_alignment="bottom")
else:
    choice_box, custom_boxes = st.container(), None
choice = choice_box.selectbox(
    "Example", [*SCENARIOS, "custom"], key="choice",
    format_func=lambda k: (SCENARIOS[k].title if k in SCENARIOS else
                           "Custom: choose the computers and messages"))
if choice == "custom":
    if custom_boxes is None:
        custom_boxes = st.columns([1.1, 1.1, 3], vertical_alignment="bottom")
    scenario = build_custom(*custom_boxes)
else:
    scenario = SCENARIOS[choice]
try:
    sim = run(scenario)
except ValueError as error:
    st.error(f"This scenario cannot run: {error}")
    st.stop()

# The controls, the clocks and the animated diagram.
show_player(sim)

# --- Results for the whole run --------------------------------------------

header_col, export_col = st.columns([4, 1], vertical_alignment="bottom")
header_col.header("Results for the full run")
if importlib.util.find_spec("matplotlib") is not None:
    with tempfile.TemporaryDirectory() as tmpdir:
        png_path = Path(tmpdir) / "lamport_diagram.png"
        save_png(sim, str(png_path))
        export_col.download_button(
            "Download PNG", data=png_path.read_bytes(),
            file_name="lamport_diagram.png", mime="image/png",
            width="stretch")
else:
    export_col.caption("Install `matplotlib` for PNG export (SVG is above).")
events_tab, condition_tab, limit_tab, order_tab, vector_tab = st.tabs(
    ["Events", "Clock condition", "Limitation", "Total order",
     "Vector clocks"])

with events_tab:
    show_table([{"Step": str(e.step + 1), "Process": e.pid, "Event": e.name,
                 "Action": description(e), "Lamport clock": calculation(e)}
                for e in sim.events])

with condition_tab:
    st.write("If x happens before y, then C(x) must be less than C(y).")
    pairs, violations = check_clock_condition(sim)
    if violations:
        st.error(f"FAIL: {len(violations)} of {len(pairs)} pairs break it.")
    else:
        st.success(f"PASS: all {len(pairs)} happens-before pairs satisfy it.")

with limit_tab:
    st.write("A smaller clock does not prove that an event happened first. "
             "Concurrent events can also have C(x) less than C(y).")
    failures = converse_failures(sim)
    if failures:
        st.write(f"This run has {len(concurrent_pairs(sim))} concurrent "
                 f"pairs, and {len(failures)} of them have different clocks:")
        show_table([{"x": x.name, "C(x)": str(x.clock),
                     "y": y.name, "C(y)": str(y.clock),
                     "Relation": "concurrent"} for x, y in failures])
    else:
        st.write("This run has no such pair. Try the three-process example.")

with order_tab:
    st.write("Sort by clock. If two clocks are equal, "
             "the earlier process id goes first.")
    show_table([{"Position": str(i), "Event": e.name, "Clock": str(e.clock),
                 "Process": e.pid}
                for i, e in enumerate(total_order(sim), start=1)])

with vector_tab:
    stamps = vector_timestamps(sim)
    agree, count = check_vector_condition(sim, stamps)
    st.write("Vector clocks can detect concurrent events. V(x) is less than "
             f"V(y) exactly when x happens before y: {agree} of {count} "
             "ordered pairs match.")
    show_table([{"Event": e.name, "Lamport": str(e.clock),
                 "Vector": str(stamps[e.uid])} for e in sim.events])
