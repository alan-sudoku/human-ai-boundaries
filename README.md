# Human–AI Boundaries

> **Status: Working Draft (`draft/v0-extraction`)** — Active pre-release workspace. Structure, claims, and formal definitions are under iterative development.

A modular, Git-native specification of operational human–AI boundaries structured as a [proseDAG](https://github.com/prosedag/prosedag) dependency graph.

## Repository Layout

- `config/graph_config.json` — Active `proseDAG` ontology (node types, qualifiers, relations, metadata, containment defaults).
- `config/symbol_registry.md` — Canonical workspace alias registry (`@HAB-*`, `@EV-*`, `@OQ-*`, `@ATK-*`, `@REB-*`).
- `core/` — Standalone core modules (`01`–`06`), targeting ~1,000–1,800 words per file.
- `appendices/` — Extended open-question catalogs and operational threat models.
- `attacks/` — Zero-touch adversarial counter-models and critiques referencing `core/` nodes without modifying them.

## Local Validation

Install [proseDAG](https://github.com/prosedag/prosedag) (`v0.4.2+`):

```bash
pip install git+https://github.com/prosedag/prosedag@v0.4.2
```

Run structural and lint checks:

```bash
prosedag core/ --config config/graph_config.json check --strict-metadata --strict-qualifiers --json
prosedag core/ --config config/graph_config.json lint --strict-lint
```

Export clean plain Markdown (stripping `proseDAG` syntax):

```bash
prosedag core/ --config config/graph_config.json export --format markdown --out-dir dist/
```

## Contributing an Attack

Copy the fenced template in `attacks/TEMPLATE.md` into a new file under `attacks/`, point your `[-> @target (refutes)]` edge at any declared node in `core/`, and verify with `prosedag . --config config/graph_config.json check --strict-metadata --strict-qualifiers`.
