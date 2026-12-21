# Lamport Logical Clock Simulation

A Python simulation of Lamport's logical clock algorithm (Distributed Systems).

## How to run

Needs Python 3.10 or newer. There are two ways to run it, and both use the
same clock code.

### In the terminal

No extra packages are needed, except `matplotlib` for `--png`.

```
python main.py                      # main example, 3 processes
python main.py --scenario simple    # small example, 2 processes
python main.py --png                # also save the diagram as an image
python main.py --scenario custom --computers 4 --messages 6
```

### In the browser

```
pip install streamlit==1.51.0       # first time only
python -m streamlit run app.py
```

The page opens at http://localhost:8501. Press **Play** to watch the whole run
as an animation, or **Next** to go one event at a time. You can also drag the
Step slider and change the speed. Press Ctrl+C in the terminal to stop it.

The animation needs Streamlit 1.51 or newer. It was tested with 1.51.0.

### Custom option

Choose 2 to 6 computers and 1 to 8 messages. Every computer starts with one
local event, then the messages follow in order.

- **Web page:** pick "Custom" in the Example list, set the two numbers, and use
  "Who sends to whom" to change the sender and receiver of each message.
- **Terminal:** use `--computers` and `--messages`. The messages go around in a
  circle: P1 to P2, P2 to P3, and so on.

## The algorithm

Each process keeps an integer counter `C`, starting at 0.

| Event | Rule |
|---|---|
| Local event | `C = C + 1` |
| Send | `C = C + 1`, then send `C` with the message |
| Receive message with timestamp `ts` | `C = max(C, ts) + 1` |

This guarantees that if x happens before y (`x -> y`), then `C(x) < C(y)`.
The reverse is not guaranteed.

## Files

| File | Purpose |
|---|---|
| `clock.py` | The three rules |
| `scenario.py` | The example event lists and the custom option |
| `simulator.py` | Runs a scenario and works out the happens-before relation |
| `verify.py` | Clock condition check, limitation, total order |
| `vector.py` | Vector clocks on the same run, for comparison |
| `diagram.py` | Text and PNG diagrams, and the layout they share with the web page |
| `main.py` | Terminal version |
| `app.py` | Web version (Streamlit) |
| `player.py` | Prepares the clock values and positions for the animation |
| `player.js`, `player.css` | Draw the animation; they never calculate a clock |

## Design notes

- **It is a simulation.** All processes run inside one program and take turns
  in a fixed order, so every run gives the same result. There is no real network.
- **The check is independent.** The happens-before relation is built from
  process order and messages only, never from clock values, and the clocks are
  then checked against it.

## Adding a scenario

For full control over every event, add an entry to `SCENARIOS` in `scenario.py`:

```python
"mine": Scenario(
    title="My example",
    processes={
        "P1": [send("a", "m1", "P2"), local("b")],
        "P2": [local("c"), recv("d", "m1")],
    },
),
```

Then run `python main.py --scenario mine`, or refresh the web page and pick it
from the list. Unmatched messages and deadlocks
are reported as errors.

## Reference

L. Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System",
Communications of the ACM, 21(7), 1978.
