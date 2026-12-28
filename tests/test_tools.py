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
        self.assertEqual(report["total_nodes"], 87)
        self.assertEqual(report["total_edges"], 100)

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
        self.assertIn("# Gate Survivability Report (87 nodes, 100 edges)", md)
        self.assertIn("## Adversarial Counter-Models", md)
        self.assertIn("`@ATK-FTS`", md)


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
