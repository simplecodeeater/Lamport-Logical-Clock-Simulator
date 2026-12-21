// Draws and animates the run that player.py prepared.
//
// Time is one number, `now`, measured in steps: event 0 happens at 0,
// event 1 at 1, and so on. draw() shows the diagram at any moment, even
// between two events, so playing only means moving `now` forward smoothly.

const SVG = "http://www.w3.org/2000/svg";

const clamp = (v) => Math.min(1, Math.max(0, v));
const ease = (v) => (v < 0.5 ? 4 * v ** 3 : 1 - (2 - 2 * v) ** 3 / 2);
const pop = (v) => 1 + 2.7 * (v - 1) ** 3 + 1.7 * (v - 1) ** 2;   // overshoots

function add(parent, tag, attributes = {}, text) {
  const node = parent.namespaceURI === SVG || tag === "svg"
    ? document.createElementNS(SVG, tag) : document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    node.setAttribute(name, value);
  }
  if (text !== undefined) node.textContent = text;
  parent.appendChild(node);
  return node;
}

// Turn a curved arrow into points, leaving a gap around both events.
function measure({ start, control, end }) {
  const points = [];
  for (let i = 0; i <= 120; i++) {
    const t = i / 120, a = (1 - t) ** 2, b = 2 * t * (1 - t), c = t * t;
    const x = a * start[0] + b * control[0] + c * end[0];
    const y = a * start[1] + b * control[1] + c * end[1];
    if (Math.hypot(x - start[0], y - start[1]) >= 9
        && Math.hypot(x - end[0], y - end[1]) >= 11) points.push([x, y]);
  }
  const lengths = [0];
  for (let i = 1; i < points.length; i++) {
    lengths.push(lengths[i - 1] + Math.hypot(
      points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]));
  }
  const total = lengths[lengths.length - 1];
  const at = (share) => {
    const wanted = share * total;
    let i = 1;
    while (i < points.length - 1 && lengths[i] < wanted) i++;
    const part = (wanted - lengths[i - 1]) / (lengths[i] - lengths[i - 1]);
    return [0, 1].map((k) =>
      points[i - 1][k] + (points[i][k] - points[i - 1][k]) * part);
  };
  return { path: "M" + points.map((p) => p.join(" ")).join("L"), total, at };
}

function eventLabelLines(event, mode) {
  if (mode === "vector") return [`${event.name}: ${event.vecCompact}`];
  if (mode === "both") return [`${event.name}: ${event.clock}`, event.vecCompact];
  return [`${event.name}: ${event.clock}`];
}

function tagTextFor(arrow, mode) {
  if (mode === "vector") return `V=${arrow.tsVec}`;
  return `ts=${arrow.ts}`;
}

function arrowLabelFor(arrow, mode) {
  return mode === "vector" ? arrow.vecLabel : arrow.label;
}

