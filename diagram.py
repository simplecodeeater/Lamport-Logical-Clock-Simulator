"""Space-time diagrams: text for the terminal, layout and PNG image."""

from __future__ import annotations

from dataclasses import dataclass
from math import dist

from simulator import Simulation

COL_WIDTH = 7      # characters per simulation step
ROW_GAP = 4        # text rows between two process lines
LEFT = 8           # column of the first event


def text_diagram(sim: Simulation) -> str:
    """Each process is a line, [b:2] is event b with Lamport clock 2."""
    row = {pid: i * ROW_GAP for i, pid in enumerate(sim.pids)}
    width = LEFT + len(sim.events) * COL_WIDTH
    grid = [[" "] * width for _ in range((len(sim.pids) - 1) * ROW_GAP + 1)]

    def col(event) -> int:
        return LEFT + event.step * COL_WIDTH

    def write(r: int, c: int, text: str) -> None:
        grid[r][c:c + len(text)] = text

    for pid in sim.pids:
        write(row[pid], 0, pid.ljust(4) + "-" * (width - 5) + ">")
    for e in sim.events:
        label = f"[{e.name}:{e.clock}]"
        write(row[e.pid], col(e) - len(label) // 2, label)

    for msg_id, (sent, received) in sim.messages.items():
        r1, r2 = row[sent.pid], row[received.pid]
        c1, c2 = col(sent), col(received)
        down = 1 if r2 > r1 else -1
        rows = list(range(r1 + down, r2, down))
        for i, r in enumerate(rows, start=1):
            c = round(c1 + (c2 - c1) * i / (len(rows) + 1))
            if grid[r][c] != " ":
                continue                    # keep lines and labels readable
            if r == rows[-1]:
                grid[r][c] = "v" if down == 1 else "^"
            else:
                grid[r][c] = "\\" if down == 1 else "/"
            if i == 2 and grid[r][c + 2:c + 2 + len(msg_id)] == [" "] * len(msg_id):
                write(r, c + 2, msg_id)
    return "\n".join("".join(line).rstrip() for line in grid)


# --- Layout shared by the PNG image and the web animation ----------------

Point = tuple[float, float]


@dataclass
class Arrow:
    bend: float        # 0 is a straight line
    control: Point     # middle control point of the quadratic curve
    label: Point       # where the message name goes


@dataclass
class Layout:
    """Positions in inches. Event n is at x = n * x_scale; y points up."""

    width: float
    height: float
    x_scale: float
    y_scale: float
    dots: dict[str, Point]        # event uid -> position
    sides: dict[str, int]         # event uid -> label above (1) or below (-1)
    arrows: dict[str, Arrow]      # message id -> arrow


# Part of the figure that the diagram fills: left, bottom, width, height.
AREA = (0.125, 0.11, 0.775, 0.77)


def curve_point(start: Point, control: Point, end: Point, t: float) -> Point:
    a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t ** 2
    return (a * start[0] + b * control[0] + c * end[0],
            a * start[1] + b * control[1] + c * end[1])


def route_arrow(start: Point, end: Point, obstacles) -> tuple[float, Point]:
    """Bend an arrow just enough to miss unrelated events."""
    def control(bend: float) -> Point:
        # Same curve as matplotlib's "arc3" connection style.
        dx, dy = end[0] - start[0], end[1] - start[1]
        return ((start[0] + end[0]) / 2 + bend * dy,
                (start[1] + end[1]) / 2 - bend * dx)

    def clearance(bend: float) -> float:
        middle = control(bend)
        return min((dist(curve_point(start, middle, end, i / 40), o)
                    for i in range(41) for o in obstacles), default=9.0)

    bends = (0, 0.1, -0.1, 0.2, -0.2, 0.3, -0.3)
    best = next((b for b in bends if clearance(b) > 0.22),
                max(bends, key=clearance))
    return best, control(best)


def make_layout(sim: Simulation) -> Layout:
    count, rows = len(sim.events), len(sim.pids)
    row = {pid: -i for i, pid in enumerate(sim.pids)}
    # Long runs are squeezed so that the text stays readable on screen.
    width = min(13.2, max(6, count * 1.1))
    height = 1 + min(1.4 * rows, 2 + rows)
    x_scale = AREA[2] * width / (count + 1.2)
    y_scale = AREA[3] * height / rows

    dots = {e.uid: (e.step * x_scale, row[e.pid] * y_scale)
            for e in sim.events}
    # Put each label on the side of the line that the arrow is not on.
    sides = {e.uid: -1 if e.peer and row[e.peer] > row[e.pid] else 1
             for e in sim.events}
    labels = {uid: (x, y + 0.22 * sides[uid]) for uid, (x, y) in dots.items()}
    taken = [*dots.values(), *labels.values()]    # places text must not cover

    arrows = {}
    for msg_id, (sent, received) in sim.messages.items():
        start, end = dots[sent.uid], dots[received.uid]
        obstacles = [spot[uid] for spot in (dots, labels) for uid in dots
                     if uid not in (sent.uid, received.uid)]
        bend, control = route_arrow(start, end, obstacles)
        # Label the arrow at the clearest spot, starting near the sender.
        rows_crossed = abs(row[sent.pid] - row[received.pid])
        spots = [curve_point(start, control, end, (i + t) / rows_crossed)
                 for i in range(rows_crossed)
                 for t in (0.45, 0.35, 0.55, 0.65)]

        def space(p: Point) -> float:
            return min(dist(p, o) for o in taken)

        label = next((p for p in spots if space(p) > 0.36),
                     max(spots, key=space))
        taken.append(label)
        arrows[msg_id] = Arrow(bend, control, label)
    return Layout(width, height, x_scale, y_scale, dots, sides, arrows)


def message_label(sim: Simulation, msg_id: str) -> str:
    """Show the timestamp too, unless the diagram is crowded."""
    if len(sim.events) > 12:
        return msg_id
    return f"{msg_id} (ts={sim.messages[msg_id][0].clock})"


# --- PNG image ------------------------------------------------------------

def save_png(sim: Simulation, path: str) -> None:
    from matplotlib.figure import Figure

    layout = make_layout(sim)
    xs, ys = layout.x_scale, layout.y_scale
    last = len(sim.events) - 1
    fig = Figure(figsize=(layout.width, layout.height), facecolor="white")
    ax = fig.add_axes(AREA)
    ax.set_xlim(-1.2 * xs, (last + 1) * xs)
    ax.set_ylim((0.5 - len(sim.pids)) * ys, 0.5 * ys)
    ax.axis("off")
    ax.set_title(f"Lamport logical clocks: {sim.title}", fontsize=12, pad=14)

    for i, pid in enumerate(sim.pids):
        ax.annotate("", xy=((last + 0.8) * xs, -i * ys),
                    xytext=(-0.6 * xs, -i * ys),
                    arrowprops=dict(arrowstyle="->", color="#555555", lw=1.3))
        ax.text(-0.75 * xs, -i * ys, pid, ha="right", va="center",
                fontsize=13, fontweight="bold")

    for msg_id, (sent, received) in sim.messages.items():
        arrow = layout.arrows[msg_id]
        ax.annotate("", xy=layout.dots[received.uid],
                    xytext=layout.dots[sent.uid],
                    arrowprops=dict(arrowstyle="-|>", color="#1f5fa8", lw=1.6,
                                    connectionstyle=f"arc3,rad={arrow.bend}",
                                    shrinkA=6, shrinkB=7))
        ax.text(*arrow.label, message_label(sim, msg_id), color="#1f5fa8",
                fontsize=10, ha="center", va="center", zorder=4,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))

    for e in sim.events:
        x, y = layout.dots[e.uid]
        side = layout.sides[e.uid]
        ax.plot(x, y, "o", color="black", markersize=8, zorder=3)
        ax.text(x, y + 0.12 * ys * side, f"{e.name}: {e.clock}", ha="center",
                va="bottom" if side > 0 else "top", fontsize=12)

    fig.savefig(path, dpi=200, bbox_inches="tight")
