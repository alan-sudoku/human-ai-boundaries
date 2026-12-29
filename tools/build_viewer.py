#!/usr/bin/env python3
"""Build a self-contained offline interactive HTML graph viewer from a proseDAG JSON export.

Usage:
    python3 tools/build_viewer.py
    python3 tools/build_viewer.py --input dist/graph.json --out dist/graph.html
    python3 tools/build_viewer.py --json-only --out dist/graph.html
    python3 tools/build_viewer.py --prosedag-cmd "python3 /path/to/prosedag_cli.py" --out dist/graph.html
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shlex
import subprocess
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = pathlib.Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import eval_gates  # noqa: E402

_NODE_DECL_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*(?:Claim|Gate|Attack|Rebuttal|Sub-question|Evidence)\b"
)
_HEADING_RE = re.compile(r"^\s*#{1,6}\s+")


def escape_json_for_html_script(payload: Any) -> str:
    """Serialize payload to JSON safe for embedding inside <script type='application/json'>."""
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _normalize_source_file(source_file: str, repo_root: pathlib.Path) -> str:
    """Normalize repo-internal absolute paths to POSIX repo-relative paths."""
    if not source_file:
        return ""
    try:
        root_resolved = repo_root.resolve()
        raw_path = pathlib.Path(source_file)
        candidate = (raw_path if raw_path.is_absolute() else (root_resolved / raw_path)).resolve()
        if candidate.is_relative_to(root_resolved):
            return candidate.relative_to(root_resolved).as_posix()
    except (OSError, ValueError):
        pass
    return source_file


def _extract_node_prose(
    source_file: str | None,
    line_num: int | None,
    lead_sentence: str,
    repo_root: pathlib.Path,
    file_cache: dict[pathlib.Path, list[str] | None],
) -> str:
    """Read full node prose from source_file starting at line_num, safely contained in repo_root."""
    if not source_file or not isinstance(line_num, int) or isinstance(line_num, bool) or line_num < 1:
        return lead_sentence

    try:
        root_resolved = repo_root.resolve()
        candidate = (root_resolved / source_file).resolve()
        if not candidate.is_relative_to(root_resolved):
            return lead_sentence
    except (OSError, ValueError):
        return lead_sentence

    if candidate not in file_cache:
        try:
            file_cache[candidate] = (
                candidate.read_text(encoding="utf-8").splitlines()
                if candidate.is_file()
                else None
            )
        except (OSError, UnicodeDecodeError):
            file_cache[candidate] = None

    lines = file_cache[candidate]
    if not lines or line_num > len(lines):
        return lead_sentence

    start_idx = line_num - 1
    captured: list[str] = [lines[start_idx]]
    for idx in range(start_idx + 1, len(lines)):
        current = lines[idx]
        if _NODE_DECL_RE.match(current) or _HEADING_RE.match(current):
            break
        captured.append(current)

    # Strip trailing blank lines and normalize common indentation on continuation lines.
    while captured and not captured[-1].strip():
        captured.pop()
    if len(captured) == 1:
        return captured[0].strip() or lead_sentence

    # Keep the declaration line trimmed, strip metadata/edge blockquote lines only if desired?
    # Keeping them makes the full source transparent; just dedent continuation lines cleanly.
    head = captured[0].strip()
    rest = captured[1:]
    non_empty_indents = [len(ln) - len(ln.lstrip(" ")) for ln in rest if ln.strip()]
    min_indent = min(non_empty_indents) if non_empty_indents else 0
    dedented_rest = [ln[min_indent:] if len(ln) >= min_indent else ln.lstrip(" ") for ln in rest]
    prose = "\n".join([head, *dedented_rest]).strip()
    return prose or lead_sentence


def enrich_graph(
    data: dict[str, Any],
    *,
    json_only: bool = False,
    repo_root: pathlib.Path = REPO_ROOT,
) -> dict[str, Any]:
    """Normalize proseDAG export JSON and enrich nodes with live Issue #24 gate metrics."""
    if not isinstance(data, dict):
        raise ValueError("Invalid graph JSON: top-level value must be an object.")
    raw_nodes = data.get("nodes", [])
    if not isinstance(raw_nodes, list):
        raise ValueError("Invalid graph JSON: 'nodes' must be a list.")
    attrs = data.get("attrs", {})
    if not isinstance(attrs, dict):
        raise ValueError("Invalid graph JSON: 'attrs' must be an object.")
    raw_edges = data.get("edges", [])
    if not isinstance(raw_edges, list):
        raise ValueError("Invalid graph JSON: 'edges' must be a list.")

    # Deduplicate canonical node IDs while preserving export order. Never iterate attrs.keys().
    seen_nodes: set[str] = set()
    node_ids: list[str] = []
    for nid in raw_nodes:
        if isinstance(nid, str) and nid not in seen_nodes:
            seen_nodes.add(nid)
            node_ids.append(nid)

    node_set = set(node_ids)

    # Evaluate live gate survivability and epistemic states.
    gate_report = eval_gates.evaluate_graph(
        {"nodes": node_ids, "attrs": attrs, "edges": raw_edges}
    )
    gates_by_alias = {g["gate"]: g for g in gate_report.get("gates", [])}
    attacks_by_alias = {a["attack"]: a for a in gate_report.get("attacks", [])}

    alias_to_id: dict[str, str] = {}
    for nid in node_ids:
        info = attrs.get(nid, {}) if isinstance(attrs.get(nid), dict) else {}
        aliases = info.get("aliases") or []
        if isinstance(aliases, list):
            for alias in aliases:
                if isinstance(alias, str) and alias:
                    alias_to_id[alias] = nid

    # Filter edges: guard against malformed non-3-tuples and dangling node IDs.
    edges: list[dict[str, str]] = []
    for edge in raw_edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 3:
            continue
        src, dst, rel = edge
        if not (isinstance(src, str) and isinstance(dst, str) and isinstance(rel, str)):
            continue
        if src not in node_set or dst not in node_set:
            continue
        edges.append({"source": src, "target": dst, "relation": rel})

    file_cache: dict[pathlib.Path, list[str] | None] = {}
    nodes: list[dict[str, Any]] = []
    modules_set: set[str] = set()

    for nid in node_ids:
        info = attrs.get(nid, {}) if isinstance(attrs.get(nid), dict) else {}
        raw_aliases = info.get("aliases")
        aliases = [a for a in raw_aliases if isinstance(a, str)] if isinstance(raw_aliases, list) else []
        alias = eval_gates.primary_alias(nid, attrs)
        ntype = str(info.get("type") or "Unknown")
        topic = str(info.get("topic") or alias)
        lead_sentence = str(info.get("lead_sentence") or "")
        raw_source = info.get("source_file")
        source_file = _normalize_source_file(raw_source, repo_root) if isinstance(raw_source, str) else ""
        raw_line = info.get("line")
        line_num = (
            raw_line
            if isinstance(raw_line, int) and not isinstance(raw_line, bool) and raw_line >= 1
            else None
        )
        metadata = info.get("metadata") if isinstance(info.get("metadata"), dict) else {}
        parent_id = info.get("parent_id") if isinstance(info.get("parent_id"), str) and info.get("parent_id") in node_set else None
        raw_children = info.get("children_ids")
        children_ids = (
            [c for c in raw_children if isinstance(c, str) and c in node_set]
            if isinstance(raw_children, list)
            else []
        )

        if source_file:
            modules_set.add(source_file)

        if json_only:
            prose = lead_sentence
        else:
            prose = _extract_node_prose(source_file, line_num, lead_sentence, repo_root, file_cache)

        node_obj: dict[str, Any] = {
            "id": nid,
            "alias": alias,
            "aliases": aliases,
            "type": ntype,
            "qualifier": info.get("qualifier"),
            "topic": topic,
            "lead_sentence": lead_sentence,
            "prose": prose,
            "source_file": source_file,
            "line": line_num,
            "metadata": metadata,
            "parent_id": parent_id,
            "children_ids": children_ids,
        }

        if ntype == "Gate" and alias in gates_by_alias:
            g = gates_by_alias[alias]
            node_obj["epistemic_state"] = g["epistemic_state"]
            node_obj["survives"] = g["survives"]
            node_obj["gate_role"] = g["role"]
            node_obj["active_refuters"] = g["active_refuters"]
            node_obj["neutralized_refuters"] = g["neutralized_refuters"]
            node_obj["open_oqs"] = g["open_oqs"]
            node_obj["evidence_count"] = g["evidence_count"]
            node_obj["surviving_evidence_count"] = g["surviving_evidence_count"]
            node_obj["parent_evidence_count"] = g["parent_evidence_count"]
            node_obj["defeated_evidence_count"] = g["defeated_evidence_count"]
            node_obj["reason"] = g["reason"]
            node_obj["parent_alias"] = g["parent"]
            node_obj["parent_survives"] = g["parent_survives"]
            node_obj["parent_reason"] = g["parent_reason"]

        if ntype == "Attack" and alias in attacks_by_alias:
            a = attacks_by_alias[alias]
            node_obj["active_threat"] = a["active_threat"]
            node_obj["attack_status"] = "ACTIVE THREAT" if a["active_threat"] else "NEUTRALIZED"
            node_obj["reason"] = a["reason"]
            node_obj["targets"] = a["targets"]

        nodes.append(node_obj)

    sorted_modules = sorted(modules_set)
    core_modules = [m for m in sorted_modules if m.startswith("core/")]
    attack_modules = [m for m in sorted_modules if m.startswith("attacks/")]
    other_modules = [m for m in sorted_modules if m not in core_modules and m not in attack_modules]

    return {
        "summary": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "unscoped_open_oqs": gate_report.get("unscoped_open_oqs", []),
            "json_only": json_only,
            "modules": core_modules + attack_modules + other_modules,
            "core_modules": core_modules,
            "attack_modules": attack_modules,
            "other_modules": other_modules,
        },
        "alias_to_id": alias_to_id,
        "nodes": nodes,
        "edges": edges,
    }


