# Human–AI Boundaries

> **Status: Working Draft (`draft/v0-extraction`)** — Active pre-release workspace. Structure, claims, and formal definitions are under iterative development.

A modular, Git-native specification of operational human–AI boundaries structured as a [proseDAG](https://github.com/prosedag/prosedag) dependency graph.

## Repository Layout

- `config/graph_config.json` — Active `proseDAG` ontology (node types, qualifiers, relations, metadata, containment defaults).
- `config/symbol_registry.md` — Canonical workspace alias registry (`@HAB-*`, `@EV-*`, `@OQ-*`, `@ATK-*`, `@REB-*`).
- `core/` — Six standalone core modules (`01`–`06`) covering physical primitives, the verifiable split, passive domestication, multi-AI coordination, operational criteria, and falsifiability hinges.
- `attacks/` — Zero-touch adversarial counter-models (`rival_01`–`rival_03`, `atk_false_ts_illusion`) and a copy-paste `TEMPLATE.md`.
- `appendices/` — Indexed open-questions catalog (`open_questions.md`) and operational threat models (`threat_models.md`).
- `tools/` — Gate survivability evaluator (`eval_gates.py`) and linear paper builder (`build_paper.py`).

## Local Validation & Tooling

Install [proseDAG](https://github.com/prosedag/prosedag) (`v0.4.2+`):

```bash
pip install git+https://github.com/prosedag/prosedag@v0.4.2
```

Run structural and lint checks across the full repository:

```bash
prosedag . --config config/graph_config.json check --strict-metadata --strict-qualifiers --json
prosedag . --config config/graph_config.json lint --strict-lint
```

Evaluate live `AND`/`OR` gate survivability and active counter-models:

```bash
prosedag . --config config/graph_config.json export --format json | python3 tools/eval_gates.py
```

Build a clean linear Markdown paper from `core/01..06` (stripping `proseDAG` syntax):

```bash
python3 tools/build_paper.py --out dist/human_ai_boundaries_paper.md
```

## Contributing an Attack

Copy the fenced template in `attacks/TEMPLATE.md` into a new file under `attacks/`, point your `[-> @target (refutes)]` edge at any declared node in `core/`, and verify with `prosedag . --config config/graph_config.json check --strict-metadata --strict-qualifiers`.
