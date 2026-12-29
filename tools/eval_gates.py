#!/usr/bin/env python3
"""Evaluate live AND/OR gate survivability (including falsification gates) from a proseDAG JSON export.

Usage:
    python3 tools/prosedag_cli.py . --config config/graph_config.json export --format json | python3 tools/eval_gates.py
    python3 tools/eval_gates.py --input dag_export.json --json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any


def primary_alias(node_id: str, attrs: dict[str, Any]) -> str:
    aliases = attrs.get(node_id, {}).get("aliases") or []
    return aliases[0] if aliases else node_id


def _is_triggered(meta: dict[str, Any]) -> bool:
    val = meta.get("triggered", "false")
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() == "true"


def _is_pruned(attrs: dict[str, Any], node_id: str) -> bool:
    return (attrs.get(node_id, {}).get("metadata") or {}).get("status", "active") == "pruned"


def _classify_epistemic_state(
    survives: bool,
    reason: str,
    gate_role: str,
    active_refuters: list[str],
    neutralized_refuters: list[str],
    open_oqs: list[str],
) -> str:
    """Classify a gate into an open-world epistemic state.

    States:
    - PRUNED: gate itself is marked metadata.status == "pruned".
    - FALSIFIED: falsification gate failed because a falsification hinge fired (triggered: true).
    - DEFEATED: gate failed due to direct refutation or failed children.
    - CONTESTED: gate survives, and >=1 active (surviving, non-pruned) refuter targets a
      non-pruned node within the gate's containment scope (gate, parent, or descendants).
    - UNCONTESTED: gate survives, and zero refuters (active or neutralized) touch its scope.
    - PROVISIONAL: gate survives, withstood >=1 neutralized refuter (no active refuters),
      and has >0 open @OQ-* nodes probing its scope.
    - WITHSTOOD: gate survives, withstood >=1 neutralized refuter (no active refuters),
      and has 0 currently logged open @OQ-* nodes.
    """
    if not survives:
        if reason == "pruned":
            return "PRUNED"
        if gate_role == "falsification" and reason.startswith("FALSIFIED"):
            return "FALSIFIED"
        return "DEFEATED"
    if active_refuters:
        return "CONTESTED"
    if not neutralized_refuters:
        return "UNCONTESTED"
    if open_oqs:
        return "PROVISIONAL"
    return "WITHSTOOD"


def _format_epistemic_label(gate: dict[str, Any]) -> str:
    state = gate["epistemic_state"]
    oq_count = len(gate["open_oqs"])
    if state in ("CONTESTED", "PROVISIONAL", "UNCONTESTED") and oq_count > 0:
        noun = "open OQ" if oq_count == 1 else "open OQs"
        return f"{state} ({oq_count} {noun})"
    return state


def evaluate_graph(data: dict[str, Any]) -> dict[str, Any]:
    nodes: list[str] = data.get("nodes", [])
    attrs: dict[str, Any] = data.get("attrs", {})
    edges: list[list[str]] = data.get("edges", [])

    node_set = set(nodes)
    refuted_by: dict[str, list[str]] = {n: [] for n in nodes}
    probed_by: dict[str, list[str]] = {n: [] for n in nodes}
    supported_by: dict[str, list[str]] = {n: [] for n in nodes}

    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 3:
            continue
        src, dst, rel = edge
        if src not in node_set or dst not in node_set:
            continue
        if rel == "refutes":
            refuted_by[dst].append(src)
        elif rel == "probed_by":
            probed_by[src].append(dst)
        elif rel == "supported_by":
            supported_by[src].append(dst)

    def collect_gate_scope(gate_id: str, parent_id: str | None) -> set[str]:
        """Collect non-pruned containment scope (gate, parent claim/attack, recursive children).

        Cross-module Claim->Claim depends_on citations are intentionally excluded so
        epistemic counts reflect direct containment scope rather than transitive citations.
        Assumes at most one Gate per parent node (current repo invariant).
        """
        if _is_pruned(attrs, gate_id):
            return set()
        scope: set[str] = {gate_id}
        if parent_id and parent_id in node_set and not _is_pruned(attrs, parent_id):
            scope.add(parent_id)
        stack: list[str] = [gate_id]
        visited: set[str] = {gate_id}
        while stack:
            cur = stack.pop()
            for nxt in attrs.get(cur, {}).get("children_ids") or []:
                if nxt in node_set and nxt not in visited and not _is_pruned(attrs, nxt):
                    visited.add(nxt)
                    scope.add(nxt)
                    stack.append(nxt)
        return scope

    def _collect_ev(member_id: str) -> set[str]:
        return {
            ev
            for ev in supported_by.get(member_id, [])
            if attrs.get(ev, {}).get("type") == "Evidence" and not _is_pruned(attrs, ev)
        }

    def _collect_subtree_ev(root_id: str, target_set: set[str], seen: set[str]) -> None:
        stack = [root_id]
        while stack:
            cur = stack.pop()
            if cur in seen or cur not in node_set or _is_pruned(attrs, cur):
                continue
            seen.add(cur)
            target_set.update(_collect_ev(cur))
            for nxt in attrs.get(cur, {}).get("children_ids") or []:
                if nxt not in seen and nxt in node_set and not _is_pruned(attrs, nxt):
                    stack.append(nxt)

    memo: dict[str, tuple[bool, str]] = {}
    visiting: set[str] = set()

    def eval_node(nid: str) -> tuple[bool, str, bool]:
        if nid in memo:
            survives, reason = memo[nid]
            return survives, reason, False
        if nid in visiting:
            return True, "cycle_guard", True
        visiting.add(nid)

        info = attrs.get(nid, {})
        meta = info.get("metadata") or {}
        status = meta.get("status", "active")
        gate_role = meta.get("gate_role", "support")
        ntype = info.get("type", "")
        qualifier = info.get("qualifier")
        children: list[str] = info.get("children_ids") or []
        tainted = False

        if status == "pruned":
            res = (False, "pruned")
        elif ntype == "Gate":
            active_refuters: list[str] = []
            for r in refuted_by.get(nid, []):
                r_survives, _, r_tainted = eval_node(r)
                tainted = tainted or r_tainted
                if r_survives:
                    active_refuters.append(primary_alias(r, attrs))

            if active_refuters:
                res = (False, f"refuted_by: {', '.join(active_refuters)}")
            else:
                claim_children = [c for c in children if attrs.get(c, {}).get("type") in ("Claim", "Gate")]
                if not claim_children:
                    res = (True, "empty_gate")
                elif gate_role == "falsification":
                    active_children = [
                        c
                        for c in claim_children
                        if (attrs.get(c, {}).get("metadata") or {}).get("status", "active") != "pruned"
                    ]
                    if not active_children:
                        res = (True, "empty_gate")
                    else:
                        triggered = [
                            primary_alias(c, attrs)
                            for c in active_children
                            if _is_triggered(attrs.get(c, {}).get("metadata") or {})
                        ]
                        if qualifier == "OR":
                            res = (
                                len(triggered) == 0,
                                "untriggered (not falsified)"
                                if not triggered
                                else f"FALSIFIED by: {', '.join(triggered)}",
                            )
                        elif qualifier == "AND":
                            res = (
                                len(triggered) < len(active_children),
                                f"untriggered ({len(triggered)}/{len(active_children)} triggered)"
                                if len(triggered) < len(active_children)
                                else f"FALSIFIED by all: {', '.join(triggered)}",
                            )
                        else:
                            res = (True, f"unknown_gate_qualifier:{qualifier}")
                elif qualifier == "AND":
                    failed: list[str] = []
                    for c in claim_children:
                        c_survives, _, c_tainted = eval_node(c)
                        tainted = tainted or c_tainted
                        if not c_survives:
                            failed.append(primary_alias(c, attrs))
                    res = (
                        len(failed) == 0,
                        "all_children_survive" if not failed else f"failed: {', '.join(failed)}",
                    )
                elif qualifier == "OR":
                    passing: list[str] = []
                    for c in claim_children:
                        c_survives, _, c_tainted = eval_node(c)
                        tainted = tainted or c_tainted
                        if c_survives:
                            passing.append(primary_alias(c, attrs))
                    res = (
                        len(passing) > 0,
                        f"active: {', '.join(passing)}" if passing else "all_children_failed",
                    )
                else:
                    res = (True, f"unknown_gate_qualifier:{qualifier}")
        else:
            child_gates = [c for c in children if attrs.get(c, {}).get("type") == "Gate"]
            failed_gates: list[str] = []
            for g in child_gates:
                g_survives, _, g_tainted = eval_node(g)
                tainted = tainted or g_tainted
                if not g_survives:
                    failed_gates.append(primary_alias(g, attrs))
            if failed_gates:
                res = (False, f"gate_failed: {', '.join(failed_gates)}")
            else:
                active_refuters = []
                for r in refuted_by.get(nid, []):
                    r_survives, _, r_tainted = eval_node(r)
                    tainted = tainted or r_tainted
                    if r_survives:
                        active_refuters.append(primary_alias(r, attrs))
                if active_refuters:
                    res = (False, f"refuted_by: {', '.join(active_refuters)}")
                elif status == "scoped":
                    res = (True, "scoped_active")
                else:
                    res = (True, "active")

        visiting.remove(nid)
        if not tainted:
            memo[nid] = res
        return res[0], res[1], tainted

    results: dict[str, tuple[bool, str]] = {}
    for n in nodes:
        survives, reason, _ = eval_node(n)
        results[n] = (survives, reason)

    scoped_oq_ids: set[str] = set()
    gates = []
    for n in sorted(nodes, key=lambda x: primary_alias(x, attrs)):
        info = attrs.get(n, {})
        if info.get("type") == "Gate":
            survives, reason = results[n]
            parent_id = info.get("parent_id")
            parent_alias = primary_alias(parent_id, attrs) if parent_id else "-"
            parent_survives = results[parent_id][0] if parent_id in results else None
            parent_reason = results[parent_id][1] if parent_id in results else "-"
            gate_role = (info.get("metadata") or {}).get("gate_role", "support")

            scope = collect_gate_scope(n, parent_id)
            active_refuter_ids: set[str] = set()
            neutralized_refuter_ids: set[str] = set()
            oq_ids: set[str] = set()
            evidence_ids: set[str] = set()

            for member in scope:
                for refuter in refuted_by.get(member, []):
                    if _is_pruned(attrs, refuter):
                        continue
                    if results.get(refuter, (False, ""))[0]:
                        active_refuter_ids.add(refuter)
                    else:
                        neutralized_refuter_ids.add(refuter)
                for oq in probed_by.get(member, []):
                    if attrs.get(oq, {}).get("type") == "Sub-question" and not _is_pruned(attrs, oq):
                        oq_ids.add(oq)
                evidence_ids.update(_collect_ev(member))

            surviving_evidence_ids: set[str] = set()
            parent_evidence_ids: set[str] = set()
            defeated_evidence_ids: set[str] = set()

            if not _is_pruned(attrs, n):
                if parent_id and parent_id in node_set and not _is_pruned(attrs, parent_id):
                    parent_evidence_ids.update(_collect_ev(parent_id))

                if survives:
                    surviving_evidence_ids.update(_collect_ev(n))
                else:
                    defeated_evidence_ids.update(_collect_ev(n))

                seen_surviving: set[str] = {n}
                seen_defeated: set[str] = {n}
                if parent_id:
                    seen_surviving.add(parent_id)
                    seen_defeated.add(parent_id)

                if not survives:
                    for child in attrs.get(n, {}).get("children_ids") or []:
                        _collect_subtree_ev(child, defeated_evidence_ids, seen_defeated)
                else:
                    stack_surv: list[tuple[str, bool]] = [
                        (c, gate_role == "falsification")
                        for c in (attrs.get(n, {}).get("children_ids") or [])
                    ]
                    while stack_surv:
                        cur, parent_is_falsification = stack_surv.pop()
                        if cur in seen_surviving or cur not in node_set or _is_pruned(attrs, cur):
                            continue
                        cur_info = attrs.get(cur, {})
                        cur_survives = results.get(cur, (False, ""))[0]
                        if (
                            parent_is_falsification
                            and cur_info.get("type") in ("Claim", "Gate")
                            and _is_triggered(cur_info.get("metadata") or {})
                        ):
                            cur_survives = False
                        if cur_survives:
                            seen_surviving.add(cur)
                            surviving_evidence_ids.update(_collect_ev(cur))
                            cur_is_falsification = (
                                cur_info.get("type") == "Gate"
                                and (cur_info.get("metadata") or {}).get("gate_role", "support") == "falsification"
                            )
                            for nxt in cur_info.get("children_ids") or []:
                                if nxt not in seen_surviving and nxt in node_set and not _is_pruned(attrs, nxt):
                                    stack_surv.append((nxt, cur_is_falsification))
                        else:
                            _collect_subtree_ev(cur, defeated_evidence_ids, seen_defeated)

            scoped_oq_ids.update(oq_ids)
            active_refuters = sorted({primary_alias(r, attrs) for r in active_refuter_ids})
            neutralized_refuters = sorted({primary_alias(r, attrs) for r in neutralized_refuter_ids})
            open_oqs = sorted({primary_alias(o, attrs) for o in oq_ids})
            evidence_aliases = {primary_alias(e, attrs) for e in evidence_ids}
            surviving_evidence_aliases = {primary_alias(e, attrs) for e in surviving_evidence_ids}
            parent_evidence_aliases = (
                {primary_alias(e, attrs) for e in parent_evidence_ids} - surviving_evidence_aliases
            )
            defeated_evidence_aliases = (
                {primary_alias(e, attrs) for e in defeated_evidence_ids}
                - surviving_evidence_aliases
                - parent_evidence_aliases
            )
            epistemic_state = _classify_epistemic_state(
                survives, reason, gate_role, active_refuters, neutralized_refuters, open_oqs
            )

            gates.append({
                "gate": primary_alias(n, attrs),
                "qualifier": info.get("qualifier"),
                "role": gate_role,
                "topic": info.get("topic"),
                "survives": survives,
                "epistemic_state": epistemic_state,
                "active_refuters": active_refuters,
                "neutralized_refuters": neutralized_refuters,
                "open_oqs": open_oqs,
                "evidence_count": len(evidence_aliases),
                "surviving_evidence_count": len(surviving_evidence_aliases),
                "parent_evidence_count": len(parent_evidence_aliases),
                "defeated_evidence_count": len(defeated_evidence_aliases),
                "reason": reason,
                "parent": parent_alias,
                "parent_survives": parent_survives,
                "parent_reason": parent_reason,
            })

    all_open_oq_ids = {
        n
        for n in nodes
        if attrs.get(n, {}).get("type") == "Sub-question" and not _is_pruned(attrs, n)
    }
    unscoped_open_oqs = sorted({primary_alias(o, attrs) for o in (all_open_oq_ids - scoped_oq_ids)})

    attacks = []
    for n in sorted(nodes, key=lambda x: primary_alias(x, attrs)):
        info = attrs.get(n, {})
        if info.get("type") == "Attack":
            survives, reason = results[n]
            targets = [
                primary_alias(dst, attrs)
                for edge in edges
                if isinstance(edge, (list, tuple)) and len(edge) == 3
                for src, dst, rel in [edge]
                if src == n and rel == "refutes"
            ]
            attacks.append({
                "attack": primary_alias(n, attrs),
                "topic": info.get("topic"),
                "active_threat": survives,
                "reason": reason,
                "targets": targets,
            })

    return {
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "gates": gates,
        "attacks": attacks,
        "unscoped_open_oqs": unscoped_open_oqs,
    }


def format_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Gate Survivability Report ({report['total_nodes']} nodes, {report['total_edges']} edges)",
        "",
        "## Gates",
        "| Gate | Type | Role | Parent | Gate Status | Epistemic State | Refuters (A/N) | OQs | EV (S/T) | Parent Status | Reason |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for g in report["gates"]:
        status = "SURVIVES" if g["survives"] else "DEFEATED"
        epistemic = _format_epistemic_label(g)
        refuters_cell = f"{len(g['active_refuters'])}/{len(g['neutralized_refuters'])}"
        oq_cell = str(len(g["open_oqs"]))
        ev_cell = f"{g['surviving_evidence_count']}/{g['evidence_count']}"
        if g["parent_survives"] is None:
            pstatus = "-"
        elif g["parent_survives"]:
            pstatus = "SURVIVES"
        else:
            pstatus = f"DEFEATED ({g['parent_reason']})"
        lines.append(
            f"| `{g['gate']}` | `{g['qualifier']}` | `{g['role']}` | `{g['parent']}` | **{status}** | **{epistemic}** | {refuters_cell} | {oq_cell} | {ev_cell} | {pstatus} | {g['reason']} |"
        )

    lines.extend([
        "",
        "_EV (S/T): surviving-branch / total scoped `@EV-*` nodes (excludes parent-level and defeated-branch EV from S; T retains full gate scope)._",
    ])

    unscoped = report.get("unscoped_open_oqs") or []
    if unscoped:
        rendered = ", ".join(f"`{o}`" for o in unscoped)
        lines.extend([
            "",
            f"_Note: Open OQs outside gate containment scopes: {rendered}._",
        ])

    lines.extend([
        "",
        "## Adversarial Counter-Models",
        "| Attack | Topic | Targets | Status | Reason |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for a in report["attacks"]:
        status = "ACTIVE THREAT" if a["active_threat"] else "NEUTRALIZED"
        targets = ", ".join(f"`{t}`" for t in a["targets"]) or "-"
        lines.append(f"| `{a['attack']}` | {a['topic']} | {targets} | **{status}** | {a['reason']} |")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate proseDAG AND/OR gate survivability.")
    parser.add_argument("--input", "-i", help="Path to prosedag JSON export (defaults to stdin).")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    args = parser.parse_args()

    try:
        if args.input:
            with open(args.input, encoding="utf-8") as fh:
                raw = fh.read()
        else:
            raw = sys.stdin.read()
        data = json.loads(raw)
    except OSError as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"Error parsing JSON input: {exc}", file=sys.stderr)
        return 1

    report = evaluate_graph(data)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