function exportSvg(svgEl, title) {
  const clone = svgEl.cloneNode(true);
  clone.setAttribute("xmlns", SVG);
  const styleText = `
    text { font-family: system-ui, -apple-system, sans-serif; fill: #31333f; }
    .lane { stroke: #d3d7dd; stroke-width: 2; }
    .lane-done { stroke: #6b7280; stroke-width: 2; }
    .head { fill: #d3d7dd; }
    .head-done { fill: #6b7280; }
    .pid { font-size: 18px; font-weight: 700; }
    .now { stroke: #c2410c; stroke-width: 2; }
    .route { fill: none; stroke: #1f5fa8; stroke-width: 1.6; stroke-dasharray: 2 6; stroke-linecap: round; }
    .trail { fill: none; stroke: #1f5fa8; stroke-width: 2.4; }
    .tip { fill: #1f5fa8; }
    .label rect { fill: #ffffff; }
    .label text { fill: #1f5fa8; font-size: 13px; }
    .tag rect { fill: #1f5fa8; }
    .tag text { fill: #ffffff; font-size: 13px; font-weight: 600; }
    .event text { font-size: 16px; }
    .event .vec-line { font-size: 12px; fill: #4b5563; }
    .event .dot { fill: #111827; }
    .event .ring { fill: none; stroke: #c2410c; stroke-width: 2.5; }
    .event.newest text { fill: #c2410c; font-weight: 700; }
    .event.newest .dot { fill: #c2410c; }
    .event.selected .dot { fill: #1d4ed8; }
    .event.past .dot { fill: #0f766e; }
    .event.past text { fill: #0f766e; font-weight: 600; }
    .event.future .dot { fill: #c2410c; }
    .event.future text { fill: #c2410c; font-weight: 600; }
    .event.concurrent .dot { fill: #7c3aed; }
    .event.concurrent text { fill: #7c3aed; font-weight: 600; }
    .event .select-ring { fill: none; stroke: #1d4ed8; stroke-width: 2.5; }
    .dim { opacity: 0.25; }
  `;
  const styleNode = document.createElementNS(SVG, "style");
  styleNode.textContent = styleText;
  clone.insertBefore(styleNode, clone.firstChild);
  // White background for clean slides/docs
  const vb = (clone.getAttribute("viewBox") || "0 0 800 400").split(/\s+/).map(Number);
  const bg = document.createElementNS(SVG, "rect");
  bg.setAttribute("x", vb[0]);
  bg.setAttribute("y", vb[1]);
  bg.setAttribute("width", vb[2]);
  bg.setAttribute("height", vb[3]);
  bg.setAttribute("fill", "#ffffff");
  clone.insertBefore(bg, styleNode.nextSibling);

  const blob = new Blob([new XMLSerializer().serializeToString(clone)],
    { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const slug = (title || "lamport-diagram").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  a.href = url;
  a.download = `${slug || "lamport-diagram"}.svg`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function build(root, data) {
  const find = (selector) => root.querySelector(selector);
  const {
    title, events, messages, pids, xScale, yScale,
    zeroVec = "(0)", zeroVecCompact = "(0)",
  } = data;
  const count = events.length;
  const last = count - 1;

  // --- Draw everything once; draw() then only moves and fades it ---------

  const svg = find("svg");
  svg.replaceChildren();
  const left = -1.2 * xScale - 20, right = (last + 1) * xScale;
  const top = -0.62 * yScale, bottom = (pids.length - 0.38) * yScale;
  svg.setAttribute("viewBox",
    `${left} ${top} ${right - left} ${bottom - top}`);

  const laneStart = -0.6 * xScale, laneEnd = (last + 0.8) * xScale;
  const lanes = pids.map((pid, i) => {
    const y = i * yScale;
    const head = `${laneEnd + 6},${y} ${laneEnd - 5},${y - 5} `
      + `${laneEnd - 5},${y + 5}`;
    add(svg, "text", { class: "pid", x: laneStart - 12, y: y + 6,
      "text-anchor": "end" }, pid);
    add(svg, "line", { class: "lane", x1: laneStart, x2: laneEnd,
      y1: y, y2: y });
    add(svg, "polygon", { class: "head", points: head });
    return {
      line: add(svg, "line", { class: "lane-done", x1: laneStart, y1: y,
        y2: y }),
      head: add(svg, "polygon", { class: "head-done", points: head }),
    };
  });
  const nowLine = add(svg, "line", { class: "now", y1: top + 6,
    y2: bottom - 6 });

  const arrows = messages.map((message) => {
    const curve = measure(message);
    const [x, y] = curve.at(1), [bx, by] = curve.at(0.97);
    const angle = Math.atan2(y - by, x - bx) * 180 / Math.PI;
    return {
      ...message, curve,
      route: add(svg, "path", { class: "route", d: curve.path }),
      trail: add(svg, "path", { class: "trail", d: curve.path }),
      tip: add(svg, "polygon", { class: "tip", points: "4,0 -9,-5.5 -9,5.5",
        transform: `translate(${x} ${y}) rotate(${angle})` }),
    };
  });
  for (const arrow of arrows) {
    arrow.name = add(svg, "g", { class: "label",
      transform: `translate(${arrow.spot})` });
    arrow.nameRect = add(arrow.name, "rect", { y: -10, height: 20, rx: 3 });
    arrow.nameText = add(arrow.name, "text", { y: 4.5, "text-anchor": "middle" });
  }

  let selected = -1;
  let mode = root.clockMode || "lamport";

  const dots = events.map((event, i) => {
    const group = add(svg, "g", { class: "event",
      transform: `translate(${event.at})`, role: "button",
      tabindex: "0", "aria-label": `Inspect ${event.name} on ${event.pid}` });
    const hit = add(group, "circle", { class: "hit", r: 18 });
    const selectRing = add(group, "circle", { class: "select-ring", r: 12 });
    const ring = add(group, "circle", { class: "ring" });
    const dot = add(group, "circle", { class: "dot" });
    const text = add(group, "text", { "text-anchor": "middle" });
    group.onclick = (e) => {
      e.stopPropagation();
      selectEvent(selected === i ? -1 : i);
    };
    group.onkeydown = (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        e.stopPropagation();
        selectEvent(selected === i ? -1 : i);
      }
    };
    return {
      group, hit, selectRing, ring, dot, text,
      base: event.side > 0 ? -14 : 25,
      side: event.side,
      event,
    };
  });
  svg.onclick = () => {
    if (selected !== -1) selectEvent(-1);
  };

  for (const arrow of arrows) {
    arrow.tag = add(svg, "g", { class: "tag" });
    arrow.tagRect = add(arrow.tag, "rect", { y: -12, height: 24, rx: 12 });
    arrow.tagText = add(arrow.tag, "text", { y: 4.5, "text-anchor": "middle" });
  }

  const clockBox = find(".clocks");
  clockBox.replaceChildren();
  const clocks = pids.map((pid) => {
    const card = add(clockBox, "div", { class: "clock" }, `${pid} clock`);
    return { card, value: add(card, "b", {}, "0") };
  });

  const noteBox = find(".notes");
  noteBox.replaceChildren();
  const notes = [
    { title: "Every clock starts at 0",
      rule: "Press Play to watch the whole run, or Next for one event.",
      sum: "C = 0",
      vecRule: "Vector clocks start at all zeros.",
      vecSum: `V = ${zeroVec}`,
      jump: "",
      jumpNote: "" },
    ...events,
  ].map((text) => {
    const note = add(noteBox, "div", { class: "note" });
    const titleEl = add(note, "p", { class: "note-title" }, text.title);
    const lamportWrap = add(note, "div", { class: "note-lamport" });
    add(lamportWrap, "p", {}, text.rule);
    add(lamportWrap, "p", { class: "note-sum" }, text.sum);
    let jumpEl = null;
    if (text.jumpNote) {
      jumpEl = add(lamportWrap, "p", {
        class: `note-jump ${text.jump}`,
      }, text.jumpNote);
    }
    const vectorWrap = add(note, "div", { class: "note-vector" });
    add(vectorWrap, "p", {}, text.vecRule);
    add(vectorWrap, "p", { class: "note-sum" }, text.vecSum);
    return { note, titleEl, lamportWrap, vectorWrap, jumpEl };
  });

  const inspectBox = find(".inspect");

  // --- Mode & causality inspection ---------------------------------------

  function applyModeLabels() {
    root.dataset.mode = mode;
    root.querySelectorAll("[data-mode]").forEach((btn) => {
      btn.setAttribute("aria-pressed", btn.dataset.mode === mode ? "true" : "false");
    });

    for (const arrow of arrows) {
      const labelStr = arrowLabelFor(arrow, mode);
      const wide = Math.max(24, labelStr.length * 7.2 + 10);
      arrow.nameRect.setAttribute("x", -wide / 2);
      arrow.nameRect.setAttribute("width", wide);
      arrow.nameText.textContent = labelStr;

      const tStr = tagTextFor(arrow, mode);
      const tWide = Math.max(40, tStr.length * 7.6 + 14);
      arrow.tagRect.setAttribute("x", -tWide / 2);
      arrow.tagRect.setAttribute("width", tWide);
      arrow.tagText.textContent = tStr;
    }

    for (const d of dots) {
      const lines = eventLabelLines(d.event, mode);
      d.text.replaceChildren();
      d.text.classList.toggle("vec-only", mode === "vector");
      lines.forEach((line, idx) => {
        const attrs = { x: 0 };
        if (idx === 1) {
          attrs.dy = d.side > 0 ? "-1.05em" : "1.1em";
          attrs.class = "vec-line";
        }
        add(d.text, "tspan", attrs, line);
      });
      if (mode === "both") {
        // Put the main Lamport line closer to the dot, vector slightly further
        const t0 = d.text.firstChild;
        const t1 = d.text.lastChild;
        if (d.side > 0) {
          t0.setAttribute("dy", "0");
          t1.setAttribute("dy", "-1.15em");
        } else {
          t0.setAttribute("dy", "0");
          t1.setAttribute("dy", "1.15em");
        }
      }
    }

    for (const n of notes) {
      n.lamportWrap.hidden = mode === "vector";
      n.vectorWrap.hidden = mode === "lamport";
    }

    updateClockCards(false);
    draw();
  }

  function formatEventRefs(indices) {
    if (!indices.length) return "none";
    return indices.map((idx) => {
      const e = events[idx];
      return `${e.name}(${mode === "vector" ? e.vecCompact : e.clock})`;
    }).join(", ");
  }

  function updateInspect() {
    if (selected < 0) {
      inspectBox.hidden = true;
      dots.forEach(({ group }) => {
        group.classList.remove("selected", "past", "future", "concurrent", "dim");
      });
      arrows.forEach(({ route, trail, tip, name }) => {
        route.classList.remove("dim");
        trail.classList.remove("dim", "causal");
        tip.classList.remove("dim", "causal");
        name.classList.remove("dim");
      });
      return;
    }

    const ev = events[selected];
    const pastSet = new Set(ev.past);
    const futureSet = new Set(ev.future);
    const concSet = new Set(ev.concurrent);
    const activeSet = new Set([selected, ...ev.past, ...ev.future]);

    dots.forEach(({ group }, idx) => {
      group.classList.toggle("selected", idx === selected);
      group.classList.toggle("past", pastSet.has(idx));
      group.classList.toggle("future", futureSet.has(idx));
      group.classList.toggle("concurrent", concSet.has(idx));
      group.classList.toggle("dim", !activeSet.has(idx) && !concSet.has(idx));
    });

    arrows.forEach((arrow) => {
      const touchesPast = (pastSet.has(arrow.sent) || arrow.sent === selected)
        && (pastSet.has(arrow.received) || arrow.received === selected);
      const touchesFuture = (futureSet.has(arrow.sent) || arrow.sent === selected)
        && (futureSet.has(arrow.received) || arrow.received === selected);
      const related = touchesPast || touchesFuture;
      arrow.route.classList.toggle("dim", !related);
      arrow.trail.classList.toggle("dim", !related);
      arrow.tip.classList.toggle("dim", !related);
      arrow.name.classList.toggle("dim", !related);
      arrow.trail.classList.toggle("causal", related);
      arrow.tip.classList.toggle("causal", related);
    });

    const misleading = ev.concurrent.filter((idx) => events[idx].clock < ev.clock);
    const ties = ev.concurrent.filter((idx) => events[idx].clock === ev.clock);

    inspectBox.replaceChildren();
    const head = add(inspectBox, "div", { class: "inspect-head" });
    add(head, "strong", {},
      `Inspecting ${ev.name} on ${ev.pid} (C=${ev.clock}, V=${ev.vec})`);
    const clearBtn = add(head, "button", { type: "button", class: "clear-btn" },
      "Clear");
    clearBtn.onclick = () => selectEvent(-1);

    const legend = add(inspectBox, "div", { class: "inspect-rows" });
    const row = (cls, label, text) => {
      const p = add(legend, "p", {});
      add(p, "span", { class: `swatch ${cls}` });
      add(p, "b", {}, `${label}: `);
      p.appendChild(document.createTextNode(text));
    };
    row("past", "Causal past (x -> " + ev.name + ")", formatEventRefs(ev.past));
    row("future", "Causal future (" + ev.name + " -> y)", formatEventRefs(ev.future));
    row("concurrent", "Concurrent (" + ev.name + " || z)",
      formatEventRefs(ev.concurrent));

    if (misleading.length) {
      const list = misleading.map((idx) =>
        `${events[idx].name} (C=${events[idx].clock})`).join(", ");
      add(inspectBox, "p", { class: "inspect-warn" },
        `Notice: ${list} has a smaller Lamport clock than ${ev.name} `
        + `(C=${ev.clock}), even though they are concurrent.`);
    } else if (ties.length) {
      const list = ties.map((idx) =>
        `${events[idx].name} (${events[idx].pid})`).join(", ");
      add(inspectBox, "p", { class: "inspect-tip" },
        `Clock tie with concurrent event(s): ${list}. Lamport's total order `
        + `breaks ties by process id.`);
    }
    inspectBox.hidden = false;
  }

  function selectEvent(idx) {
    selected = idx;
    updateInspect();
  }

  // --- Show one moment ---------------------------------------------------

  // Where `now` rests once n events have happened.
  const rest = (n) => (n === 0 ? -0.6 : n - 0.7);
  const restEnd = rest(count);

  const slider = find("input"), output = find("output");
  const button = (name) => find(`[data-do="${name}"]`);
  slider.max = count;

  let now = restEnd;
  let shown = -1;            // events that have happened
  let goal = count;          // where Next and Back count from
  let playing = false;
  let frame = 0;
  let restartTimer = 0;

  function draw() {
    const x = now * xScale;
    const done = clamp((now - last) / 0.3);
    for (const { line, head } of lanes) {
      line.setAttribute("x2", x + (laneEnd - x) * done);
      head.style.opacity = done;
    }
    nowLine.setAttribute("x1", x);
    nowLine.setAttribute("x2", x);
    nowLine.style.opacity = 0.35 * clamp((now + 0.6) / 0.2) * (1 - done);

    for (const arrow of arrows) {
      const share = clamp((now - arrow.sent)
        / (arrow.received - arrow.sent));
      const begun = clamp((now - arrow.sent) / 0.2);
      const moving = share > 0 && share < 1;
      arrow.route.style.opacity = share < 1 ? 0.55 * begun : 0;
      let nameOpacity = begun;
      arrow.trail.style.opacity = share > 0 ? 1 : 0;
      arrow.trail.setAttribute("stroke-dasharray",
        `${arrow.curve.total * share} ${arrow.curve.total + 1}`);
      arrow.tip.style.opacity = share === 1 ? 1 : 0;
      arrow.tag.style.opacity = moving ? clamp(share * 12) : 0;
      if (moving) {
        const size = 0.6 + 0.4 * clamp(Math.min(share, 1 - share) * 8);
        const [tagX, tagY] = arrow.curve.at(share);
        arrow.tag.setAttribute("transform",
          `translate(${tagX} ${tagY}) scale(${size})`);
        // Hide the message name while the tag passes over it.
        const gap = Math.hypot(tagX - arrow.spot[0], tagY - arrow.spot[1]);
        nameOpacity *= clamp((gap - 18) / 14);
      }
      arrow.name.style.opacity = nameOpacity;
    }

    dots.forEach(({ group, ring, dot, text, base, side }, i) => {
      const age = clamp((now - i) / 0.28);
      group.style.opacity = now >= i ? 1 : 0;
      const older = i === last ? 0 : clamp((now - i - 1) / 0.2);
      dot.setAttribute("r", Math.max(0, pop(age)) * (7.6 - 2 * older));
      ring.setAttribute("r", 7 + 24 * age);
      ring.style.opacity = age < 1 ? 0.7 * (1 - age) : 0;
      text.style.opacity = clamp(age * 2);
      const yOffset = mode === "both" && side > 0 ? -4 : 0;
      text.setAttribute("y", base + yOffset + 8 * side * (1 - age));
    });

    const happened = now < 0 ? 0 : Math.min(count, Math.floor(now + 1e-9) + 1);
    if (happened !== shown) change(happened);
    slider.value = now < 0.3 ? (now + 0.6) / 0.9 : now + 0.7;
    slider.style.setProperty("--done", `${100 * slider.value / count}%`);
  }

  function updateClockCards(animateChange, forward = true) {
    pids.forEach((pid, i) => {
      const own = events.slice(0, Math.max(0, shown)).filter((e) => e.pid === pid);
      const lastEv = own.length ? own[own.length - 1] : null;
      let text;
      if (mode === "vector") {
        text = lastEv ? lastEv.vecCompact : zeroVecCompact;
      } else if (mode === "both") {
        text = lastEv ? `${lastEv.clock} · ${lastEv.vecCompact}`
          : `0 · ${zeroVecCompact}`;
      } else {
        text = String(lastEv ? lastEv.clock : 0);
      }
      const { card, value } = clocks[i];
      card.classList.toggle("newest",
        shown > 0 && events[shown - 1].pid === pid);
      if (value.textContent !== text) {
        value.textContent = text;
        if (animateChange) {
          value.animate([
            { transform: `translateY(${forward ? 60 : -60}%)`, opacity: 0 },
            { transform: "none", opacity: 1 },
          ], { duration: 320, easing: "cubic-bezier(.2,.8,.3,1.2)" });
        }
      }
    });
  }

  // Update the text whenever another event happens (or is undone).
  function change(happened) {
    const forward = happened > shown && shown >= 0;
    shown = happened;
    output.textContent = `${shown} of ${count}`;
    dots.forEach(({ group }, i) =>
      group.classList.toggle("newest", i === shown - 1));
    notes.forEach(({ note }, i) => note.classList.toggle("on", i === shown));
    updateClockCards(true, forward);
    // Clear selection if the user stepped back before the selected event
    if (selected >= shown) selectEvent(-1);
  }

  function refresh() {
    button("restart").disabled = goal === 0 && !playing;
    button("back").disabled = goal === 0;
    button("next").disabled = goal === count && !playing;
    button("play").textContent = playing ? "Pause" : "Play";
  }

  // --- Move through time -------------------------------------------------

  function stop() {
    cancelAnimationFrame(frame);
    clearTimeout(restartTimer);
    playing = false;
  }

  // Call `move(milliseconds since the last frame)` until it returns false.
  function animate(move) {
    let before = performance.now();
    const tick = (time) => {
      if (!svg.isConnected) return;
      const again = move(Math.min(60, Math.max(0, time - before)));
      before = time;
      draw();
      if (again) frame = requestAnimationFrame(tick);
    };
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(tick);
  }

  function glide(target, duration, then) {
    const from = now;
    let passed = 0;
    animate((ms) => {
      passed += ms;
      const share = clamp(passed / duration);
      now = from + (target - from) * ease(share);
      if (share === 1) {
        now = target;
        if (then) then();
        return false;
      }
      return true;
    });
  }

  function goTo(n) {
    stop();
    const forward = n > goal;
    goal = Math.min(count, Math.max(0, n));
    refresh();
    glide(rest(goal), forward ? 1000 : 450);
  }

  function play() {
    playing = true;
    refresh();
    let passed = 0;
    animate((ms) => {
      passed += ms;
      // Slow down just after each event so it can be read, then flow on to
      // the next one. The motion never stops completely.
      const pace = 1 - 0.8 * Math.cos(2 * Math.PI * (now - 0.22));
      const average = 0.6;              // of the pace above: sqrt(1 - 0.8^2)
      now += ms / Number(find("select").value) * pace / average
        * clamp(0.15 + passed / 500);
      goal = Math.min(count, Math.max(0, Math.round(now + 0.7)));
      if (now < restEnd) {
        button("back").disabled = goal === 0;
        return true;
      }
      now = restEnd;
      goal = count;
      playing = false;
      refresh();
      return false;
    });
  }

  function togglePlay() {
    if (playing) {
      goTo(Math.max(shown, 0));         // settle on the current event
    } else if (now >= restEnd - 0.01) {
      stop();
      goal = 0;
      glide(rest(0), 600, () => {
        restartTimer = setTimeout(() => {
          if (goal === 0 && now === rest(0)) play();
        }, 250);
      });
      refresh();
    } else {
      play();
    }
  }

  button("restart").onclick = () => goTo(0);
  button("back").onclick = () => goTo(goal - 1);
  button("next").onclick = () => goTo(goal + 1);
  button("play").onclick = togglePlay;
  button("export").onclick = () => exportSvg(svg, title);

  root.querySelectorAll("[data-mode]").forEach((btn) => {
    btn.onclick = () => {
      mode = btn.dataset.mode;
      root.clockMode = mode;
      applyModeLabels();
      if (selected >= 0) updateInspect();
    };
  });

  slider.oninput = () => {
    const value = Number(slider.value);
    stop();
    now = value < 1 ? value * 0.9 - 0.6 : value - 0.7;
    goal = Math.round(value);
    refresh();
    draw();
  };
  slider.onchange = () => glide(rest(goal), 250);

  root.onkeydown = (event) => {
    const tag = event.target.tagName;
    if (tag === "SELECT") return;
    if (event.key === "Escape" && selected !== -1) {
      event.preventDefault();
      selectEvent(-1);
      return;
    }
    if (event.key === "ArrowRight" || event.key === "ArrowUp") {
      event.preventDefault();
      goTo(goal + 1);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowDown") {
      event.preventDefault();
      goTo(goal - 1);
    } else if (event.key === " " && tag !== "BUTTON"
        && event.target.getAttribute("role") !== "button") {
      event.preventDefault();
      togglePlay();
    }
  };

  refresh();
  applyModeLabels();
  updateInspect();
  return stop;
}

// Streamlit calls this when the page opens and after every change. Rebuild
// only for a different run, so other changes do not interrupt the animation.
export default function ({ data, parentElement }) {
  const root = parentElement.querySelector(".player");
  const run = JSON.stringify(data);
  if (root.run === run) return;
  if (root.stop) root.stop();
  root.run = run;
  root.stop = build(root, data);
}
