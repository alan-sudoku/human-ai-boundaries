# Human–AI Boundaries

> **Status: `v0.2.0`** — Standalone specification release with open-world epistemic gate evaluation, surviving-branch EV breakdown, offline interactive graph viewer, and Appendices C–D (`retraction_log.md`, `scope_and_assumptions.md`). Open empirical questions (`appendices/open_questions.md`) and active counter-model `@ATK-FTS` remain open for investigation.

A modular, Git-native specification of operational human–AI boundaries structured as a [proseDAG](https://github.com/prosedag/prosedag) dependency graph.

## Repository Layout

- `AGENTS.md` — Onboarding guide and structural invariants for AI sessions inspecting or editing the graph.
- `config/graph_config.json` — Active `proseDAG` ontology (node types, qualifiers, relations, `status`/`triggered`/`gate_role` metadata, containment defaults).
- `config/symbol_registry.md` — Canonical workspace alias registry (`@HAB-*`, `@EV-*`, `@OQ-*`, `@ATK-*`, `@REB-*`, `@<slug>-G`, `@<slug>-P*`).
- `core/` — Six standalone core modules (`01`–`06`) covering physical primitives, the verifiable split, passive domestication, multi-AI coordination, operational criteria, and falsifiability hinges.
- `attacks/` — Zero-touch adversarial counter-models (`rival_01`–`rival_03`, `atk_false_ts_illusion`) and a copy-paste `TEMPLATE.md`.
- `appendices/` — Indexed open-questions catalog (`open_questions.md`), operational threat models (`threat_models.md`), retraction log (`retraction_log.md`), and scope/assumptions (`scope_and_assumptions.md`).
- `tools/` — Vendored standalone `proseDAG` runner (`prosedag_cli.py`, MIT license in `LICENSE.prosedag`), gate survivability evaluator (`eval_gates.py`), linear paper builder (`build_paper.py`), and offline interactive graph viewer builder (`build_viewer.py`).

## Local Validation & Tooling

No `proseDAG` installation is required—the standalone runner is vendored directly at `tools/prosedag_cli.py` (if the `markdown-it-py` package—imported as `markdown_it`—is missing on a bare Python environment, run `pip install markdown-it-py`).

Run structural and lint checks across the full repository:

```bash
python3 tools/prosedag_cli.py . --config config/graph_config.json check --strict-metadata --strict-qualifiers --json
python3 tools/prosedag_cli.py . --config config/graph_config.json lint --strict-lint
```

Inspect individual nodes, edges, or dependencies:

```bash
python3 tools/prosedag_cli.py . --config config/graph_config.json show @HAB-4.0
python3 tools/prosedag_cli.py . --config config/graph_config.json ancestors @HAB-5.A
python3 tools/prosedag_cli.py . --config config/graph_config.json edges
```

Evaluate live `AND`/`OR` gate survivability (including `gate_role: falsification` hinges and `Parent Status`):

```bash
python3 tools/prosedag_cli.py . --config config/graph_config.json export --format json | python3 tools/eval_gates.py

# Or export a JSON snapshot on demand:
mkdir -p dist && python3 tools/prosedag_cli.py . --config config/graph_config.json export --format json > dist/graph.json
python3 tools/eval_gates.py --input dist/graph.json
```

Build a clean linear Markdown paper from `core/01..06` (stripping `proseDAG` syntax) or a self-contained offline interactive HTML graph viewer:

```bash
python3 tools/build_paper.py --out dist/human_ai_boundaries_paper.md
python3 tools/build_viewer.py --out dist/graph_viewer.html
```

## Contributing an Attack

Copy the fenced template in `attacks/TEMPLATE.md` into a new file under `attacks/`, point your `[-> @target (refutes)]` edge at any declared node in `core/`, and verify with `python3 tools/prosedag_cli.py . --config config/graph_config.json check --strict-metadata --strict-qualifiers`.
