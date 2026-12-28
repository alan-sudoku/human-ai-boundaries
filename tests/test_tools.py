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
        self.assertEqual(report["total_nodes"], 92)
        self.assertEqual(report["total_edges"], 105)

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
        self.assertIn("# Gate Survivability Report (92 nodes, 105 edges)", md)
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

        self.assertEqual(gates["@HAB-2.G"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@HAB-2.G"]["neutralized_refuters"], ["@ATK-ALN"])
        self.assertEqual(gates["@HAB-2.G"]["open_oqs"], ["@OQ-2.1", "@OQ-2.2"])
        self.assertEqual(gates["@HAB-2.G"]["evidence_count"], 3)

        self.assertEqual(gates["@HAB-3.G"]["epistemic_state"], "PROVISIONAL")
        self.assertEqual(gates["@HAB-3.G"]["neutralized_refuters"], ["@ATK-ALN"])
        self.assertEqual(gates["@HAB-3.G"]["open_oqs"], ["@OQ-3.1", "@OQ-3.3"])
        self.assertEqual(gates["@HAB-3.G"]["evidence_count"], 4)

        self.assertEqual(gates["@HAB-4.G"]["epistemic_state"], "CONTESTED")
        self.assertEqual(gates["@HAB-4.G"]["active_refuters"], ["@ATK-FTS"])
        self.assertEqual(gates["@HAB-4.G"]["open_oqs"], ["@OQ-4.1", "@OQ-4.2", "@OQ-4.3", "@OQ-4.4"])
        self.assertEqual(gates["@HAB-4.G"]["evidence_count"], 0)

        self.assertEqual(gates["@HAB-5.G"]["epistemic_state"], "UNCONTESTED")
        self.assertEqual(gates["@HAB-5.G"]["open_oqs"], ["@OQ-5.1", "@OQ-5.2", "@OQ-5.3", "@OQ-5.4"])
        self.assertEqual(gates["@HAB-5.G"]["evidence_count"], 1)

        self.assertEqual(gates["@HAB-6.G"]["epistemic_state"], "UNCONTESTED")
        self.assertEqual(gates["@HAB-6.G"]["open_oqs"], ["@OQ-6.1", "@OQ-6.2"])
        self.assertEqual(gates["@HAB-6.G"]["evidence_count"], 0)

        self.assertEqual(gates["@FTS-G"]["epistemic_state"], "CONTESTED")
        self.assertEqual(gates["@FTS-G"]["active_refuters"], ["@REB-FTS-1"])
        self.assertEqual(gates["@FTS-G"]["open_oqs"], ["@OQ-FTS-1"])
        self.assertEqual(gates["@FTS-G"]["evidence_count"], 1)

        for defeated_gate, rebs, oqs in (
            ("@ALN-G", ["@REB-ALN-1", "@REB-ALN-2"], ["@OQ-ALN-1"]),
            ("@ASI-G", ["@REB-ASI-1", "@REB-ASI-2"], ["@OQ-ASI-1"]),
            ("@TECH-G", ["@REB-TECH-1", "@REB-TECH-2"], ["@OQ-TECH-1"]),
        ):
            self.assertEqual(gates[defeated_gate]["epistemic_state"], "DEFEATED")
            self.assertEqual(gates[defeated_gate]["active_refuters"], rebs)
            self.assertEqual(gates[defeated_gate]["open_oqs"], oqs)
            self.assertEqual(gates[defeated_gate]["evidence_count"], 1)

        self.assertEqual(report["unscoped_open_oqs"], ["@OQ-3.2", "@OQ-3.4"])

        md = eval_gates.format_markdown(report)
        self.assertIn("**CONTESTED (4 open OQs)**", md)
        self.assertIn("**UNCONTESTED (4 open OQs)**", md)
        self.assertIn("**UNCONTESTED (2 open OQs)**", md)
        self.assertIn("**PROVISIONAL (1 open OQ)**", md)
        self.assertIn("**PROVISIONAL (2 open OQs)**", md)
        self.assertIn("`@OQ-3.2`, `@OQ-3.4`", md)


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
            self.assertIn("6 modules", proc.stdout)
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


if __name__ == "__main__":
    unittest.main()