def render_html(graph_payload: dict[str, Any]) -> str:
    """Render a zero-dependency single-file interactive HTML graph viewer."""
    safe_json = escape_json_for_html_script(graph_payload)
    total_nodes = graph_payload["summary"]["total_nodes"]
    total_edges = graph_payload["summary"]["total_edges"]

    html_template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Human–AI Boundaries — Interactive Graph Viewer</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #111827;
    --panel-2: #1e293b;
    --border: #334155;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    width: 100%;
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-sans);
    overflow: hidden;
  }
  .app {
    display: flex;
    flex-direction: column;
    height: 100vh;
    width: 100vw;
  }
  header.topbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    z-index: 20;
  }
  .brand {
    display: flex;
    flex-direction: column;
    margin-right: 8px;
  }
  .brand h1 {
    margin: 0;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.01em;
    color: #f8fafc;
  }
  .brand .stats {
    font-size: 11px;
    color: var(--muted);
    font-family: var(--font-mono);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    flex: 1;
  }
  .controls select,
  .controls input[type="search"],
  .controls button {
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
    font-family: var(--font-sans);
  }
  .controls input[type="search"] {
    min-width: 185px;
    flex: 1;
    max-width: 280px;
  }
  .controls button {
    cursor: pointer;
    font-weight: 600;
  }
  .controls button:hover {
    border-color: var(--accent);
    color: #ffffff;
  }
  label.toggle {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: var(--text);
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 4px 8px;
    cursor: pointer;
    user-select: none;
  }
  .zoom-group {
    display: inline-flex;
    gap: 4px;
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px 14px;
    padding: 6px 14px;
    background: #0b1220;
    border-bottom: 1px solid var(--border);
    font-size: 11px;
    color: var(--muted);
  }
  .legend-item {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    white-space: nowrap;
  }
  .swatch {
    width: 10px;
    height: 10px;
    border-radius: 3px;
    display: inline-block;
    border: 1px solid rgba(255,255,255,0.22);
  }
  .line-swatch {
    width: 16px;
    height: 0;
    border-top: 2px solid;
    display: inline-block;
  }
  .workspace {
    display: flex;
    flex: 1;
    min-height: 0;
    position: relative;
  }
  .canvas-wrap {
    flex: 1;
    position: relative;
    overflow: hidden;
    background:
      radial-gradient(circle at 1px 1px, rgba(148,163,184,0.12) 1px, transparent 0) 0 0 / 24px 24px,
      var(--bg);
    cursor: grab;
  }
  .canvas-wrap.dragging {
    cursor: grabbing;
  }
  svg#graph-svg {
    width: 100%;
    height: 100%;
    display: block;
    user-select: none;
  }
  .lane-bg {
    fill: rgba(30, 41, 59, 0.36);
    stroke: #334155;
    stroke-width: 1;
    rx: 10;
  }
  .lane-attack {
    fill: rgba(127, 29, 29, 0.14);
    stroke: #7f1d1d;
  }
  .lane-title {
    fill: #cbd5e1;
    font-size: 12px;
    font-weight: 700;
    font-family: var(--font-mono);
  }
  .node-group {
    cursor: pointer;
    transition: opacity 0.15s ease;
  }
  .node-group.dimmed {
    opacity: 0.16;
  }
  .node-group.selected .node-rect {
    stroke: #f8fafc;
    stroke-width: 2.8;
    filter: drop-shadow(0 0 6px rgba(56,189,248,0.65));
  }
  .node-rect {
    rx: 7;
    stroke-width: 1.6;
  }
  .node-alias {
    fill: #f8fafc;
    font-size: 11px;
    font-weight: 700;
    font-family: var(--font-mono);
  }
  .node-topic {
    fill: #e2e8f0;
    font-size: 10.5px;
    font-family: var(--font-sans);
  }
  .node-badge {
    fill: rgba(255,255,255,0.88);
    font-size: 9px;
    font-weight: 700;
    font-family: var(--font-mono);
  }
  .edge-path {
    fill: none;
    stroke-width: 1.6;
    opacity: 0.72;
    transition: opacity 0.15s ease, stroke-width 0.15s ease;
  }
  .edge-path.dimmed {
    opacity: 0.08;
  }
  .edge-path.highlighted {
    opacity: 1;
    stroke-width: 2.8;
  }
  aside.drawer {
    width: 390px;
    max-width: 44vw;
    background: var(--panel);
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    min-height: 0;
    z-index: 15;
  }
  aside.drawer.hidden {
    display: none;
  }
  .drawer-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
  }
  .drawer-title-wrap {
    min-width: 0;
  }
  .drawer-alias {
    font-family: var(--font-mono);
    font-size: 14px;
    font-weight: 700;
    color: var(--accent);
    word-break: break-word;
  }
  .drawer-topic {
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
    margin-top: 2px;
  }
  .drawer-id {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--muted);
    margin-top: 2px;
    word-break: break-all;
  }
  .drawer-close {
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 3px 8px;
    cursor: pointer;
    font-size: 12px;
  }
  .drawer-body {
    flex: 1;
    overflow-y: auto;
    padding: 12px 14px 20px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .badge {
    font-size: 10.5px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--panel-2);
    color: var(--text);
    font-family: var(--font-mono);
  }
  .section-box {
    background: #0b1220;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 9px 11px;
  }
  .section-box h3 {
    margin: 0 0 6px;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }
  .kv-row {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    font-size: 12px;
    padding: 2px 0;
  }
  .kv-key { color: var(--muted); }
  .kv-val {
    color: #f8fafc;
    font-family: var(--font-mono);
    font-size: 11.5px;
    text-align: right;
    word-break: break-word;
  }
  .prose-text {
    font-size: 12.5px;
    line-height: 1.5;
    white-space: pre-wrap;
    color: #e2e8f0;
    margin: 0;
    word-break: break-word;
  }
  .edge-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .edge-btn {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    width: 100%;
    text-align: left;
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 8px;
    color: var(--text);
    cursor: pointer;
    font-size: 11.5px;
  }
  .edge-btn:hover {
    border-color: var(--accent);
  }
  .edge-rel {
    font-family: var(--font-mono);
    font-size: 10px;
    padding: 1px 5px;
    border-radius: 4px;
    color: #f8fafc;
    flex-shrink: 0;
  }
  .edge-target {
    font-family: var(--font-mono);
    font-weight: 700;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    flex: 1;
  }
  .empty-state {
    font-size: 12px;
    color: var(--muted);
    font-style: italic;
  }
  .hud {
    position: absolute;
    left: 12px;
    bottom: 12px;
    background: rgba(17, 24, 39, 0.9);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 11px;
    font-family: var(--font-mono);
    color: var(--muted);
    pointer-events: none;
  }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <h1>Human–AI Boundaries Graph Viewer</h1>
      <div class="stats" id="header-stats">__TOTAL_NODES__ nodes · __TOTAL_EDGES__ edges</div>
    </div>
    <div class="controls">
      <select id="module-filter" title="Filter by module">
        <option value="__ALL__">All modules</option>
        <option value="__CORE__">Core only</option>
        <option value="__ATTACKS__">Attacks only</option>
      </select>
      <select id="attack-isolator" title="Isolate adversarial counter-model">
        <option value="">Isolate attack: None</option>
      </select>
      <input id="search-input" type="search" placeholder="Search alias, ID, topic, prose...">
      <label class="toggle" title="Toggle leaf @OQ-* and @EV-* nodes">
        <input id="toggle-leaves" type="checkbox">
        <span>Show @OQ-* / @EV-*</span>
      </label>
      <div class="zoom-group">
        <button id="zoom-out" type="button" title="Zoom out">−</button>
        <button id="zoom-in" type="button" title="Zoom in">+</button>
        <button id="fit-btn" type="button" title="Fit graph to view">Fit</button>
      </div>
    </div>
  </header>

  <div class="legend" id="legend-bar">
    <span class="legend-item"><span class="swatch" style="background:#991b1b"></span>FALSIFIED</span>
    <span class="legend-item"><span class="swatch" style="background:#dc2626"></span>DEFEATED</span>
    <span class="legend-item"><span class="swatch" style="background:#475569"></span>PRUNED</span>
    <span class="legend-item"><span class="swatch" style="background:#d97706"></span>CONTESTED</span>
    <span class="legend-item"><span class="swatch" style="background:#0f766e"></span>UNCONTESTED</span>
    <span class="legend-item"><span class="swatch" style="background:#4f46e5"></span>PROVISIONAL</span>
    <span class="legend-item"><span class="swatch" style="background:#059669"></span>WITHSTOOD</span>
    <span class="legend-item"><span class="swatch" style="background:#ef4444"></span>ACTIVE THREAT</span>
    <span class="legend-item"><span class="swatch" style="background:#334155"></span>NEUTRALIZED</span>
    <span class="legend-item"><span class="line-swatch" style="border-color:#64748b"></span>depends_on</span>
    <span class="legend-item"><span class="line-swatch" style="border-color:#f87171"></span>refutes</span>
    <span class="legend-item"><span class="line-swatch" style="border-color:#fbbf24"></span>probed_by</span>
    <span class="legend-item"><span class="line-swatch" style="border-color:#34d399"></span>supported_by</span>
  </div>

  <div class="workspace">
    <div class="canvas-wrap" id="canvas-wrap">
      <svg id="graph-svg" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="arrow-depends_on" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
          </marker>
          <marker id="arrow-refutes" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#f87171"/>
          </marker>
          <marker id="arrow-probed_by" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24"/>
          </marker>
          <marker id="arrow-supported_by" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399"/>
          </marker>
        </defs>
        <g id="viewport">
          <g id="lanes-layer"></g>
          <g id="edges-layer"></g>
          <g id="nodes-layer"></g>
        </g>
      </svg>
      <div class="hud" id="hud">Drag to pan · Scroll to zoom · Click any node to inspect</div>
    </div>

    <aside class="drawer hidden" id="drawer">
      <div class="drawer-header">
        <div class="drawer-title-wrap">
          <div class="drawer-alias" id="d-alias"></div>
          <div class="drawer-topic" id="d-topic"></div>
          <div class="drawer-id" id="d-id"></div>
        </div>
        <button class="drawer-close" id="drawer-close" type="button">Close</button>
      </div>
      <div class="drawer-body" id="drawer-body"></div>
    </aside>
  </div>
