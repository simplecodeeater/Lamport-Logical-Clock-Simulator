"""
Lamport logical clock simulation.

    python main.py                      run the main example
    python main.py --scenario simple    run the two-process example
    python main.py --png                also save the diagram as an image
    python main.py --scenario custom --computers 4 --messages 6
                                        choose the size yourself
"""

from __future__ import annotations

import argparse
import sys

from clock import Event, EventKind
from diagram import save_png, text_diagram
from scenario import (MAX_COMPUTERS, MAX_MESSAGES, MIN_COMPUTERS,
                      MIN_MESSAGES, SCENARIOS, custom_scenario,
                      default_routes)
from simulator import run
from vector import check_vector_condition, vector_timestamps
from verify import (check_clock_condition, concurrent_pairs,
                    converse_failures, total_order)


def heading(text: str) -> None:
    print(f"\n{text}\n{'=' * len(text)}")


def calculation(e: Event) -> str:
    """Show how the rule produced this event's timestamp."""
    if e.kind is EventKind.RECEIVE:
        return f"max({e.before}, {e.carried_ts}) + 1 = {e.clock}"
    return f"{e.before} + 1 = {e.clock}"


def description(e: Event) -> str:
    if e.kind is EventKind.SEND:
        return f"send {e.msg_id} to {e.peer}"
    if e.kind is EventKind.RECEIVE:
        return f"receive {e.msg_id} from {e.peer}"
    return "local event"


def main() -> int:
    parser = argparse.ArgumentParser(description="Lamport clock simulation")
    parser.add_argument("--scenario", choices=[*SCENARIOS, "custom"],
                        default="classic")
    parser.add_argument("--computers", type=int, metavar="N",
                        choices=range(MIN_COMPUTERS, MAX_COMPUTERS + 1),
                        help=f"custom only: {MIN_COMPUTERS} to "
                             f"{MAX_COMPUTERS} (default 3)")
    parser.add_argument("--messages", type=int, metavar="N",
                        choices=range(MIN_MESSAGES, MAX_MESSAGES + 1),
                        help=f"custom only: {MIN_MESSAGES} to "
                             f"{MAX_MESSAGES} (default 4)")
    parser.add_argument("--png", action="store_true",
                        help="save the diagram as diagram_<scenario>.png")
    args = parser.parse_args()

    if args.scenario == "custom":
        computers, messages = args.computers or 3, args.messages or 4
        scenario = custom_scenario(computers,
                                   default_routes(computers, messages))
    elif args.computers or args.messages:
        parser.error("--computers and --messages need --scenario custom")
    else:
        scenario = SCENARIOS[args.scenario]

    sim = run(scenario)
    print(f"LAMPORT LOGICAL CLOCK SIMULATION\n{sim.title}")

    heading("1. Events and clock values")
    print(f"{'Step':<6}{'Process':<9}{'Event':<7}{'Action':<22}Lamport clock")
    for e in sim.events:
        print(f"{e.step + 1:<6}{e.pid:<9}{e.name:<7}"
              f"{description(e):<22}{calculation(e)}")

    heading("2. Space-time diagram  ([event:clock])")
    print(text_diagram(sim))

    heading("3. Clock condition: if x -> y then C(x) < C(y)")
    pairs, violations = check_clock_condition(sim)
    print(f"Happens-before pairs checked: {len(pairs)}")
    print(f"Violations: {len(violations)}")
    print("Result:", "FAIL" if violations else "PASS")

    heading("4. Limitation: C(x) < C(y) does not imply x -> y")
    failures = converse_failures(sim)
    print(f"Concurrent pairs in this run: {len(concurrent_pairs(sim))}")
    print(f"Concurrent pairs that still have C(x) < C(y): {len(failures)}")
    for a, b in failures[:10]:
        print(f"  C({a.name}) = {a.clock} < C({b.name}) = {b.clock}, "
              f"but {a.name} and {b.name} are concurrent")
    if len(failures) > 10:
        print(f"  ... and {len(failures) - 10} more")
    if not failures:
        print("  (none here; try the 'classic' scenario)")

    heading("5. Total order: sort by (clock, process id)")
    print(" => ".join(f"{e.name}({e.clock},{e.pid})" for e in total_order(sim)))

    heading("6. Comparison with vector clocks")
    stamps = vector_timestamps(sim)
    print(f"{'Event':<8}{'Lamport':<10}Vector")
    for e in sim.events:
        print(f"{e.name:<8}{e.clock:<10}{stamps[e.uid]}")
    agree, total = check_vector_condition(sim, stamps)
    print(f"\n'V(x) < V(y)' matches 'x -> y' for {agree} of {total} "
          "ordered pairs,\nso vector clocks can detect concurrent events.")

    if args.png:
        path = f"diagram_{args.scenario}.png"
        try:
            save_png(sim, path)
            print(f"\nDiagram saved to {path}")
        except ImportError:
            print("\nNo image saved: run 'pip install matplotlib' first.")

    return 1 if violations or agree != total else 0


if __name__ == "__main__":
    sys.exit(main())
