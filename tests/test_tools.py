#!/usr/bin/env python3
"""Unit and smoke tests for tools/eval_gates.py and tools/build_paper.py."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import eval_gates  # noqa: E402


def _export_live_graph_json() -> str:
    proc = subprocess.run(
        [
            sys.executable,
            str(TOOLS_DIR / "prosedag_cli.py"),
            str(REPO_ROOT),
            "--config",
            str(REPO_ROOT / "config" / "graph_config.json"),
            "export",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


class TestEvalGates(unittest.TestCase):
    def test_primary_alias_prefers_first_alias(self) -> None:
        attrs = {
            "@claim:a": {"aliases": ["@HAB-1.0", "@ALT-1"]},
            "@claim:b": {"aliases": []},
        }
        self.assertEqual(eval_gates.primary_alias("@claim:a", attrs), "@HAB-1.0")
        self.assertEqual(eval_gates.primary_alias("@claim:b", attrs), "@claim:b")

    def test_support_and_or_gates(self) -> None:
        data = {
            "nodes": ["@c:root", "@g:and", "@g:or", "@c:ok", "@c:pruned"],
            "edges": [],
            "attrs": {
                "@c:root": {"type": "Claim", "aliases": ["@R"], "children_ids": ["@g:and", "@g:or"]},
                "@g:and": {
                    "type": "Gate",
                    "qualifier": "AND",
                    "aliases": ["@G-AND"],
                    "parent_id": "@c:root",
                    "children_ids": ["@c:ok", "@c:pruned"],
                },
                "@g:or": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-OR"],
                    "parent_id": "@c:root",
                    "children_ids": ["@c:ok", "@c:pruned"],
                },
                "@c:ok": {"type": "Claim", "aliases": ["@OK"], "metadata": {"status": "active"}},
                "@c:pruned": {"type": "Claim", "aliases": ["@PRUNED"], "metadata": {"status": "pruned"}},
            },
        }
        report = eval_gates.evaluate_graph(data)
        gates = {g["gate"]: g for g in report["gates"]}
        self.assertFalse(gates["@G-AND"]["survives"])
        self.assertEqual(gates["@G-AND"]["reason"], "failed: @PRUNED")
        self.assertTrue(gates["@G-OR"]["survives"])
        self.assertEqual(gates["@G-OR"]["reason"], "active: @OK")
        self.assertFalse(gates["@G-AND"]["parent_survives"])

    def test_falsification_gate_or_and_and(self) -> None:
        data = {
            "nodes": ["@g:or", "@g:and", "@c:t", "@c:f"],
            "edges": [],
            "attrs": {
                "@g:or": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-OR"],
                    "metadata": {"gate_role": "falsification"},
                    "children_ids": ["@c:t", "@c:f"],
                },
                "@g:and": {
                    "type": "Gate",
                    "qualifier": "AND",
                    "aliases": ["@G-AND"],
                    "metadata": {"gate_role": "falsification"},
                    "children_ids": ["@c:t", "@c:f"],
                },
                "@c:t": {"type": "Claim", "aliases": ["@T"], "metadata": {"triggered": "true"}},
                "@c:f": {"type": "Claim", "aliases": ["@F"], "metadata": {"triggered": "false"}},
            },
        }
        report = eval_gates.evaluate_graph(data)
        gates = {g["gate"]: g for g in report["gates"]}
        self.assertFalse(gates["@G-OR"]["survives"])
        self.assertIn("FALSIFIED by: @T", gates["@G-OR"]["reason"])
        self.assertTrue(gates["@G-AND"]["survives"])
        self.assertEqual(gates["@G-AND"]["reason"], "untriggered (1/2 triggered)")

    def test_refutes_directly_targeting_gate(self) -> None:
        data = {
            "nodes": ["@a:1", "@g:1", "@c:1"],
            "edges": [["@a:1", "@g:1", "refutes"]],
            "attrs": {
                "@a:1": {"type": "Attack", "aliases": ["@A1"]},
                "@g:1": {"type": "Gate", "qualifier": "AND", "aliases": ["@G1"], "children_ids": ["@c:1"]},
                "@c:1": {"type": "Claim", "aliases": ["@C1"]},
            },
        }
        report = eval_gates.evaluate_graph(data)
        self.assertFalse(report["gates"][0]["survives"])
        self.assertEqual(report["gates"][0]["reason"], "refuted_by: @A1")

    def test_falsification_ignores_pruned_and_accepts_bool_triggered(self) -> None:
        data = {
            "nodes": ["@g:pruned", "@c:pruned", "@g:bool", "@c:bool"],
            "edges": [],
            "attrs": {
                "@g:pruned": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-PRUNED"],
                    "metadata": {"gate_role": "falsification"},
                    "children_ids": ["@c:pruned"],
                },
                "@c:pruned": {
                    "type": "Claim",
                    "aliases": ["@C-PRUNED"],
                    "metadata": {"status": "pruned", "triggered": "true"},
                },
                "@g:bool": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-BOOL"],
                    "metadata": {"gate_role": "falsification"},
                    "children_ids": ["@c:bool"],
                },
                "@c:bool": {
                    "type": "Claim",
                    "aliases": ["@C-BOOL"],
                    "metadata": {"triggered": True},
                },
            },
        }
        report = eval_gates.evaluate_graph(data)
        gates = {g["gate"]: g for g in report["gates"]}
        self.assertTrue(gates["@G-PRUNED"]["survives"])
        self.assertEqual(gates["@G-PRUNED"]["reason"], "empty_gate")
        self.assertFalse(gates["@G-BOOL"]["survives"])
        self.assertEqual(gates["@G-BOOL"]["reason"], "FALSIFIED by: @C-BOOL")

    def test_dangling_refutes_source_is_ignored(self) -> None:
        data = {
            "nodes": ["@g:1", "@c:1"],
            "edges": [["@attack:missing", "@c:1", "refutes"]],
            "attrs": {
                "@g:1": {"type": "Gate", "qualifier": "AND", "aliases": ["@G1"], "children_ids": ["@c:1"]},
                "@c:1": {"type": "Claim", "aliases": ["@C1"]},
            },
        }
        report = eval_gates.evaluate_graph(data)
        self.assertTrue(report["gates"][0]["survives"])
        self.assertEqual(report["gates"][0]["reason"], "all_children_survive")

    def test_mutual_refutation_cycle_is_order_independent(self) -> None:
        attrs = {
            "@a:1": {"type": "Attack", "aliases": ["@A"]},
            "@a:2": {"type": "Attack", "aliases": ["@B"]},
        }
        edges = [["@a:1", "@a:2", "refutes"], ["@a:2", "@a:1", "refutes"]]
        rep_ab = eval_gates.evaluate_graph({"nodes": ["@a:1", "@a:2"], "edges": edges, "attrs": attrs})
        rep_ba = eval_gates.evaluate_graph({"nodes": ["@a:2", "@a:1"], "edges": edges, "attrs": attrs})
        self.assertEqual(rep_ab["attacks"], rep_ba["attacks"])

    def test_cli_handles_missing_file_and_invalid_json_cleanly(self) -> None:
        proc_missing = subprocess.run(
            [sys.executable, str(TOOLS_DIR / "eval_gates.py"), "--input", "/nonexistent/graph.json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_missing.returncode, 1)
        self.assertIn("Error reading input", proc_missing.stderr)
        self.assertNotIn("Traceback", proc_missing.stderr)

        proc_bad_json = subprocess.run(
            [sys.executable, str(TOOLS_DIR / "eval_gates.py")],
            input="{not-json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_bad_json.returncode, 1)
        self.assertIn("Error parsing JSON input", proc_bad_json.stderr)
        self.assertNotIn("Traceback", proc_bad_json.stderr)

    def _export_live_graph_json(self) -> str:
        return _export_live_graph_json()

    def test_live_export_invariants_and_cli_json(self) -> None:
        exported = self._export_live_graph_json()
        raw_graph = json.loads(exported)
        edge_map = {(src, dst): rel for src, dst, rel in raw_graph["edges"]}
        self.assertEqual(edge_map[("@attack:false-self-sufficiency", "@gate:illusion-mechanisms")], "depends_on")
        self.assertEqual(
            edge_map[("@rebuttal:committee-variance-deficit", "@evidence:correlated-expert-errors")],
            "supported_by",
        )

        proc = subprocess.run(
            [sys.executable, str(TOOLS_DIR / "eval_gates.py"), "--json"],
            input=exported,
            capture_output=True,
            text=True,
            check=True,
        )
        report = json.loads(proc.stdout)
        expected_nodes = len(raw_graph["nodes"])
        expected_edges = len(raw_graph["edges"])
        self.assertGreater(expected_nodes, 0)
        self.assertGreater(expected_edges, 0)
        self.assertEqual(report["total_nodes"], expected_nodes)
        self.assertEqual(report["total_edges"], expected_edges)

        attacks = {a["attack"]: a for a in report["attacks"]}
        self.assertTrue(attacks["@ATK-FTS"]["active_threat"])
        for neutralized in ("@ATK-ALN", "@ATK-ASI", "@ATK-TECH"):
            self.assertFalse(attacks[neutralized]["active_threat"])

        gates = {g["gate"]: g for g in report["gates"]}
        self.assertTrue(gates["@HAB-4.G"]["survives"])
        self.assertFalse(gates["@HAB-4.G"]["parent_survives"])
        self.assertTrue(gates["@HAB-6.G"]["survives"])

    def test_format_markdown(self) -> None:
        data = json.loads(self._export_live_graph_json())
        md = eval_gates.format_markdown(eval_gates.evaluate_graph(data))
        expected_header = f"# Gate Survivability Report ({len(data['nodes'])} nodes, {len(data['edges'])} edges)"
        self.assertIn(expected_header, md)
        self.assertIn("## Adversarial Counter-Models", md)
        self.assertIn("`@ATK-FTS`", md)


    def test_epistemic_states_all_variants(self) -> None:
        data = {
            "nodes": [
                "@c:fals", "@g:fals", "@c:trig",
                "@c:def", "@g:def", "@c:def_child", "@a:def",
                "@c:pruned_p", "@g:pruned",
                "@c:cont", "@g:cont", "@c:cont_child", "@a:cont", "@oq:cont",
                "@c:uncont", "@g:uncont", "@c:uncont_child", "@oq:uncont",
                "@c:prov", "@g:prov", "@c:prov_child", "@a:prov", "@r:prov", "@oq:prov", "@ev:prov",
                "@c:with", "@g:with", "@c:with_child", "@a:with", "@r:with", "@ev:with",
            ],
            "edges": [
                ["@a:def", "@c:def", "refutes"],
                ["@a:def", "@g:def", "refutes"],
                ["@a:cont", "@c:cont", "refutes"],
                ["@c:cont_child", "@oq:cont", "probed_by"],
                ["@c:uncont_child", "@oq:uncont", "probed_by"],
                ["@a:prov", "@c:prov", "refutes"],
                ["@r:prov", "@a:prov", "refutes"],
                ["@c:prov_child", "@oq:prov", "probed_by"],
                ["@c:prov_child", "@ev:prov", "supported_by"],
                ["@a:with", "@c:with", "refutes"],
                ["@r:with", "@a:with", "refutes"],
                ["@c:with_child", "@ev:with", "supported_by"],
            ],
            "attrs": {
                "@c:fals": {"type": "Claim", "aliases": ["@P-FALS"], "children_ids": ["@g:fals"]},
                "@g:fals": {"type": "Gate", "qualifier": "OR", "aliases": ["@G-FALS"], "parent_id": "@c:fals", "metadata": {"gate_role": "falsification"}, "children_ids": ["@c:trig"]},
                "@c:trig": {"type": "Claim", "aliases": ["@TRIG"], "metadata": {"triggered": "true"}},

                "@c:def": {"type": "Claim", "aliases": ["@P-DEF"], "children_ids": ["@g:def"]},
                "@g:def": {"type": "Gate", "qualifier": "AND", "aliases": ["@G-DEF"], "parent_id": "@c:def", "children_ids": ["@c:def_child"]},
                "@c:def_child": {"type": "Claim", "aliases": ["@DEF-C"]},
                "@a:def": {"type": "Attack", "aliases": ["@A-DEF"]},

                "@c:pruned_p": {"type": "Claim", "aliases": ["@P-PRUNED"], "children_ids": ["@g:pruned"]},
                "@g:pruned": {"type": "Gate", "qualifier": "OR", "aliases": ["@G-PRUNED"], "parent_id": "@c:pruned_p", "metadata": {"gate_role": "falsification", "status": "pruned"}},

                "@c:cont": {"type": "Claim", "aliases": ["@P-CONT"], "children_ids": ["@g:cont"]},
                "@g:cont": {"type": "Gate", "qualifier": "AND", "aliases": ["@G-CONT"], "parent_id": "@c:cont", "children_ids": ["@c:cont_child"]},
                "@c:cont_child": {"type": "Claim", "aliases": ["@CONT-C"]},
                "@a:cont": {"type": "Attack", "aliases": ["@A-CONT"]},
                "@oq:cont": {"type": "Sub-question", "aliases": ["@OQ-CONT"]},

                "@c:uncont": {"type": "Claim", "aliases": ["@P-UNCONT"], "children_ids": ["@g:uncont"]},
                "@g:uncont": {"type": "Gate", "qualifier": "AND", "aliases": ["@G-UNCONT"], "parent_id": "@c:uncont", "children_ids": ["@c:uncont_child"]},
                "@c:uncont_child": {"type": "Claim", "aliases": ["@UNCONT-C"]},
                "@oq:uncont": {"type": "Sub-question", "aliases": ["@OQ-UNCONT"]},

                "@c:prov": {"type": "Claim", "aliases": ["@P-PROV"], "children_ids": ["@g:prov"]},
                "@g:prov": {"type": "Gate", "qualifier": "AND", "aliases": ["@G-PROV"], "parent_id": "@c:prov", "children_ids": ["@c:prov_child"]},
                "@c:prov_child": {"type": "Claim", "aliases": ["@PROV-C"]},
                "@a:prov": {"type": "Attack", "aliases": ["@A-PROV"]},
                "@r:prov": {"type": "Rebuttal", "aliases": ["@R-PROV"]},
                "@oq:prov": {"type": "Sub-question", "aliases": ["@OQ-PROV"]},
                "@ev:prov": {"type": "Evidence", "aliases": ["@EV-PROV"]},

                "@c:with": {"type": "Claim", "aliases": ["@P-WITH"], "children_ids": ["@g:with"]},
                "@g:with": {"type": "Gate", "qualifier": "AND", "aliases": ["@G-WITH"], "parent_id": "@c:with", "children_ids": ["@c:with_child"]},
                "@c:with_child": {"type": "Claim", "aliases": ["@WITH-C"]},
                "@a:with": {"type": "Attack", "aliases": ["@A-WITH"]},
                "@r:with": {"type": "Rebuttal", "aliases": ["@R-WITH"]},
                "@ev:with": {"type": "Evidence", "aliases": ["@EV-WITH"]},
            },
        }
        report = eval_gates.evaluate_graph(data)
        gates = {g["gate"]: g for g in report["gates"]}

        self.assertEqual(gates["@G-FALS"]["epistemic_state"], "FALSIFIED")
        self.assertEqual(gates["@G-DEF"]["epistemic_state"], "DEFEATED")
        self.assertEqual(gates["@G-PRUNED"]["epistemic_state"], "PRUNED")
        self.assertEqual(gates["@G-CONT"]["epistemic_state"], "CONTESTED")
        self.assertEqual(gates["@G-CONT"]["active_refuters"], ["@A-CONT"])
        self.assertEqual(gates["@G-CONT"]["open_oqs"], ["@OQ-CONT"])
        self.assertEqual(gates["@G-UNCONT"]["epistemic_state"], "UNCONTESTED")
        self.assertEqual(gates["@G-UNCONT"]["open_oqs"], ["@OQ-UNCONT"])
        self.assertEqual(gates["@G-PROV"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@G-PROV"]["neutralized_refuters"], ["@A-PROV"])
        self.assertEqual(gates["@G-PROV"]["open_oqs"], ["@OQ-PROV"])
        self.assertEqual(gates["@G-PROV"]["evidence_count"], 1)
        self.assertEqual(gates["@G-WITH"]["epistemic_state"], "WITHSTOOD")
        self.assertEqual(gates["@G-WITH"]["neutralized_refuters"], ["@A-WITH"])
        self.assertEqual(gates["@G-WITH"]["open_oqs"], [])

        md = eval_gates.format_markdown(report)
        self.assertIn("**CONTESTED (1 open OQ)**", md)
        self.assertIn("**UNCONTESTED (1 open OQ)**", md)
        self.assertIn("**PROVISIONAL (1 open OQ)**", md)
        self.assertIn("**FALSIFIED**", md)
        self.assertIn("**DEFEATED**", md)
        self.assertIn("**PRUNED**", md)
        self.assertIn("**WITHSTOOD**", md)

    def test_falsification_gate_direct_refutation_is_defeated_not_falsified(self) -> None:
        data = {
            "nodes": ["@c:p", "@g:f", "@c:h", "@a:1"],
            "edges": [["@a:1", "@g:f", "refutes"]],
            "attrs": {
                "@c:p": {"type": "Claim", "aliases": ["@P"], "children_ids": ["@g:f"]},
                "@g:f": {"type": "Gate", "qualifier": "OR", "aliases": ["@GF"], "parent_id": "@c:p", "metadata": {"gate_role": "falsification"}, "children_ids": ["@c:h"]},
                "@c:h": {"type": "Claim", "aliases": ["@H1"], "metadata": {"triggered": "false"}},
                "@a:1": {"type": "Attack", "aliases": ["@A1"]},
            },
        }
        g = eval_gates.evaluate_graph(data)["gates"][0]
        self.assertFalse(g["survives"])
        self.assertEqual(g["epistemic_state"], "DEFEATED")

    def test_pruned_branches_and_parent_do_not_leak_into_scope(self) -> None:
        data = {
            "nodes": [
                "@c:p", "@g:1", "@c:live", "@c:pruned",
                "@a:pruned_child", "@a:pruned_parent", "@a:pruned_node",
                "@oq:live", "@oq:pruned_child", "@oq:pruned_node",
                "@ev:live", "@ev:pruned_child", "@ev:pruned_node",
            ],
            "edges": [
                ["@a:pruned_child", "@c:pruned", "refutes"],
                ["@a:pruned_parent", "@c:p", "refutes"],
                ["@a:pruned_node", "@c:live", "refutes"],
                ["@c:live", "@oq:live", "probed_by"],
                ["@c:pruned", "@oq:pruned_child", "probed_by"],
                ["@c:live", "@oq:pruned_node", "probed_by"],
                ["@c:live", "@ev:live", "supported_by"],
                ["@c:pruned", "@ev:pruned_child", "supported_by"],
                ["@c:live", "@ev:pruned_node", "supported_by"],
            ],
            "attrs": {
                "@c:p": {"type": "Claim", "aliases": ["@P"], "metadata": {"status": "pruned"}, "children_ids": ["@g:1"]},
                "@g:1": {"type": "Gate", "qualifier": "OR", "aliases": ["@G1"], "parent_id": "@c:p", "children_ids": ["@c:live", "@c:pruned"]},
                "@c:live": {"type": "Claim", "aliases": ["@LIVE"]},
                "@c:pruned": {"type": "Claim", "aliases": ["@PRUNED"], "metadata": {"status": "pruned"}},
                "@a:pruned_child": {"type": "Attack", "aliases": ["@A-PC"]},
                "@a:pruned_parent": {"type": "Attack", "aliases": ["@A-PP"]},
                "@a:pruned_node": {"type": "Attack", "aliases": ["@A-PN"], "metadata": {"status": "pruned"}},
                "@oq:live": {"type": "Sub-question", "aliases": ["@OQ-LIVE"]},
                "@oq:pruned_child": {"type": "Sub-question", "aliases": ["@OQ-PC"]},
                "@oq:pruned_node": {"type": "Sub-question", "aliases": ["@OQ-PN"], "metadata": {"status": "pruned"}},
                "@ev:live": {"type": "Evidence", "aliases": ["@EV-LIVE"]},
                "@ev:pruned_child": {"type": "Evidence", "aliases": ["@EV-PC"]},
                "@ev:pruned_node": {"type": "Evidence", "aliases": ["@EV-PN"], "metadata": {"status": "pruned"}},
            },
        }
        report = eval_gates.evaluate_graph(data)
        g = report["gates"][0]
        self.assertEqual(g["active_refuters"], [])
        self.assertEqual(g["neutralized_refuters"], [])
        self.assertEqual(g["open_oqs"], ["@OQ-LIVE"])
        self.assertEqual(g["evidence_count"], 1)
        self.assertEqual(g["epistemic_state"], "UNCONTESTED")
        self.assertEqual(report["unscoped_open_oqs"], ["@OQ-PC"])

    def test_cycles_dangling_and_malformed_edges(self) -> None:
        data = {
            "nodes": ["@g:1", "@c:1", "@c:2", "@oq:1", "@ev:1"],
            "edges": [
                ["@g:1", "@c:1"],  # malformed 2-tuple
                ["@g:1", "@c:1", "depends_on", "extra"],  # malformed 4-tuple
                ["@c:1", "@oq:1", "probed_by"],
                ["@c:2", "@oq:1", "probed_by"],
                ["@c:1", "@oq:missing", "probed_by"],
                ["@missing:src", "@oq:1", "probed_by"],
                ["@c:2", "@ev:1", "supported_by"],
                ["@c:2", "@ev:missing", "supported_by"],
            ],
            "attrs": {
                "@g:1": {"type": "Gate", "qualifier": "AND", "aliases": ["@G1"], "children_ids": ["@c:1"]},
                "@c:1": {"type": "Claim", "aliases": ["@C1"], "children_ids": ["@c:2"]},
                "@c:2": {"type": "Claim", "aliases": ["@C2"], "children_ids": ["@g:1"]},
                "@oq:1": {"type": "Sub-question", "aliases": ["@OQ-1"]},
                "@ev:1": {"type": "Evidence", "aliases": ["@EV-1"]},
            },
        }
        g = eval_gates.evaluate_graph(data)["gates"][0]
        self.assertEqual(g["open_oqs"], ["@OQ-1"])
        self.assertEqual(g["evidence_count"], 1)
        self.assertEqual(g["epistemic_state"], "UNCONTESTED")

    def test_live_graph_epistemic_states_all_gates(self) -> None:
        data = json.loads(self._export_live_graph_json())
        report = eval_gates.evaluate_graph(data)
        gates = {g["gate"]: g for g in report["gates"]}

        self.assertEqual(gates["@HAB-1.G"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@HAB-1.G"]["neutralized_refuters"], ["@ATK-ASI", "@ATK-TECH"])
        self.assertEqual(gates["@HAB-1.G"]["open_oqs"], ["@OQ-1.1"])
        self.assertEqual(gates["@HAB-1.G"]["evidence_count"], 2)
        self.assertEqual(gates["@HAB-1.G"]["surviving_evidence_count"], 2)
        self.assertEqual(gates["@HAB-1.G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@HAB-1.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@HAB-2.G"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@HAB-2.G"]["neutralized_refuters"], ["@ATK-ALN"])
        self.assertEqual(gates["@HAB-2.G"]["open_oqs"], ["@OQ-2.1", "@OQ-2.2"])
        self.assertEqual(gates["@HAB-2.G"]["evidence_count"], 3)
        self.assertEqual(gates["@HAB-2.G"]["surviving_evidence_count"], 3)
        self.assertEqual(gates["@HAB-2.G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@HAB-2.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@HAB-3.G"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@HAB-3.G"]["neutralized_refuters"], ["@ATK-ALN"])
        self.assertEqual(gates["@HAB-3.G"]["open_oqs"], ["@OQ-3.1", "@OQ-3.3"])
        self.assertEqual(gates["@HAB-3.G"]["evidence_count"], 4)
        self.assertEqual(gates["@HAB-3.G"]["surviving_evidence_count"], 4)
        self.assertEqual(gates["@HAB-3.G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@HAB-3.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@HAB-4.G"]["epistemic_state"], "CONTESTED")
        self.assertEqual(gates["@HAB-4.G"]["active_refuters"], ["@ATK-FTS"])
        self.assertEqual(gates["@HAB-4.G"]["open_oqs"], ["@OQ-4.1", "@OQ-4.2", "@OQ-4.3", "@OQ-4.4"])
        self.assertEqual(gates["@HAB-4.G"]["evidence_count"], 0)
        self.assertEqual(gates["@HAB-4.G"]["surviving_evidence_count"], 0)
        self.assertEqual(gates["@HAB-4.G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@HAB-4.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@HAB-5.G"]["epistemic_state"], "UNCONTESTED")
        self.assertEqual(gates["@HAB-5.G"]["open_oqs"], ["@OQ-5.1", "@OQ-5.2", "@OQ-5.3", "@OQ-5.4", "@OQ-5.5", "@OQ-5.6"])
        self.assertEqual(gates["@HAB-5.G"]["evidence_count"], 1)
        self.assertEqual(gates["@HAB-5.G"]["surviving_evidence_count"], 0)
        self.assertEqual(gates["@HAB-5.G"]["parent_evidence_count"], 1)
        self.assertEqual(gates["@HAB-5.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@HAB-6.G"]["epistemic_state"], "UNCONTESTED")
        self.assertEqual(gates["@HAB-6.G"]["open_oqs"], ["@OQ-6.1", "@OQ-6.2"])
        self.assertEqual(gates["@HAB-6.G"]["evidence_count"], 0)
        self.assertEqual(gates["@HAB-6.G"]["surviving_evidence_count"], 0)
        self.assertEqual(gates["@HAB-6.G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@HAB-6.G"]["defeated_evidence_count"], 0)

        self.assertEqual(gates["@FTS-G"]["epistemic_state"], "CONTESTED")
        self.assertEqual(gates["@FTS-G"]["active_refuters"], ["@REB-FTS-1"])
        self.assertEqual(gates["@FTS-G"]["open_oqs"], ["@OQ-FTS-1"])
        self.assertEqual(gates["@FTS-G"]["evidence_count"], 1)
        self.assertEqual(gates["@FTS-G"]["surviving_evidence_count"], 0)
        self.assertEqual(gates["@FTS-G"]["parent_evidence_count"], 0)
        self.assertEqual(gates["@FTS-G"]["defeated_evidence_count"], 1)

        for defeated_gate, rebs, oqs in (
            ("@ALN-G", ["@REB-ALN-1", "@REB-ALN-2"], ["@OQ-ALN-1"]),
            ("@ASI-G", ["@REB-ASI-1", "@REB-ASI-2"], ["@OQ-ASI-1"]),
            ("@TECH-G", ["@REB-TECH-1", "@REB-TECH-2"], ["@OQ-TECH-1"]),
        ):
            self.assertEqual(gates[defeated_gate]["epistemic_state"], "DEFEATED")
            self.assertEqual(gates[defeated_gate]["active_refuters"], rebs)
            self.assertEqual(gates[defeated_gate]["open_oqs"], oqs)
            self.assertEqual(gates[defeated_gate]["evidence_count"], 1)
            self.assertEqual(gates[defeated_gate]["surviving_evidence_count"], 0)
            self.assertEqual(gates[defeated_gate]["parent_evidence_count"], 0)
            self.assertEqual(gates[defeated_gate]["defeated_evidence_count"], 1)

        self.assertEqual(report["unscoped_open_oqs"], ["@OQ-3.2", "@OQ-3.4"])

        md = eval_gates.format_markdown(report)
        self.assertIn("EV (S/T)", md)
        self.assertIn("| 0/1 |", md)
        self.assertIn("| 2/2 |", md)
        self.assertIn("| 3/3 |", md)
        self.assertIn("| 4/4 |", md)
        self.assertIn("| 0/0 |", md)
        self.assertIn("**CONTESTED (4 open OQs)**", md)
        self.assertIn("**UNCONTESTED (6 open OQs)**", md)
        self.assertIn("**UNCONTESTED (2 open OQs)**", md)
        self.assertIn("**PROVISIONAL (1 open OQ)**", md)
        self.assertIn("**PROVISIONAL (2 open OQs)**", md)
        self.assertIn("`@OQ-3.2`, `@OQ-3.4`", md)


    def test_evidence_breakdown_synthetic_cases(self) -> None:
        data = {
            "nodes": [
                "@c:parent", "@g:or", "@c:surv", "@c:def", "@c:def_nested",
                "@c:pruned_child", "@r:def", "@r:nested",
                "@ev:parent", "@ev:parent_def", "@ev:gate", "@ev:surv", "@ev:def",
                "@ev:nested", "@ev:shared", "@ev:pruned", "@ev:pruned_child",
            ],
            "edges": [
                ["@c:parent", "@ev:parent", "supported_by"],
                ["@c:parent", "@ev:parent_def", "supported_by"],
                ["@g:or", "@ev:gate", "supported_by"],
                ["@c:surv", "@ev:surv", "supported_by"],
                ["@c:surv", "@ev:shared", "supported_by"],
                ["@c:surv", "@ev:pruned", "supported_by"],
                ["@c:def", "@ev:def", "supported_by"],
                ["@c:def", "@ev:shared", "supported_by"],
                ["@c:def", "@ev:parent_def", "supported_by"],
                ["@c:def_nested", "@ev:nested", "supported_by"],
                ["@c:pruned_child", "@ev:pruned_child", "supported_by"],
                ["@r:def", "@c:def", "refutes"],
                ["@r:nested", "@c:def_nested", "refutes"],
            ],
            "attrs": {
                "@c:parent": {"type": "Claim", "aliases": ["@P"], "children_ids": ["@g:or"]},
                "@g:or": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-OR"],
                    "parent_id": "@c:parent",
                    "children_ids": ["@c:surv", "@c:def", "@c:pruned_child"],
                },
                "@c:surv": {"type": "Claim", "aliases": ["@SURV"], "children_ids": ["@c:def_nested"]},
                "@c:def": {"type": "Claim", "aliases": ["@DEF"]},
                "@c:def_nested": {"type": "Claim", "aliases": ["@DEF-NEST"]},
                "@c:pruned_child": {"type": "Claim", "aliases": ["@PRUNED-C"], "metadata": {"status": "pruned"}},
                "@r:def": {"type": "Rebuttal", "aliases": ["@R-DEF"]},
                "@r:nested": {"type": "Rebuttal", "aliases": ["@R-NEST"]},
                "@ev:parent": {"type": "Evidence", "aliases": ["@EV-PARENT"]},
                "@ev:parent_def": {"type": "Evidence", "aliases": ["@EV-PARENT-DEF"]},
                "@ev:gate": {"type": "Evidence", "aliases": ["@EV-GATE"]},
                "@ev:surv": {"type": "Evidence", "aliases": ["@EV-SURV"]},
                "@ev:def": {"type": "Evidence", "aliases": ["@EV-DEF"]},
                "@ev:nested": {"type": "Evidence", "aliases": ["@EV-NEST"]},
                "@ev:shared": {"type": "Evidence", "aliases": ["@EV-SHARED"]},
                "@ev:pruned": {"type": "Evidence", "aliases": ["@EV-PRUNED"], "metadata": {"status": "pruned"}},
                "@ev:pruned_child": {"type": "Evidence", "aliases": ["@EV-PRUNED-C"]},
            },
        }
        g = eval_gates.evaluate_graph(data)["gates"][0]
        self.assertTrue(g["survives"])
        # Total scoped non-pruned EV: parent, parent_def, gate, surv, shared, def, nested = 7
        self.assertEqual(g["evidence_count"], 7)
        # Surviving: gate, surv, shared = 3
        self.assertEqual(g["surviving_evidence_count"], 3)
        # Parent (excluding surviving): parent, parent_def = 2
        self.assertEqual(g["parent_evidence_count"], 2)
        # Defeated (excluding surviving & parent): def, nested = 2
        self.assertEqual(g["defeated_evidence_count"], 2)
        self.assertEqual(
            g["surviving_evidence_count"] + g["parent_evidence_count"] + g["defeated_evidence_count"],
            g["evidence_count"],
        )

    def test_evidence_breakdown_nested_falsification_gate(self) -> None:
        data = {
            "nodes": [
                "@c:p", "@g:outer_sup", "@g:inner_fals",
                "@c:trig", "@c:untrig", "@ev:trig", "@ev:untrig",
            ],
            "edges": [
                ["@c:trig", "@ev:trig", "supported_by"],
                ["@c:untrig", "@ev:untrig", "supported_by"],
            ],
            "attrs": {
                "@c:p": {"type": "Claim", "aliases": ["@P"], "children_ids": ["@g:outer_sup"]},
                "@g:outer_sup": {
                    "type": "Gate",
                    "qualifier": "OR",
                    "aliases": ["@G-OUTER"],
                    "parent_id": "@c:p",
                    "metadata": {"gate_role": "support"},
                    "children_ids": ["@g:inner_fals"],
                },
                "@g:inner_fals": {
                    "type": "Gate",
                    "qualifier": "AND",
                    "aliases": ["@G-FALS-AND"],
                    "parent_id": "@g:outer_sup",
                    "metadata": {"gate_role": "falsification"},
                    "children_ids": ["@c:trig", "@c:untrig"],
                },
                "@c:trig": {"type": "Claim", "aliases": ["@TRIG"], "metadata": {"triggered": "true"}},
                "@c:untrig": {"type": "Claim", "aliases": ["@UNTRIG"], "metadata": {"triggered": "false"}},
                "@ev:trig": {"type": "Evidence", "aliases": ["@EV-TRIG"]},
                "@ev:untrig": {"type": "Evidence", "aliases": ["@EV-UNTRIG"]},
            },
        }
        gates = {g["gate"]: g for g in eval_gates.evaluate_graph(data)["gates"]}
        # Both outer support gate and inner falsification AND gate survive (only 1 of 2 hinges triggered),
        # and BOTH must classify @EV-TRIG as defeated and @EV-UNTRIG as surviving.
        for alias in ("@G-OUTER", "@G-FALS-AND"):
            g = gates[alias]
            self.assertTrue(g["survives"])
            self.assertEqual(g["evidence_count"], 2)
            self.assertEqual(g["surviving_evidence_count"], 1)
            self.assertEqual(g["parent_evidence_count"], 0)
            self.assertEqual(g["defeated_evidence_count"], 1)


class TestBuildPaper(unittest.TestCase):
    def test_runs_from_outside_repo_root_with_default_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = pathlib.Path(tmpdir) / "nested" / "paper.md"
            proc = subprocess.run(
                [sys.executable, str(TOOLS_DIR / "build_paper.py"), "--out", str(out_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                check=True,
            )
            expected_core_modules = len(list((REPO_ROOT / "core").glob("*.md")))
            self.assertIn(f"{expected_core_modules} modules", proc.stdout)
            self.assertTrue(out_path.exists())
            content = out_path.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("# Human–AI Boundaries"))

    def test_no_output_dir_created_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = pathlib.Path(tmpdir) / "should_not_exist"
            out_path = out_dir / "paper.md"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_paper.py"),
                    "--prosedag-cmd",
                    f"{sys.executable} -c 'import sys; sys.exit(3)'",
                    "--out",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(out_dir.exists())

    def test_recursive_glob_and_empty_export_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            stub = tmp / "stub.py"
            stub.write_text(
                "import pathlib, sys\n"
                "out = pathlib.Path(sys.argv[sys.argv.index('--out-dir') + 1])\n"
                "(out / 'sub').mkdir(parents=True, exist_ok=True)\n"
                "(out / 'sub' / 'part.md').write_text('Hello from subdir\\n', encoding='utf-8')\n",
                encoding="utf-8",
            )
            out_path = tmp / "paper.md"
            subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_paper.py"),
                    "--prosedag-cmd",
                    f"{sys.executable} {stub}",
                    "--out",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Hello from subdir", out_path.read_text(encoding="utf-8"))

            empty_stub = tmp / "empty_stub.py"
            empty_stub.write_text(
                "import pathlib, sys\n"
                "out = pathlib.Path(sys.argv[sys.argv.index('--out-dir') + 1])\n"
                "out.mkdir(parents=True, exist_ok=True)\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_paper.py"),
                    "--prosedag-cmd",
                    f"{sys.executable} {empty_stub}",
                    "--out",
                    str(tmp / "empty.md"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("No Markdown files exported", proc.stderr)


class TestBuildViewer(unittest.TestCase):
    def _extract_embedded_json(self, html: str) -> dict:
        marker = '<script id="graph-data" type="application/json">'
        start = html.index(marker) + len(marker)
        end = html.index("</script>", start)
        return json.loads(html[start:end])

    def test_live_build_from_outside_repo_root(self) -> None:
        live_graph = json.loads(_export_live_graph_json())
        expected_nodes = len(live_graph["nodes"])
        expected_edges = len(live_graph["edges"])
        expected_core_modules = len(list((REPO_ROOT / "core").glob("*.md")))
        expected_attack_modules = len(
            [f for f in (REPO_ROOT / "attacks").glob("*.md") if f.name != "TEMPLATE.md"]
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = pathlib.Path(tmpdir) / "nested" / "graph.html"
            proc = subprocess.run(
                [sys.executable, str(TOOLS_DIR / "build_viewer.py"), "--out", str(out_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn(f"{expected_nodes} nodes, {expected_edges} edges", proc.stdout)
            self.assertTrue(out_path.exists())

            html = out_path.read_text(encoding="utf-8")
            self.assertNotIn("<script src=", html)
            self.assertNotIn("<link href=http", html)
            self.assertNotIn('<link href="http', html)
            self.assertNotIn("fetch(", html)

            payload = self._extract_embedded_json(html)
            self.assertEqual(payload["summary"]["total_nodes"], expected_nodes)
            self.assertEqual(payload["summary"]["total_edges"], expected_edges)
            self.assertEqual(len(payload["nodes"]), expected_nodes)
            self.assertEqual(len(payload["edges"]), expected_edges)

            by_alias = {n["alias"]: n for n in payload["nodes"]}
            self.assertIn("@ATK-FTS", by_alias)
            self.assertIn("@ATK-ALN", by_alias)
            self.assertTrue(by_alias["@ATK-FTS"]["active_threat"])
            self.assertEqual(by_alias["@ATK-FTS"]["attack_status"], "ACTIVE THREAT")
            self.assertFalse(by_alias["@ATK-ALN"]["active_threat"])
            self.assertEqual(by_alias["@ATK-ALN"]["attack_status"], "NEUTRALIZED")

            # Issue #24 epistemic states embedded on gates
            self.assertEqual(by_alias["@HAB-4.G"]["epistemic_state"], "CONTESTED")
            self.assertEqual(by_alias["@HAB-1.G"]["epistemic_state"], "PROVISIONAL")
            self.assertEqual(by_alias["@HAB-5.G"]["epistemic_state"], "UNCONTESTED")
            self.assertEqual(by_alias["@ALN-G"]["epistemic_state"], "DEFEATED")
            self.assertIn("@HAB-4.G", payload["alias_to_id"])

            # Relative module normalization (no absolute local paths; core/attacks separated)
            self.assertEqual(len(payload["summary"]["core_modules"]), expected_core_modules)
            self.assertEqual(len(payload["summary"]["attack_modules"]), expected_attack_modules)
            self.assertEqual(payload["summary"]["other_modules"], [])
            self.assertEqual(payload["summary"]["unscoped_open_oqs"], ["@OQ-3.2", "@OQ-3.4"])
            for n in payload["nodes"]:
                self.assertFalse(n["source_file"].startswith("/"), f"Absolute path leaked: {n['source_file']}")
                self.assertTrue(n["prose"].strip(), f"Empty prose for {n['alias']}")

            # No DOM XSS sinks in inline JS
            for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
                self.assertNotIn(sink, html)

            # Full prose enrichment includes text beyond lead_sentence for core nodes
            self.assertIn("Planetary Health Check 2026", by_alias["@HAB-1.A"]["prose"])
            self.assertEqual(by_alias["@HAB-4.G"]["active_refuters"], ["@ATK-FTS"])
            self.assertEqual(by_alias["@HAB-1.G"]["neutralized_refuters"], ["@ATK-ASI", "@ATK-TECH"])
            self.assertEqual(by_alias["@HAB-1.G"]["evidence_count"], 2)
            self.assertEqual(by_alias["@HAB-1.G"]["surviving_evidence_count"], 2)
            self.assertEqual(by_alias["@HAB-1.G"]["parent_evidence_count"], 0)
            self.assertEqual(by_alias["@HAB-1.G"]["defeated_evidence_count"], 0)
            self.assertEqual(by_alias["@HAB-5.G"]["evidence_count"], 1)
            self.assertEqual(by_alias["@HAB-5.G"]["surviving_evidence_count"], 0)
            self.assertEqual(by_alias["@HAB-5.G"]["parent_evidence_count"], 1)
            self.assertEqual(by_alias["@HAB-5.G"]["defeated_evidence_count"], 0)
            self.assertEqual(by_alias["@FTS-G"]["evidence_count"], 1)
            self.assertEqual(by_alias["@FTS-G"]["surviving_evidence_count"], 0)
            self.assertEqual(by_alias["@FTS-G"]["defeated_evidence_count"], 1)
            self.assertEqual(by_alias["@ALN-G"]["surviving_evidence_count"], 0)
            self.assertEqual(by_alias["@ALN-G"]["defeated_evidence_count"], 1)
            self.assertIn("evidence (S/T)", html)

    def test_input_and_json_only_mode(self) -> None:
        sample = {
            "nodes": ["@claim:a", "@gate:g", "@attack:x"],
            "edges": [
                ["@attack:x", "@claim:a", "refutes"],
                ["@claim:a", "@missing:node", "depends_on"],
                ["@claim:a", "@gate:g"],  # malformed 2-tuple ignored
            ],
            "attrs": {
                "@claim:a": {
                    "type": "Claim",
                    "aliases": ["@C-A"],
                    "topic": "Sample Claim",
                    "lead_sentence": "Only lead sentence.",
                    "source_file": "core/01_boundary_primitives.md",
                    "line": 3,
                    "children_ids": ["@gate:g"],
                },
                "@gate:g": {
                    "type": "Gate",
                    "qualifier": "AND",
                    "aliases": ["@G-A"],
                    "topic": "Sample Gate",
                    "lead_sentence": "Gate lead.",
                    "source_file": "core/01_boundary_primitives.md",
                    "line": 6,
                    "parent_id": "@claim:a",
                    "children_ids": [],
                },
                "@attack:x": {
                    "type": "Attack",
                    "aliases": ["@ATK-X"],
                    "topic": "Sample Attack",
                    "lead_sentence": "Attack lead.",
                    "source_file": "attacks/sample.md",
                    "line": 1,
                },
                # Duplicate alias key in attrs must NOT be iterated as an extra node
                "@C-A": {"type": "Claim", "aliases": ["@C-A"]},
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            in_path = tmp / "graph.json"
            out_path = tmp / "graph.html"
            in_path.write_text(json.dumps(sample), encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_viewer.py"),
                    "--input",
                    str(in_path),
                    "--json-only",
                    "--out",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = self._extract_embedded_json(out_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["total_nodes"], 3)
            self.assertEqual(payload["summary"]["total_edges"], 1)
            by_alias = {n["alias"]: n for n in payload["nodes"]}
            self.assertEqual(by_alias["@C-A"]["prose"], "Only lead sentence.")
            self.assertEqual(by_alias["@G-A"]["epistemic_state"], "CONTESTED")
            self.assertTrue(by_alias["@ATK-X"]["active_threat"])

    def test_escapes_script_tag_and_html_chars(self) -> None:
        sample = {
            "nodes": ["@claim:xss"],
            "edges": [],
            "attrs": {
                "@claim:xss": {
                    "type": "Claim",
                    "aliases": ["@XSS-1"],
                    "topic": "<b>Bold</b> & </script><script>alert(1)</script>",
                    "lead_sentence": "Breakout </script> & <img src=x onerror=alert(1)> \u2028\u2029",
                    "source_file": "../outside/secret.md",
                    "line": 1,
                }
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            in_path = tmp / "xss.json"
            out_path = tmp / "xss.html"
            in_path.write_text(json.dumps(sample), encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_viewer.py"),
                    "--input",
                    str(in_path),
                    "--out",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            html = out_path.read_text(encoding="utf-8")
            marker = '<script id="graph-data" type="application/json">'
            start = html.index(marker) + len(marker)
            end = html.index("</script>", start)
            raw_json_slice = html[start:end]

            self.assertNotIn("</script>", raw_json_slice)
            self.assertNotIn("<script>", raw_json_slice)
            self.assertNotIn("<img", raw_json_slice)
            self.assertNotIn("\u2028", raw_json_slice)
            self.assertNotIn("\u2029", raw_json_slice)
            self.assertIn("\\u003c/script\\u003e", raw_json_slice)

            payload = json.loads(raw_json_slice)
            node = payload["nodes"][0]
            self.assertEqual(node["topic"], "<b>Bold</b> & </script><script>alert(1)</script>")
            self.assertIn("</script>", node["prose"])

    def test_failure_modes_do_not_create_out_dir_or_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)

            # 1. Missing --input
            out_missing = tmp / "missing_dir" / "graph.html"
            proc_missing = subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_viewer.py"),
                    "--input",
                    str(tmp / "nope.json"),
                    "--out",
                    str(out_missing),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_missing.returncode, 1)
            self.assertFalse(out_missing.parent.exists())
            self.assertNotIn("Traceback", proc_missing.stderr)

            # 2. Invalid JSON
            bad_json = tmp / "bad.json"
            bad_json.write_text("{not-valid-json", encoding="utf-8")
            out_bad = tmp / "bad_dir" / "graph.html"
            proc_bad = subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_viewer.py"),
                    "--input",
                    str(bad_json),
                    "--out",
                    str(out_bad),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_bad.returncode, 1)
            self.assertFalse(out_bad.parent.exists())
            self.assertNotIn("Traceback", proc_bad.stderr)

            # 3. Failing --prosedag-cmd
            out_cmd = tmp / "cmd_dir" / "graph.html"
            proc_cmd = subprocess.run(
                [
                    sys.executable,
                    str(TOOLS_DIR / "build_viewer.py"),
                    "--prosedag-cmd",
                    f"{sys.executable} -c 'import sys; sys.exit(4)'",
                    "--out",
                    str(out_cmd),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_cmd.returncode, 1)
            self.assertFalse(out_cmd.parent.exists())
            self.assertNotIn("Traceback", proc_cmd.stderr)


    def test_empty_non_dict_malformed_types_and_traversal_fallback(self) -> None:
        # Import module directly for enrich_graph unit tests
        sys.path.insert(0, str(TOOLS_DIR))
        import build_viewer

        # 1. Empty graph
        empty = build_viewer.enrich_graph({"nodes": [], "edges": [], "attrs": {}})
        self.assertEqual(empty["summary"]["total_nodes"], 0)
        self.assertEqual(empty["summary"]["total_edges"], 0)

        # 2. Non-dict root raises ValueError (not AttributeError)
        for bad in ([], "hello", 123, None):
            with self.assertRaises(ValueError):
                build_viewer.enrich_graph(bad)  # type: ignore[arg-type]

        # 3. Malformed field types, bool line, non-UTF8 file, and real path traversal outside repo_root
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            repo_dir = tmp / "repo"
            repo_dir.mkdir()
            outside_secret = tmp / "secret.md"
            outside_secret.write_text("TOP SECRET CONTENT\n", encoding="utf-8")
            binary_file = repo_dir / "bin.dat"
            binary_file.write_bytes(b"\xff\xfe\x00\x80invalid-utf8")

            malformed = {
                "nodes": ["@c:1", "@c:1", "@c:2"],
                "edges": [],
                "attrs": {
                    "@c:1": {
                        "type": "Claim",
                        "aliases": "@NOT-A-LIST",
                        "children_ids": "@NOT-A-LIST",
                        "lead_sentence": "Safe lead 1.",
                        "source_file": "../secret.md",
                        "line": True,
                    },
                    "@c:2": {
                        "type": "Claim",
                        "aliases": ["@C2"],
                        "lead_sentence": "Safe lead 2.",
                        "source_file": "bin.dat",
                        "line": 1,
                    },
                },
            }
            enriched = build_viewer.enrich_graph(malformed, repo_root=repo_dir)
            self.assertEqual(enriched["summary"]["total_nodes"], 2)
            n1, n2 = enriched["nodes"]
            self.assertEqual(n1["aliases"], [])
            self.assertEqual(n1["children_ids"], [])
            self.assertIsNone(n1["line"])
            self.assertEqual(n1["prose"], "Safe lead 1.")
            self.assertNotIn("TOP SECRET", n1["prose"])
            self.assertEqual(n2["prose"], "Safe lead 2.")

        # 4. Non-dict JSON via CLI exits 1 without creating output dir
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            arr_json = tmp / "arr.json"
            arr_json.write_text("[]", encoding="utf-8")
            out_arr = tmp / "arr_dir" / "graph.html"
            proc = subprocess.run(
                [sys.executable, str(TOOLS_DIR / "build_viewer.py"), "--input", str(arr_json), "--out", str(out_arr)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(out_arr.parent.exists())
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