</div>

<script id="graph-data" type="application/json">__GRAPH_JSON__</script>
<script>
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const NODE_W = 206;
  const NODE_H = 56;
  const H_GAP = 22;
  const V_GAP = 26;
  const LANE_PAD_X = 16;
  const LANE_PAD_TOP = 32;
  const LANE_PAD_BOTTOM = 16;
  const LANE_GAP = 28;
  const BAND_GAP = 48;

  const rawData = JSON.parse(document.getElementById("graph-data").textContent);
  const allNodes = rawData.nodes || [];
  const allEdges = rawData.edges || [];
  const aliasToId = rawData.alias_to_id || {};
  const summary = rawData.summary || {};

  const nodeById = new Map();
  for (const n of allNodes) nodeById.set(n.id, n);

  const outgoingBy = new Map();
  const incomingBy = new Map();
  for (const n of allNodes) {
    outgoingBy.set(n.id, []);
    incomingBy.set(n.id, []);
  }
  for (const e of allEdges) {
    if (outgoingBy.has(e.source)) outgoingBy.get(e.source).push(e);
    if (incomingBy.has(e.target)) incomingBy.get(e.target).push(e);
  }

  const STATE_COLORS = {
    FALSIFIED:   { fill: "#450a0a", stroke: "#ef4444" },
    DEFEATED:    { fill: "#7f1d1d", stroke: "#f87171" },
    PRUNED:      { fill: "#1f2937", stroke: "#6b7280" },
    CONTESTED:   { fill: "#78350f", stroke: "#f59e0b" },
    UNCONTESTED: { fill: "#115e59", stroke: "#2dd4bf" },
    PROVISIONAL: { fill: "#312e81", stroke: "#818cf8" },
    WITHSTOOD:   { fill: "#064e3b", stroke: "#34d399" }
  };

  const TYPE_COLORS = {
    Claim:        { fill: "#1e293b", stroke: "#60a5fa" },
    Rebuttal:     { fill: "#172554", stroke: "#38bdf8" },
    "Sub-question": { fill: "#422006", stroke: "#fbbf24" },
    Evidence:     { fill: "#052e16", stroke: "#4ade80" },
    Gate:         { fill: "#312e81", stroke: "#818cf8" },
    Attack:       { fill: "#7f1d1d", stroke: "#ef4444" }
  };

  const EDGE_COLORS = {
    depends_on:   "#64748b",
    refutes:      "#f87171",
    probed_by:    "#fbbf24",
    supported_by: "#34d399"
  };

  function getNodeColors(n) {
    if (n.type === "Gate" && n.epistemic_state && STATE_COLORS[n.epistemic_state]) {
      return STATE_COLORS[n.epistemic_state];
    }
    if (n.type === "Attack") {
      return n.active_threat
        ? { fill: "#7f1d1d", stroke: "#ef4444" }
        : { fill: "#1e293b", stroke: "#64748b" };
    }
    return TYPE_COLORS[n.type] || { fill: "#1e293b", stroke: "#94a3b8" };
  }

  function isLeafNode(n) {
    return n.type === "Sub-question" || n.type === "Evidence";
  }

  function truncateText(str, maxLen) {
    const s = String(str || "");
    return s.length > maxLen ? s.slice(0, maxLen - 1) + "…" : s;
  }

  function svgEl(tag, attrs) {
    const el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    }
    return el;
  }

  // UI elements
  const moduleFilterEl = document.getElementById("module-filter");
  const attackIsolatorEl = document.getElementById("attack-isolator");
  const searchInputEl = document.getElementById("search-input");
  const toggleLeavesEl = document.getElementById("toggle-leaves");
  const headerStatsEl = document.getElementById("header-stats");
  const hudEl = document.getElementById("hud");
  const canvasWrapEl = document.getElementById("canvas-wrap");
  const svgElRoot = document.getElementById("graph-svg");
  const viewportEl = document.getElementById("viewport");
  const lanesLayerEl = document.getElementById("lanes-layer");
  const edgesLayerEl = document.getElementById("edges-layer");
  const nodesLayerEl = document.getElementById("nodes-layer");
  const drawerEl = document.getElementById("drawer");
  const drawerBodyEl = document.getElementById("drawer-body");

  // Populate module dropdown
  for (const mod of summary.modules || []) {
    const opt = document.createElement("option");
    opt.value = mod;
    opt.textContent = mod;
    moduleFilterEl.appendChild(opt);
  }

  // Populate adversarial counter-model isolator dropdown
  const attackNodes = allNodes
    .filter((n) => n.type === "Attack")
    .sort((a, b) => a.alias.localeCompare(b.alias));
  for (const atk of attackNodes) {
    const opt = document.createElement("option");
    opt.value = atk.id;
    const statusLabel = atk.active_threat ? "ACTIVE" : "NEUTRALIZED";
    opt.textContent = atk.alias + " (" + statusLabel + ") — " + truncateText(atk.topic, 26);
    attackIsolatorEl.appendChild(opt);
  }

  let selectedNodeId = null;
  let currentPositions = new Map();
  let currentBounds = { width: 1000, height: 600 };
  let transform = { x: 20, y: 20, scale: 1 };

  function applyTransform() {
    viewportEl.setAttribute(
      "transform",
      "translate(" + transform.x + "," + transform.y + ") scale(" + transform.scale + ")"
    );
  }

  function computeIsolatedSet(attackId) {
    const keep = new Set();
    if (!attackId || !nodeById.has(attackId)) return null;
    keep.add(attackId);

    // 1. Attack descendants (via children_ids)
    const stack = [attackId];
    while (stack.length > 0) {
      const cur = stack.pop();
      const n = nodeById.get(cur);
      if (!n) continue;
      for (const cid of n.children_ids || []) {
        if (!keep.has(cid) && nodeById.has(cid)) {
          keep.add(cid);
          stack.push(cid);
        }
      }
    }

    // 2. Refutes targets of attack + its descendants, plus immediate connected gates/claims/rebuttals
    const seed = Array.from(keep);
    for (const id of seed) {
      for (const e of outgoingBy.get(id) || []) {
        if (e.relation === "refutes" || e.relation === "depends_on") {
          keep.add(e.target);
          const tgt = nodeById.get(e.target);
          if (tgt && tgt.parent_id) keep.add(tgt.parent_id);
          if (tgt) {
            for (const cid of tgt.children_ids || []) {
              const ch = nodeById.get(cid);
              if (ch && ch.type === "Gate") keep.add(cid);
            }
          }
        }
      }
      for (const e of incomingBy.get(id) || []) {
        if (e.relation === "refutes") {
          keep.add(e.source);
        }
      }
    }
    return keep;
  }

  function getVisibleNodeSet() {
    const modVal = moduleFilterEl.value;
    const atkId = attackIsolatorEl.value;
    const showLeaves = toggleLeavesEl.checked;
    const isoSet = atkId ? computeIsolatedSet(atkId) : null;

    const visible = new Set();
    for (const n of allNodes) {
      if (!showLeaves && isLeafNode(n)) continue;
      if (isoSet && !isoSet.has(n.id)) continue;
      if (modVal === "__CORE__" && !n.source_file.startsWith("core/")) continue;
      if (modVal === "__ATTACKS__" && !n.source_file.startsWith("attacks/")) continue;
      if (
        modVal !== "__ALL__" &&
        modVal !== "__CORE__" &&
        modVal !== "__ATTACKS__" &&
        n.source_file !== modVal
      ) {
        continue;
      }
      visible.add(n.id);
    }
    return visible;
  }

  function getSearchMatches(visibleSet) {
    const q = searchInputEl.value.trim().toLowerCase();
    if (!q) return null;

    const matches = new Set();
    // Direct alias lookup (case-insensitive)
    for (const [alias, id] of Object.entries(aliasToId)) {
      if (alias.toLowerCase().includes(q) && visibleSet.has(id)) {
        matches.add(id);
      }
    }
    for (const id of visibleSet) {
      const n = nodeById.get(id);
      if (!n) continue;
      const hay = (
        n.alias + " " + n.id + " " + n.topic + " " + n.prose + " " + n.source_file
      ).toLowerCase();
      if (hay.includes(q)) matches.add(id);
    }
    return matches;
  }

  function layoutModuleNodes(modNodes) {
    const localSet = new Set(modNodes.map((n) => n.id));
    const depthMemo = new Map();

    function getDepth(nid, stack) {
      if (depthMemo.has(nid)) return depthMemo.get(nid);
      if (stack.has(nid)) return 0;
      const n = nodeById.get(nid);
      if (!n || !n.parent_id || !localSet.has(n.parent_id)) {
        depthMemo.set(nid, 0);
        return 0;
      }
      stack.add(nid);
      const d = getDepth(n.parent_id, stack) + 1;
      stack.delete(nid);
      depthMemo.set(nid, d);
      return d;
    }

    const byDepth = new Map();
    for (const n of modNodes) {
      const d = getDepth(n.id, new Set());
      if (!byDepth.has(d)) byDepth.set(d, []);
      byDepth.get(d).push(n);
    }

    const sortedDepths = Array.from(byDepth.keys()).sort((a, b) => a - b);
    let maxRowWidth = NODE_W;
    const localPos = new Map();

    for (const d of sortedDepths) {
      const row = byDepth.get(d);
      row.sort((a, b) => {
        if (a.type !== b.type) {
          const order = { Attack: 0, Claim: 1, Gate: 2, Rebuttal: 3, Evidence: 4, "Sub-question": 5 };
          const oa = order[a.type] ?? 9;
          const ob = order[b.type] ?? 9;
          if (oa !== ob) return oa - ob;
        }
        return (a.line || 0) - (b.line || 0) || a.alias.localeCompare(b.alias);
      });
      const rowW = row.length * NODE_W + Math.max(0, row.length - 1) * H_GAP;
      if (rowW > maxRowWidth) maxRowWidth = rowW;
    }

    const laneW = Math.max(NODE_W + LANE_PAD_X * 2, maxRowWidth + LANE_PAD_X * 2);
    let curY = LANE_PAD_TOP;
    for (const d of sortedDepths) {
      const row = byDepth.get(d);
      const rowW = row.length * NODE_W + Math.max(0, row.length - 1) * H_GAP;
      let curX = (laneW - rowW) / 2;
      for (const n of row) {
        localPos.set(n.id, { x: curX, y: curY });
        curX += NODE_W + H_GAP;
      }
      curY += NODE_H + V_GAP;
    }
    const laneH = curY - V_GAP + LANE_PAD_BOTTOM;
    return { width: laneW, height: laneH, positions: localPos };
  }

  function renderGraph() {
    while (lanesLayerEl.firstChild) lanesLayerEl.removeChild(lanesLayerEl.firstChild);
    while (edgesLayerEl.firstChild) edgesLayerEl.removeChild(edgesLayerEl.firstChild);
    while (nodesLayerEl.firstChild) nodesLayerEl.removeChild(nodesLayerEl.firstChild);

    const visibleSet = getVisibleNodeSet();
    const searchMatches = getSearchMatches(visibleSet);

    const grouped = new Map();
    for (const id of visibleSet) {
      const n = nodeById.get(id);
      const sf = n.source_file || "other";
      if (!grouped.has(sf)) grouped.set(sf, []);
      grouped.get(sf).push(n);
    }

    const coreKeys = Array.from(grouped.keys()).filter((k) => k.startsWith("core/")).sort();
    const attackKeys = Array.from(grouped.keys()).filter((k) => k.startsWith("attacks/")).sort();
    const otherKeys = Array.from(grouped.keys())
      .filter((k) => !k.startsWith("core/") && !k.startsWith("attacks/"))
      .sort();

    currentPositions = new Map();
    const lanes = [];

    function placeBand(keys, startY, isAttackBand) {
      let curX = 24;
      let maxH = 0;
      for (const k of keys) {
        const lay = layoutModuleNodes(grouped.get(k));
        lanes.push({
          title: k,
          x: curX,
          y: startY,
          width: lay.width,
          height: lay.height,
          isAttack: isAttackBand
        });
        for (const [id, p] of lay.positions.entries()) {
          currentPositions.set(id, { x: curX + p.x, y: startY + p.y });
        }
        curX += lay.width + LANE_GAP;
        if (lay.height > maxH) maxH = lay.height;
      }
      return { maxX: curX - LANE_GAP + 24, nextY: keys.length ? startY + maxH + BAND_GAP : startY };
    }

    const coreBand = placeBand(coreKeys, 24, false);
    const otherBand = placeBand(otherKeys, coreBand.nextY, false);
    const atkBand = placeBand(attackKeys, otherBand.nextY, true);

    currentBounds = {
      width: Math.max(coreBand.maxX, otherBand.maxX, atkBand.maxX, 400),
      height: Math.max(atkBand.nextY - BAND_GAP + 24, 300)
    };

    // Draw lanes
    for (const ln of lanes) {
      lanesLayerEl.appendChild(
        svgEl("rect", {
          x: ln.x,
          y: ln.y,
          width: ln.width,
          height: ln.height,
          class: ln.isAttack ? "lane-bg lane-attack" : "lane-bg"
        })
      );
      const t = svgEl("text", {
        x: ln.x + 12,
        y: ln.y + 19,
        class: "lane-title"
      });
      t.textContent = ln.title;
      lanesLayerEl.appendChild(t);
    }

    // Draw edges
    const visibleEdges = allEdges.filter((e) => visibleSet.has(e.source) && visibleSet.has(e.target));
    const connectedToSelected = new Set();
    if (selectedNodeId && visibleSet.has(selectedNodeId)) {
      connectedToSelected.add(selectedNodeId);
      for (const e of visibleEdges) {
        if (e.source === selectedNodeId) connectedToSelected.add(e.target);
        if (e.target === selectedNodeId) connectedToSelected.add(e.source);
      }
    }

    for (const e of visibleEdges) {
      const p1 = currentPositions.get(e.source);
      const p2 = currentPositions.get(e.target);
      if (!p1 || !p2) continue;

      const x1 = p1.x + NODE_W / 2;
      const y1 = p1.y + NODE_H;
      const x2 = p2.x + NODE_W / 2;
      const y2 = p2.y;

      let d;
      if (Math.abs(p1.y - p2.y) < 10) {
        // Same row arc
        const sy = p1.y + NODE_H / 2;
        const ey = p2.y + NODE_H / 2;
        const sx = p1.x < p2.x ? p1.x + NODE_W : p1.x;
        const ex = p1.x < p2.x ? p2.x : p2.x + NODE_W;
        const mx = (sx + ex) / 2;
        d = "M " + sx + " " + sy + " Q " + mx + " " + (sy - 36) + " " + ex + " " + ey;
      } else if (p1.y < p2.y) {
        const dy = Math.max(30, (y2 - y1) * 0.45);
        d = "M " + x1 + " " + y1 + " C " + x1 + " " + (y1 + dy) + ", " + x2 + " " + (y2 - dy) + ", " + x2 + " " + y2;
      } else {
        // Upward edge (e.g. attack -> core)
        const sy = p1.y;
        const ey = p2.y + NODE_H;
        const dy = Math.max(40, (sy - ey) * 0.42);
        const curveX = (x1 === x2 ? 50 : 0);
        d = "M " + x1 + " " + sy + " C " + (x1 + curveX) + " " + (sy - dy) + ", " + (x2 + curveX) + " " + (ey + dy) + ", " + x2 + " " + ey;
      }

      const color = EDGE_COLORS[e.relation] || "#64748b";
      const classes = ["edge-path"];
      if (selectedNodeId && visibleSet.has(selectedNodeId)) {
        if (e.source === selectedNodeId || e.target === selectedNodeId) {
          classes.push("highlighted");
        } else {
          classes.push("dimmed");
        }
      } else if (searchMatches) {
        if (!searchMatches.has(e.source) && !searchMatches.has(e.target)) {
          classes.push("dimmed");
        }
      }

      const pathAttrs = {
        d,
        stroke: color,
        class: classes.join(" "),
        "marker-end": "url(#arrow-" + e.relation + ")"
      };
      if (e.relation === "refutes") pathAttrs["stroke-dasharray"] = "6,3";
      else if (e.relation === "probed_by") pathAttrs["stroke-dasharray"] = "2,3";
      edgesLayerEl.appendChild(svgEl("path", pathAttrs));
    }

    // Draw nodes
    for (const id of visibleSet) {
      const n = nodeById.get(id);
      const pos = currentPositions.get(id);
      if (!n || !pos) continue;

      const colors = getNodeColors(n);
      const classes = ["node-group"];
      if (id === selectedNodeId) classes.push("selected");
      if (searchMatches && !searchMatches.has(id)) {
        classes.push("dimmed");
      } else if (selectedNodeId && visibleSet.has(selectedNodeId) && !connectedToSelected.has(id)) {
        classes.push("dimmed");
      }

      const g = svgEl("g", {
        class: classes.join(" "),
        transform: "translate(" + pos.x + "," + pos.y + ")",
        "data-id": id
      });

      const rect = svgEl("rect", {
        width: NODE_W,
        height: NODE_H,
        fill: colors.fill,
        stroke: colors.stroke,
        class: "node-rect"
      });
      g.appendChild(rect);

      const aliasText = svgEl("text", { x: 9, y: 18, class: "node-alias" });
      aliasText.textContent = truncateText(n.alias, 18);
      g.appendChild(aliasText);

      let badgeStr = n.type;
      if (n.type === "Gate" && n.epistemic_state) badgeStr = n.epistemic_state;
      else if (n.type === "Attack" && n.attack_status) badgeStr = n.active_threat ? "ACTIVE" : "NEUTRAL";
      else if (n.qualifier) badgeStr = n.qualifier;

      const badgeText = svgEl("text", {
        x: NODE_W - 9,
        y: 17,
        "text-anchor": "end",
        class: "node-badge"
      });
      badgeText.textContent = truncateText(badgeStr, 12);
      g.appendChild(badgeText);

      const topicText = svgEl("text", { x: 9, y: 38, class: "node-topic" });
      topicText.textContent = truncateText(n.topic, 30);
      g.appendChild(topicText);

      g.addEventListener("click", (ev) => {
        ev.stopPropagation();
        selectNode(id, false);
      });

      nodesLayerEl.appendChild(g);
    }

    // Update header stats
    const unscopedCount = (summary.unscoped_open_oqs || []).length;
    headerStatsEl.textContent =
      visibleSet.size + "/" + allNodes.length + " nodes · " +
      visibleEdges.length + "/" + allEdges.length + " edges" +
      (unscopedCount ? " · " + unscopedCount + " unscoped OQs" : "");
    hudEl.textContent =
      "Drag to pan · Scroll to zoom · Click any node to inspect" +
      (searchMatches ? " · " + searchMatches.size + " search match(es)" : "");
  }

  function fitToView() {
    const rect = canvasWrapEl.getBoundingClientRect();
    const vw = Math.max(200, rect.width);
    const vh = Math.max(200, rect.height);
    const sx = (vw - 32) / currentBounds.width;
    const sy = (vh - 32) / currentBounds.height;
    const scale = Math.max(0.18, Math.min(1.15, Math.min(sx, sy)));
    transform.scale = scale;
    transform.x = (vw - currentBounds.width * scale) / 2;
    transform.y = Math.max(16, (vh - currentBounds.height * scale) / 2);
    applyTransform();
  }

  function focusNode(id) {
    const pos = currentPositions.get(id);
    if (!pos) return;
    const rect = canvasWrapEl.getBoundingClientRect();
    const cx = pos.x + NODE_W / 2;
    const cy = pos.y + NODE_H / 2;
    transform.scale = Math.max(transform.scale, 0.75);
    transform.x = rect.width / 2 - cx * transform.scale;
    transform.y = rect.height / 2 - cy * transform.scale;
    applyTransform();
  }

  function addSection(title) {
    const box = document.createElement("div");
    box.className = "section-box";
    const h = document.createElement("h3");
    h.textContent = title;
    box.appendChild(h);
    drawerBodyEl.appendChild(box);
    return box;
  }

  function addKv(box, key, val) {
    const row = document.createElement("div");
    row.className = "kv-row";
    const kEl = document.createElement("span");
    kEl.className = "kv-key";
    kEl.textContent = key;
    const vEl = document.createElement("span");
    vEl.className = "kv-val";
    vEl.textContent = val;
    row.appendChild(kEl);
    row.appendChild(vEl);
    box.appendChild(row);
  }

  function selectNode(id, shouldFocus) {
    const n = nodeById.get(id);
    if (!n) return;
    selectedNodeId = id;
    renderDrawer(n);
    renderGraph();
    if (shouldFocus) focusNode(id);
  }

  function renderDrawer(n) {
    drawerEl.classList.remove("hidden");
    document.getElementById("d-alias").textContent = n.alias;
    document.getElementById("d-topic").textContent = n.topic;
    document.getElementById("d-id").textContent = n.id;

    while (drawerBodyEl.firstChild) drawerBodyEl.removeChild(drawerBodyEl.firstChild);

    // Badges
    const badges = document.createElement("div");
    badges.className = "badges";
    const addBadge = (text, bg, border) => {
      const b = document.createElement("span");
      b.className = "badge";
      b.textContent = text;
      if (bg) b.style.background = bg;
      if (border) b.style.borderColor = border;
      badges.appendChild(b);
    };
    const colors = getNodeColors(n);
    addBadge(n.type, colors.fill, colors.stroke);
    if (n.qualifier) addBadge("qualifier: " + n.qualifier);
    if (n.type === "Gate" && n.epistemic_state) {
      addBadge(n.epistemic_state, colors.fill, colors.stroke);
    }
    if (n.type === "Attack" && n.attack_status) {
      addBadge(n.attack_status, colors.fill, colors.stroke);
    }
    for (const [mk, mv] of Object.entries(n.metadata || {})) {
      addBadge(mk + ": " + String(mv));
    }
    drawerBodyEl.appendChild(badges);

    // Source location
    const locBox = addSection("Source");
    addKv(locBox, "File", n.source_file ? n.source_file + (n.line ? ":" + n.line : "") : "—");
    if ((n.aliases || []).length > 1) {
      addKv(locBox, "Aliases", n.aliases.join(", "));
    }

    // Gate metrics
    if (n.type === "Gate") {
      const gBox = addSection("Gate Metrics");
      addKv(gBox, "epistemic_state", String(n.epistemic_state || "—"));
      addKv(gBox, "survives", String(n.survives));
      addKv(gBox, "role", String(n.gate_role || "support"));
      addKv(gBox, "reason", String(n.reason || "—"));
      addKv(gBox, "active_refuters", (n.active_refuters || []).join(", ") || "none");
      addKv(gBox, "neutralized_refuters", (n.neutralized_refuters || []).join(", ") || "none");
      addKv(gBox, "open_oqs", (n.open_oqs || []).join(", ") || "none");
      const evSurv = n.surviving_evidence_count ?? 0;
      const evTotal = n.evidence_count ?? 0;
      const evParent = n.parent_evidence_count ?? 0;
      const evDefeated = n.defeated_evidence_count ?? 0;
      addKv(gBox, "evidence (S/T)", evSurv + " / " + evTotal);
      if (evParent > 0 || evDefeated > 0) {
        addKv(gBox, "evidence_breakdown", "parent: " + evParent + ", defeated: " + evDefeated);
      }
      addKv(
        gBox,
        "parent",
        (n.parent_alias || "—") +
          (n.parent_survives === null || n.parent_survives === undefined
            ? ""
            : n.parent_survives
              ? " (SURVIVES)"
              : " (DEFEATED)")
      );
    }

    // Attack metrics
    if (n.type === "Attack") {
      const aBox = addSection("Counter-Model Status");
      addKv(aBox, "status", String(n.attack_status || "—"));
      addKv(aBox, "reason", String(n.reason || "—"));
      addKv(aBox, "targets", (n.targets || []).join(", ") || "none");
    }

    // Prose
    const proseBox = addSection("Prose");
    const p = document.createElement("p");
    p.className = "prose-text";
    p.textContent = n.prose || n.lead_sentence || "(no prose available)";
    proseBox.appendChild(p);

    // Outgoing & incoming edges
    const renderEdgeGroup = (title, edges, direction) => {
      const box = addSection(title + " (" + edges.length + ")");
      if (!edges.length) {
        const em = document.createElement("div");
        em.className = "empty-state";
        em.textContent = "None";
        box.appendChild(em);
        return;
      }
      const list = document.createElement("div");
      list.className = "edge-list";
      for (const e of edges) {
        const otherId = direction === "out" ? e.target : e.source;
        const other = nodeById.get(otherId);
        if (!other) continue;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "edge-btn";

        const relSpan = document.createElement("span");
        relSpan.className = "edge-rel";
        relSpan.style.background = EDGE_COLORS[e.relation] || "#475569";
        relSpan.textContent = e.relation;

        const targetSpan = document.createElement("span");
        targetSpan.className = "edge-target";
        targetSpan.textContent = other.alias + " · " + other.topic;

        btn.appendChild(relSpan);
        btn.appendChild(targetSpan);
        btn.addEventListener("click", () => {
          // Ensure target is visible if it's a leaf node
          if (isLeafNode(other) && !toggleLeavesEl.checked) {
            toggleLeavesEl.checked = true;
          }
          if (!currentPositions.has(otherId)) {
            moduleFilterEl.value = "__ALL__";
            attackIsolatorEl.value = "";
          }
          selectNode(otherId, true);
        });
        list.appendChild(btn);
      }
      box.appendChild(list);
    };

    renderEdgeGroup("Outgoing Edges", outgoingBy.get(n.id) || [], "out");
    renderEdgeGroup("Incoming Edges", incomingBy.get(n.id) || [], "in");
  }

  document.getElementById("drawer-close").addEventListener("click", () => {
    selectedNodeId = null;
    drawerEl.classList.add("hidden");
    renderGraph();
  });
  window.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && selectedNodeId !== null) {
      selectedNodeId = null;
      drawerEl.classList.add("hidden");
      renderGraph();
    }
  });

  // Pan & zoom
  let dragging = false;
  let dragStartX = 0;
  let dragStartY = 0;
  let originX = 0;
  let originY = 0;

  canvasWrapEl.addEventListener("mousedown", (ev) => {
    if (ev.button !== 0) return;
    dragging = true;
    dragStartX = ev.clientX;
    dragStartY = ev.clientY;
    originX = transform.x;
    originY = transform.y;
    canvasWrapEl.classList.add("dragging");
  });
  window.addEventListener("mousemove", (ev) => {
    if (!dragging) return;
    transform.x = originX + (ev.clientX - dragStartX);
    transform.y = originY + (ev.clientY - dragStartY);
    applyTransform();
  });
  window.addEventListener("mouseup", () => {
    dragging = false;
    canvasWrapEl.classList.remove("dragging");
  });

  canvasWrapEl.addEventListener(
    "wheel",
    (ev) => {
      ev.preventDefault();
      const rect = canvasWrapEl.getBoundingClientRect();
      const mx = ev.clientX - rect.left;
      const my = ev.clientY - rect.top;
      const factor = ev.deltaY < 0 ? 1.12 : 0.89;
      const nextScale = Math.max(0.15, Math.min(2.5, transform.scale * factor));
      transform.x = mx - ((mx - transform.x) / transform.scale) * nextScale;
      transform.y = my - ((my - transform.y) / transform.scale) * nextScale;
      transform.scale = nextScale;
      applyTransform();
    },
    { passive: false }
  );

  svgElRoot.addEventListener("click", () => {
    if (selectedNodeId !== null) {
      selectedNodeId = null;
      drawerEl.classList.add("hidden");
      renderGraph();
    }
  });

  function zoomBy(factor) {
    const rect = canvasWrapEl.getBoundingClientRect();
    const mx = rect.width / 2;
    const my = rect.height / 2;
    const nextScale = Math.max(0.15, Math.min(2.5, transform.scale * factor));
    transform.x = mx - ((mx - transform.x) / transform.scale) * nextScale;
    transform.y = my - ((my - transform.y) / transform.scale) * nextScale;
    transform.scale = nextScale;
    applyTransform();
  }

  document.getElementById("zoom-in").addEventListener("click", () => zoomBy(1.2));
  document.getElementById("zoom-out").addEventListener("click", () => zoomBy(0.82));
  document.getElementById("fit-btn").addEventListener("click", fitToView);

  moduleFilterEl.addEventListener("change", () => {
    renderGraph();
    fitToView();
  });
  attackIsolatorEl.addEventListener("change", () => {
    if (attackIsolatorEl.value) {
      moduleFilterEl.value = "__ALL__";
    }
    renderGraph();
    fitToView();
  });
  toggleLeavesEl.addEventListener("change", () => {
    renderGraph();
    fitToView();
  });
  searchInputEl.addEventListener("input", () => {
    renderGraph();
  });

  // Initial render
  renderGraph();
  fitToView();
})();
</script>
</body>
</html>
"""
    return (
        html_template.replace("__TOTAL_NODES__", str(total_nodes))
        .replace("__TOTAL_EDGES__", str(total_edges))
        .replace("__GRAPH_JSON__", safe_json)
    )


def _load_graph_json(args: argparse.Namespace) -> dict[str, Any]:
    if args.input:
        raw = pathlib.Path(args.input).read_text(encoding="utf-8")
    else:
        default_cli = REPO_ROOT / "tools" / "prosedag_cli.py"
        if args.prosedag_cmd is None:
            cmd_prefix = [sys.executable, str(default_cli)]
        else:
            cmd_prefix = shlex.split(args.prosedag_cmd)
        cmd = [
            *cmd_prefix,
            str(REPO_ROOT),
            "--config",
            str(REPO_ROOT / "config" / "graph_config.json"),
            "export",
            "--format",
            "json",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or f"exit code {proc.returncode}").strip()
            raise RuntimeError(f"Error running prosedag export: {detail}")
        raw = proc.stdout

    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Invalid graph JSON: root value must be an object.")
    return parsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a self-contained offline interactive HTML graph viewer from proseDAG JSON."
    )
    parser.add_argument(
        "--input",
        "-i",
        default=None,
        help="Optional path to existing graph.json (defaults to running vendored prosedag_cli.py export).",
    )
    parser.add_argument(
        "--out",
        "-o",
        default=str(REPO_ROOT / "dist" / "graph.html"),
        help="Output HTML path (default: dist/graph.html).",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Skip reading Markdown source files for full prose; use lead_sentence only.",
    )
    parser.add_argument(
        "--prosedag-cmd",
        default=None,
        help="Optional command override for invoking prosedag CLI.",
    )
    args = parser.parse_args(argv)

    try:
        raw_graph = _load_graph_json(args)
        enriched = enrich_graph(raw_graph, json_only=args.json_only, repo_root=REPO_ROOT)
        html = render_html(enriched)
    except OSError as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"Error parsing JSON input: {exc}", file=sys.stderr)
        return 1
    except (RuntimeError, ValueError) as exc:
        print(f"{exc}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
    except OSError as exc:
        print(f"Error writing output: {exc}", file=sys.stderr)
        return 1

    s = enriched["summary"]
    print(f"Wrote {out_path} ({s['total_nodes']} nodes, {s['total_edges']} edges).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
