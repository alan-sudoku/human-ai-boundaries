# Agent Guide (`human-ai-boundaries`)

Quick reference for AI sessions inspecting, querying, or editing this `proseDAG` repository.

## Repository Map

- `config/graph_config.json` — Active `proseDAG` ontology (node types, qualifiers, relations, `status`/`triggered`/`gate_role` metadata, containment defaults).
- `config/symbol_registry.md` — Canonical ASCII-only alias index across `core/` and `attacks/` (verify live counts with `prosedag_cli.py check`).
- `core/01_boundary_primitives.md` .. `06_falsifiability_hinges.md` — Six standalone thesis modules.
- `attacks/` — Zero-touch adversarial counter-models (`rival_01`–`rival_03`, `atk_false_ts_illusion`) and `TEMPLATE.md`.
- `appendices/` — Non-edge `[ref: ...]` catalogs (`open_questions.md`, `threat_models.md`, `retraction_log.md`, `scope_and_assumptions.md`).
- `tools/prosedag_cli.py` — Vendored standalone `proseDAG` runner (MIT license in `tools/LICENSE.prosedag`; no `prosedag` install needed).
- `tools/eval_gates.py` — Live `AND`/`OR` gate survivability and attack-status evaluator.
- `tools/build_paper.py` — Compiles `core/01..06` into a linear Markdown paper via `proseDAG` export.
- `tools/build_viewer.py` — Builds a self-contained offline interactive HTML graph viewer from `proseDAG` export and live `eval_gates.py` metrics.

## Key Structural Invariants

- **Keep `@ATK-FTS` open:** `@FTS-P2` and `@FTS-P3` are intentionally unrebutted pending further analysis. `tools/eval_gates.py` reports `@ATK-FTS` as `ACTIVE THREAT`, `@HAB-4.G` as `Gate Status: SURVIVES`, and `@HAB-4.0` as `DEFEATED (refuted_by: @ATK-FTS)`. Do not add premature rebuttals unless explicitly asked.
- **Falsification gate semantics:** `@HAB-6.G` is tagged `gate_role: falsification`. Its children (`@HAB-6.A`–`@HAB-6.D`) are tagged `triggered: false` until empirically overturned; `eval_gates.py` treats a falsification `OR` gate as `SURVIVES` only while zero hinges are triggered.
- **Support `OR` gates:** `@HAB-1.G`, `@HAB-2.G`, and `@HAB-3.G` are `OR` gates. Normative remedies `@HAB-3.C` and `@HAB-4.C` intentionally sit outside their descriptive parent gates.
- **Appendix pointers:** Use `[ref: @ALIAS]` in `appendices/` so catalog entries do not add causal edges.

## Validation & Query Commands

No `proseDAG` installation is required (`tools/prosedag_cli.py` is vendored; only the `markdown-it-py` package (imported as `markdown_it`) is needed if not already present). Derived artifacts under `dist/` are not tracked in Git—export JSON on demand whenever you need a machine-readable graph snapshot:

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

When adding or renaming nodes, update `config/symbol_registry.md` (and `appendices/open_questions.md` for new `@OQ-*` nodes), then re-run `check`, `lint`, and `eval_gates.py`.
