#!/usr/bin/env python3
"""Concatenate core/01..06 into a single clean linear Markdown paper using proseDAG export.

Usage:
    python3 tools/build_paper.py --out dist/human_ai_boundaries_paper.md
    python3 tools/build_paper.py --prosedag-cmd "python3 /path/to/prosedag_cli.py" --out dist/paper.md
"""

from __future__ import annotations

import argparse
import pathlib
import shlex
import subprocess
import sys
import tempfile


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    default_cli = repo_root / "tools" / "prosedag_cli.py"

    parser = argparse.ArgumentParser(description="Build a linear Markdown paper from core/*.md via proseDAG.")
    parser.add_argument("--core-dir", default=str(repo_root / "core"), help="Directory containing core/*.md modules.")
    parser.add_argument("--config", default=str(repo_root / "config" / "graph_config.json"), help="Path to graph_config.json.")
    parser.add_argument("--out", default=str(repo_root / "dist" / "human_ai_boundaries_paper.md"), help="Output Markdown path.")
    parser.add_argument("--prosedag-cmd", default=None, help="Command to invoke prosedag CLI (defaults to vendored tools/prosedag_cli.py).")
    parser.add_argument("--headers", choices=["keep", "drop"], default="keep", help="Passed to prosedag export --headers.")
    args = parser.parse_args()

    core_dir = pathlib.Path(args.core_dir)
    out_path = pathlib.Path(args.out)

    if args.prosedag_cmd is None:
        cmd_prefix = [sys.executable, str(default_cli)]
    else:
        cmd_prefix = shlex.split(args.prosedag_cmd)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_out = pathlib.Path(tmpdir) / "exported"
        cmd = [
            *cmd_prefix,
            str(core_dir),
            "--config",
            args.config,
            "export",
            "--format",
            "markdown",
            "--headers",
            args.headers,
            "--out-dir",
            str(tmp_out),
        ]
        subprocess.run(cmd, check=True)

        exported_files = sorted(tmp_out.rglob("*.md"))
        if not exported_files:
            raise RuntimeError(f"No Markdown files exported from {core_dir}.")

        sections = [
            "# Human–AI Boundaries\n\n*Auto-generated linear edition from `core/` via `proseDAG`.*\n"
        ]
        for path in exported_files:
            sections.append(path.read_text(encoding="utf-8").strip())

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
        print(f"Wrote {out_path} ({len(exported_files)} modules).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
