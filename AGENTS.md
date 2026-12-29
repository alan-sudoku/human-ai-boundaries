# Agent Guide (`human-ai-boundaries`)

Quick reference for AI sessions that inspect, query, or edit this `proseDAG` repository.

## Repository map

- `config/graph_config.json`: Active `proseDAG` ontology (node types, qualifiers, relations, `status`/`triggered`/`gate_role` metadata, containment defaults).
- `config/symbol_registry.md`: Canonical ASCII-only alias index across `core/` and `attacks/` (check live counts with `prosedag_cli.py check`).
- `core/01_boundary_primitives.md` .. `06_falsifiability_hinges.md`: Six standalone thesis modules.
- `attacks/`: Zero-touch adversarial counter-models (`rival_01`–`rival_03`, `atk_false_ts_illusion`) and `TEMPLATE.md`.
- `appendices/`: Non-edge `[ref: ...]` catalogs (`open_questions.md`, `threat_models.md`, `retraction_log.md`, `scope_and_assumptions.md`).
- `tools/prosedag_cli.py`: Vendored standalone `proseDAG` runner (MIT license in `tools/LICENSE.prosedag`, no `prosedag` install needed).
- `tools/eval_gates.py`: Live `AND`/`OR` gate survivability and attack-status evaluator.
- `tools/build_paper.py`: Compiles `core/01..06` into a linear Markdown paper from `proseDAG` export.
- `tools/build_viewer.py`: Builds a self-contained offline interactive HTML graph viewer from `proseDAG` export and live `eval_gates.py` metrics.

## Key structural invariants

- **Do not close `@ATK-FTS`:** Leave `@FTS-P2` and `@FTS-P3` unrebutted pending further analysis. `tools/eval_gates.py` reports `@ATK-FTS` as `ACTIVE THREAT`, `@HAB-4.G` as `Gate Status: SURVIVES`, and `@HAB-4.0` as `DEFEATED (refuted_by: @ATK-FTS)`. Do not add premature rebuttals unless explicitly asked.
- Falsification gate semantics: `@HAB-6.G` carries `gate_role: falsification`, and its children (`@HAB-6.A`–`@HAB-6.D`) carry `triggered: false` until empirical evidence overturns them. `eval_gates.py` marks a falsification `OR` gate as `SURVIVES` only when zero hinges trigger.
- Support `OR` gates: `@HAB-1.G`, `@HAB-2.G`, and `@HAB-3.G` are `OR` gates. Normative remedies `@HAB-3.C` and `@HAB-4.C` intentionally sit outside their descriptive parent gates.
- Appendix pointers: Use `[ref: @ALIAS]` in `appendices/` so catalog entries do not add causal edges.

## Validation and query commands

You do not need to install `proseDAG`. This repo includes `tools/prosedag_cli.py`, and a bare Python environment needs only `markdown-it-py` (imported as `markdown_it`). Git does not track derived artifacts under `dist/`. Export JSON on demand whenever you need a machine-readable graph snapshot:

```bash
python3 tools/prosedag_cli.py . --config config/graph_config.json check --strict-metadata --strict-qualifiers --json
python3 tools/prosedag_cli.py . --config config/graph_config.json lint --strict-lint
python3 tools/prosedag_cli.py . --config config/graph_config.json export --format json | python3 tools/eval_gates.py

# Export a JSON graph snapshot on demand (untracked under dist/)
mkdir -p dist && python3 tools/prosedag_cli.py . --config config/graph_config.json export --format json > dist/graph.json

# Single-node and graph inspection
python3 tools/prosedag_cli.py . --config config/graph_config.json show @HAB-4.0
python3 tools/prosedag_cli.py . --config config/graph_config.json ancestors @HAB-5.A
python3 tools/prosedag_cli.py . --config config/graph_config.json descendants @HAB-1.0
python3 tools/prosedag_cli.py . --config config/graph_config.json edges
python3 tools/prosedag_cli.py . --config config/graph_config.json refs
python3 tools/prosedag_cli.py . --config config/graph_config.json search "sycophancy"

# Build linear Markdown paper and offline interactive graph viewer
python3 tools/build_paper.py --out dist/human_ai_boundaries_paper.md
python3 tools/build_viewer.py --out dist/graph_viewer.html
```

If you add or rename nodes, update `config/symbol_registry.md`. If you add new `@OQ-*` nodes, also update `appendices/open_questions.md`. Then run `check`, `lint`, and `eval_gates.py`.
