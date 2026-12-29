# Attack Template

Copy the block below into a new file under `attacks/` (for example, `attacks/atk_my_critique.md`) and replace `@TARGET-ID` with a declared node alias from `core/`. Then validate it with `python3 tools/prosedag_cli.py . --config config/graph_config.json check --strict-metadata --strict-qualifiers`.

```markdown
# Attack: <Short Critique Title>

**Attack (Critique Topic) [@ATK-CUSTOM-1]:** Concise statement of the counter-model or falsifying condition [-> @TARGET-ID (refutes)].
> [meta: status] active

- **Evidence (Supporting Observation) [@EV-CUSTOM-1]:** Empirical or formal basis for the critique.
  > [meta: status] active
```
