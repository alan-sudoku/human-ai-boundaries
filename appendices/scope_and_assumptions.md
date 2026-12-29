# Appendix D: Scope Boundaries & Background Assumptions

This appendix collects the repository-wide validity envelope, operational scope boundaries, and explicit exclusions for `human-ai-boundaries` (`v0.2.0`) in one non-graph document, complementing `appendices/retraction_log.md` (Appendix C). Every pointer uses non-edge `[ref: @ALIAS]` syntax so this file remains in `files_without_nodes` with zero causal edges and zero node declarations.

> **Non-exhaustive by design:** Enumerating key validity boundaries here is intentionally **non-exhaustive**. It documents the primary assumptions and exclusions governing `core/` without introducing a finite list of `Assumption` nodes that could imply false completeness (Issue `#26`, deferred).
>
> **Active-threat boundary:** [ref: @ATK-FTS] (supported by [ref: @FTS-P2] and [ref: @FTS-P3]) is an **active in-scope adversarial threat** rather than an Appendix D exclusion; nothing in this appendix closes or narrows it.

## Core Validity Envelope (2026–2040)

- **Temporal horizon (`2026–2040`):** All core claims, empirical tensions, and falsification hinges are scoped to observable near-term physical, institutional, and empirical tests within `2026–2040` ([ref: @HAB-1.0], [ref: @OQ-3.4], [ref: @OQ-5.5], [ref: @HAB-6.G]). Claims outside this window are excluded rather than extrapolated as speculative multi-century forecasts.
- **Stationary vs. non-stationary regime boundary:** The boundary between stationary/interpolative regimes and non-stationary/novelty-bearing regimes is encoded directly inside existing graph nodes—across the verifiable split ([ref: @HAB-2.A], [ref: @HAB-2.B]), supporting empirical evidence ([ref: @EV-2.3], [ref: @EV-3.3]), the falsifiability framework ([ref: @HAB-6.0], [ref: @HAB-6.B]), and the alignment rebuttal ([ref: @REB-ALN-1])—rather than duplicated as standalone `Scope` nodes.
- **Unit of analysis (`RL-01`):** Core claims evaluate *collective and institutional* variance and framing pipelines ([ref: @HAB-3.0], [ref: @HAB-3.G], [ref: @HAB-3.A], [ref: @HAB-3.B]), not isolated individual cognition. See `appendices/retraction_log.md` (`RL-01`).

## Operational Scope Boundaries

- **Deliberative-timescale boundary ([ref: @HAB-5.B]):** Proposer-Auditor (P-A) loops govern deliberative-timescale decisions where a full verification cycle can complete before action. Sub-deliberation automated control loops (e.g., machine-speed trading, active cyber defense, grid or swarm actuation) fall outside live P-A cycles and require upstream pre-audited hard envelopes, rate limits, and automatic circuit breakers ([ref: @HAB-5.B], [ref: @HAB-5.C], `appendices/threat_models.md` §2–§3).
- **Structural vs. individual monitoring boundary ([ref: @HAB-5.B], [ref: @OQ-5.5]):** Provenance auditing ([ref: @HAB-5.A]) and oversight monitoring are bounded to structural/aggregate telemetry plus current-state competence verification in scheduled tool-free drills. Predictive individual intent modeling, auditor veto-modeling, and pre-emptive behavioral nudging are prohibited ([ref: @HAB-5.B], [ref: @OQ-5.5], [ref: @EV-3.4]).
- **Delegated tool interlocks vs. institutional bypass ([ref: @HAB-5.C], [ref: @OQ-4.4]):** Tier 0–2 action interlocks (`appendices/threat_models.md` §3) govern delegated tool permissions inside human-controlled institutions. They are distinct from institutional-bypass autonomy ($T_a < T_d$, [ref: @OQ-4.4]), which requires separate tracking beyond toolchain permissions.

## Explicit Exclusions & Upstream `entropic_compact` Dispositions

