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

    def test_snapshot_invariants_and_cli_json(self) -> None:
        snapshot = REPO_ROOT / "dist" / "graph.json"
        proc = subprocess.run(
            [sys.executable, str(TOOLS_DIR / "eval_gates.py"), "--input", str(snapshot), "--json"],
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
        data = json.loads((REPO_ROOT / "dist" / "graph.json").read_text(encoding="utf-8"))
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
