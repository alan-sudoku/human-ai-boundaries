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


def evaluate_graph(data: dict[str, Any]) -> dict[str, Any]:
    nodes: list[str] = data.get("nodes", [])
    attrs: dict[str, Any] = data.get("attrs", {})
    edges: list[list[str]] = data.get("edges", [])

    refuted_by: dict[str, list[str]] = {n: [] for n in nodes}
    for src, dst, rel in edges:
        if rel == "refutes" and dst in refuted_by:
            refuted_by[dst].append(src)

    memo: dict[str, tuple[bool, str]] = {}
    visiting: set[str] = set()

    def eval_node(nid: str) -> tuple[bool, str]:
        if nid in memo:
            return memo[nid]
        if nid in visiting:
            return True, "cycle_guard"
        visiting.add(nid)

        info = attrs.get(nid, {})
        meta = info.get("metadata") or {}
        status = meta.get("status", "active")
        gate_role = meta.get("gate_role", "support")
        ntype = info.get("type", "")
        qualifier = info.get("qualifier")
        children: list[str] = info.get("children_ids") or []

        if status == "pruned":
            res = (False, "pruned")
        elif ntype == "Gate":
            claim_children = [c for c in children if attrs.get(c, {}).get("type") in ("Claim", "Gate")]
            if not claim_children:
                res = (True, "empty_gate")
            elif gate_role == "falsification":
                # Falsification gate: child is triggered only when meta triggered == "true".
                triggered = [
                    primary_alias(c, attrs)
                    for c in claim_children
                    if (attrs.get(c, {}).get("metadata") or {}).get("triggered", "false") == "true"
                ]
                if qualifier == "OR":
                    res = (
                        len(triggered) == 0,
                        "untriggered (not falsified)" if not triggered else f"FALSIFIED by: {', '.join(triggered)}",
                    )
                elif qualifier == "AND":
                    res = (
                        len(triggered) < len(claim_children),
                        f"untriggered ({len(triggered)}/{len(claim_children)} triggered)"
                        if len(triggered) < len(claim_children)
                        else f"FALSIFIED by all: {', '.join(triggered)}",
                    )
                else:
                    res = (True, f"unknown_gate_qualifier:{qualifier}")
            elif qualifier == "AND":
                failed = [primary_alias(c, attrs) for c in claim_children if not eval_node(c)[0]]
                res = (len(failed) == 0, "all_children_survive" if not failed else f"failed: {', '.join(failed)}")
            elif qualifier == "OR":
                passing = [primary_alias(c, attrs) for c in claim_children if eval_node(c)[0]]
                res = (len(passing) > 0, f"active: {', '.join(passing)}" if passing else "all_children_failed")
            else:
                res = (True, f"unknown_gate_qualifier:{qualifier}")
        else:
            child_gates = [c for c in children if attrs.get(c, {}).get("type") == "Gate"]
            failed_gates = [primary_alias(g, attrs) for g in child_gates if not eval_node(g)[0]]
            if failed_gates:
                res = (False, f"gate_failed: {', '.join(failed_gates)}")
            else:
                active_refuters = [primary_alias(r, attrs) for r in refuted_by.get(nid, []) if eval_node(r)[0]]
                if active_refuters:
                    res = (False, f"refuted_by: {', '.join(active_refuters)}")
                elif status == "scoped":
                    res = (True, "scoped_active")
                else:
                    res = (True, "active")

        visiting.remove(nid)
        memo[nid] = res
        return res

    for n in nodes:
        eval_node(n)

    gates = []
    for n in sorted(nodes, key=lambda x: primary_alias(x, attrs)):
        info = attrs.get(n, {})
        if info.get("type") == "Gate":
            survives, reason = memo[n]
            parent_id = info.get("parent_id")
            parent_alias = primary_alias(parent_id, attrs) if parent_id else "-"
            parent_survives = memo[parent_id][0] if parent_id in memo else None
            parent_reason = memo[parent_id][1] if parent_id in memo else "-"
            gate_role = (info.get("metadata") or {}).get("gate_role", "support")
            gates.append({
                "gate": primary_alias(n, attrs),
                "qualifier": info.get("qualifier"),
                "role": gate_role,
                "topic": info.get("topic"),
                "survives": survives,
                "reason": reason,
                "parent": parent_alias,
                "parent_survives": parent_survives,
                "parent_reason": parent_reason,
            })

    attacks = []
    for n in sorted(nodes, key=lambda x: primary_alias(x, attrs)):
        info = attrs.get(n, {})
        if info.get("type") == "Attack":
            survives, reason = memo[n]
            targets = [primary_alias(dst, attrs) for src, dst, rel in edges if src == n and rel == "refutes"]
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
    }


def format_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Gate Survivability Report ({report['total_nodes']} nodes, {report['total_edges']} edges)",
        "",
        "## Gates",
        "| Gate | Type | Role | Parent | Gate Status | Parent Status | Reason |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for g in report["gates"]:
        status = "SURVIVES" if g["survives"] else "DEFEATED"
        if g["parent_survives"] is None:
            pstatus = "-"
        elif g["parent_survives"]:
            pstatus = "SURVIVES"
        else:
            pstatus = f"DEFEATED ({g['parent_reason']})"
        lines.append(
            f"| `{g['gate']}` | `{g['qualifier']}` | `{g['role']}` | `{g['parent']}` | **{status}** | {pstatus} | {g['reason']} |"
        )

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

    raw = open(args.input, encoding="utf-8").read() if args.input else sys.stdin.read()
    data = json.loads(raw)
    report = evaluate_graph(data)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