| ID | Excluded / Scoped Formulation | Source | Disposition | Active 2026–2040 Boundary / Replacement |
| :--- | :--- | :--- | :--- | :--- |
| `RL-05` | Extraterrestrial civilizations / Fermi counterexamples as falsification criteria | `entropic_compact` `§R5` (2026-05-09); `appendices/retraction_log.md` | Excluded (unfalsifiable) | Falsification is restricted to observable 2026–2040 empirical tests under [ref: @HAB-6.G]. *(Note: "off-planet compute" is not an active premise in `core/`, `attacks/`, `appendices/`, or `entropic_compact`.)* |
| `RL-06` | Post-$T_s$ residual orthogonality categories (Hume's is–ought restatement; Pearl Level 3) | `human-ai-boundaries` Issue `#17`; `appendices/retraction_log.md` | Excluded (`REJECT_OUT_OF_SCOPE`) | Excluded to protect falsifiability of [ref: @HAB-6.B] under [ref: @HAB-6.G]; normative specification-origination under irreversible stakes is handled operationally through [ref: @HAB-2.C]. |
| `OQ-EC.20` | Temporal discounting of long-tail physical dependencies (`500`-year vs. `>10,000`-year civilizational trajectories) | `entropic_compact_overview.md` (`OQ-EC.20`, §5/§7/§8 cross-refs; lines `686–698`) | Scoped out beyond 2026–2040 | Not imported as an `@OQ-*` node. Near-term stock-flow proxies and bilateral trade-off guardrails are retained in `appendices/retraction_log.md` §2 ([ref: @HAB-1.A], [ref: @HAB-1.B], [ref: @OQ-4.2]). |
| `OQ-EC.21` | Biological / genome selection as an upstream intervention pathway ("domestication with reversed sign" violating the *unconstrained source* requirement; genome $\to$ orthogonality disposition modeling and generational feedback) | `entropic_compact_overview.md` (`OQ-EC.21`, §2 joint closure & genome selection closure; lines `106`, `110`, `700–707`); `core/03_passive_domestication.md` line `23` | Excluded (out of 2026–2040 operational scope) | Explicitly excluded alongside [ref: @OQ-3.3] (`core/03_passive_domestication.md` line `23`); generational biological selection lies outside near-term institutional governance controls. |
| `OQ-EC.22` | Neurochemical intervention pathway (direct modulation of neurotransmitter/receptor systems via substance access control, information asymmetry, and population-wide uniformity regimes) | `entropic_compact_overview.md` (`OQ-EC.22`, §2 neurochemical intervention scope; lines `112`, `709–716` — note SQ2/SQ4 carry stale `§5` self-refs); `core/03_passive_domestication.md` line `23` | Excluded (out of 2026–2040 operational scope) | Explicitly excluded as "civilisational neurochemical regimes" alongside [ref: @OQ-3.3] (`core/03_passive_domestication.md` line `23`, covering both individual direct modulation and population-level uniformity in SQ4); direct pharmacological modulation is distinct from environmental management and P-A toolchain governance. |
| `FEP` | Unoperationalized Free Energy Principle (FEP) phase transitions | `core/03_passive_domestication.md` line `23` ([ref: @OQ-3.3]) | Excluded (unoperationalized) | Explicitly excluded alongside generational genome selection (`OQ-EC.21`) and civilizational neurochemical regimes (`OQ-EC.22`) under [ref: @OQ-3.3] to keep passive-domestication claims anchored to observable `2026–2040` empirical metrics. |

## Revisit Triggers for First-Class `Scope` Nodes (Issue `#26`)

`config/graph_config.json` intentionally remains at **6 node types** (`Claim`, `Gate`, `Evidence`, `Attack`, `Rebuttal`, `Sub-question`). The older raw source (`entropic_compact_overview.md`) accumulated **101** `*Scope (*` bullets (compared with **61** `*Argument (*` and **8** `*Closure (*` bullets), turning `Scope` into an overloaded catch-all that diluted graph structure.

Re-enable `tools/prosedag_cli.py`'s built-in `Scope` type and `qualified_by` relation only if at least one of the following triggers occurs:

1. **Executable regime toggling:** `tools/eval_gates.py` requires conditional evaluation over regime flags (e.g., toggling `non-stationary` or `post-2040` to recompute gate survivability).
2. **Cross-module duplication drift:** A single background assumption is duplicated across `3+` modules in `core/` and begins drifting out of sync.

If either trigger fires, coordinate the ontology expansion across `config/graph_config.json`, `tools/eval_gates.py`, `tools/build_viewer.py`, `config/symbol_registry.md`, `AGENTS.md`, and `tests/test_tools.py` in a single reviewed change.
