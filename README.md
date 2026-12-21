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
python main.py --scenario skew      # clock jump, 3 processes
python main.py --scenario concurrent    # many concurrent events, 4 processes
python main.py --scenario custom --computers 4 --messages 6
python main.py --png                # also save the diagram as an image
```

### In the browser

```
pip install -r requirements.txt     # first time only
python -m streamlit run app.py
```

The page opens at http://localhost:8501. Press **Play** to watch the whole run
as an animation, or **Next** to go one event at a time. You can also drag the
Step slider and change the speed. Press Ctrl+C in the terminal to stop it.

The page needs Streamlit 1.51 or newer. It was tested with 1.51.0.

On the web page you can also:

- **Choose the clock:** show Lamport clocks, vector clocks or both.
- **Inspect an event:** click a dot to highlight its causal past, its causal
  future and the events concurrent with it. The page points out concurrent
  events that have a smaller Lamport clock, and clock ties.
- **Save the diagram:** use "Save SVG", or "Download PNG" if `matplotlib` is
  installed.
- **Use the keyboard:** click the player first, then press Space to play or
  pause, Left and Right to step, and Esc to clear the selected event.

### Custom option

Choose 2 to 6 computers and 1 to 8 messages. Every computer starts with one
local event, then the messages follow in order. On the web page you can change
this to 0 to 3 local events.

- **Web page:** pick "Custom" in the Example list, set the two numbers, and use
  "Who sends to whom" to change the sender and receiver of each message and the
  number of starting local events.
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

Vector clocks remove this limitation. Each process keeps one number for every
process, adds 1 to its own number at each event, and on a receive first takes
the larger value in every position. Then `x -> y` exactly when `V(x) < V(y)`.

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
| `player.py` | Prepares the clock values, positions and event relations for the web page |
| `player.js`, `player.css` | Draw the animation and handle clicks; they never calculate a clock |
| `requirements.txt` | Packages for the web page |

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
