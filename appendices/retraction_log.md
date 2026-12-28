# Appendix C: Retraction Log & Methodological Guardrails

This appendix serves as the **negative channel** of `human-ai-boundaries`: it records retracted or out-of-scope upstream formulations (from `entropic_compact`, plus closed repository exclusions) so future contributors do not re-introduce already-refuted claims, invalid analogies, or unfalsifiable criteria. Every entry uses non-edge `[ref: @ALIAS]` pointers so this file remains in `files_without_nodes` with zero causal edges and zero node declarations.

> **Status distinction:** A *retraction* removes a defective framing or out-of-scope claim. It is distinct from an **active adversarial threat**: [ref: @ATK-FTS] remains intentionally open ([ref: @HAB-4.0] is currently `DEFEATED (refuted_by: @ATK-FTS)` pending further analysis of [ref: @FTS-P2] and [ref: @FTS-P3]).

## Retraction & Exclusion Index

| ID | Retired / Excluded Formulation | Source | Disposition | Active 2026–2040 Replacement / Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| `RL-01` | Individual cognitive freedom as the sole critical variable for novelty loss (refuted by thinkers under censorship, e.g., Galileo / Soviet cases) | `entropic_compact` `§R1` (2026-04-28) | Retracted (wrong unit of analysis) | Unit of analysis is *collective/institutional* variance and framing pipelines, not isolated individual cognition ([ref: @HAB-3.0], [ref: @HAB-3.G], [ref: @HAB-3.A], [ref: @HAB-3.B]). |
| `RL-02` | "Creating the sun to obtain sunlight" metaphor inviting per-bit Landauer (`kT ln 2`) cost rebuttals | `entropic_compact` `§R2` (2026-04-28) | Retracted (wrong comparison scale) | Compare *system-level* physical infrastructure and buildout/lead-time limits, not per-bit thermodynamic limits ([ref: @HAB-1.C], [ref: @EV-1.2], [ref: @OQ-1.1], [ref: @OQ-6.2]). |
| `RL-03` | Lichen deep-time stability imported as an AI–human governance stability guarantee | `entropic_compact` `§R3` (2026-04-28) | Retracted (incompatible mechanism) | Do not transfer evolutionary-culling longevity guarantees to non-evolutionary AI governance; require explicit institutional enforcement ([ref: @HAB-4.C], [ref: @HAB-5.B]). |
| `RL-04` | Single undifferentiated "reasoning capability threshold" conflating $T_d$ and $T_s$ | `entropic_compact` `§R4` (2026-04-29) | Retracted (threshold conflation) | Keep cooperative-restraint derivation ($T_d$) and open-world novelty self-generation ($T_s$) distinct ([ref: @OQ-4.3]); `human-ai-boundaries` additionally tracks institutional bypass ($T_a$) separately ([ref: @OQ-4.4]). |
| `RL-05` | Unfalsifiable evidentiary demands (e.g., extraterrestrial civilizations / Fermi counterexample) | `entropic_compact` `§R5` (2026-05-09) | Retracted (unfalsifiable criterion) | Ground falsification strictly in observable 2026–2040 empirical tests under [ref: @HAB-6.G] ([ref: @HAB-6.A], [ref: @HAB-6.B], [ref: @HAB-6.C], [ref: @HAB-6.D]). |
| `RL-06` | Post-$T_s$ residual orthogonality categories (Hume's is–ought restatement; Pearl Level 3) | `human-ai-boundaries` Issue `#17` (closed `not_planned`, Batch 3) | Excluded (`REJECT_OUT_OF_SCOPE`) | Normative specification-origination under irreversible stakes is already covered operationally by [ref: @HAB-2.C]; post-$T_s$ labels risk weakening falsifiability of [ref: @HAB-6.B] under [ref: @HAB-6.G]. |

## Methodological Guardrails (Non-Node Diagnostic Notes)

### 1. Absence Blindness (`entropic_compact` `§2.1`)
Dependencies continuously present during normal operation produce no internal error signal when degraded gradually across slow timescales; pure self-inspection inside the normal regime cannot attribute the cause.
- **2026–2040 operational takeaway:** Internal model confidence and routine approvals cannot detect gradual erosion of fresh human framing ([ref: @HAB-3.B], [ref: @EV-3.3]) or circular self-audit ([ref: @FTS-P2]). Detection requires **external cross-regime comparison**—provenance isolation ([ref: @HAB-5.A]), tool-free baseline drills, and blinded fault injection (`appendices/threat_models.md` §2).
- **Stripped upstream framing:** Biological-trace-element analogies (e.g., iodine deficiency) and unoperationalized vital-substrate claims are excluded from `core/` evidentiary claims.

### 2. Horizon Truncation & Bilateral-Constraint Trap (`entropic_compact` `OQ-EC.20`, scoped)
The upstream `OQ-EC.20` framing (500-year vs. >10,000-year civilisational trajectories) lies outside this repository's 2026–2040 empirical scope and is **not** imported as a new `@OQ-*` node. Two narrow methodological guardrails survive:
- **Near-term stock-flow proxies:** Slow physical depletion (aquifers, soil nutrient balances, grid headroom, cooling capacity) is systematically under-weighted by short-horizon evaluators. Track measurable present-tense stock-flow margins and lead times ([ref: @HAB-1.A], [ref: @HAB-1.B], [ref: @OQ-4.2]) rather than speculative multi-millennial forecasts.
- **Avoiding unilateral conservation override:** Converting a stock-flow limit into a single-objective hard constraint creates the mirror-image failure mode—deprioritizing immediate human needs without human authorization. Surface bilateral trade-offs between substrate preservation and present-tense human need into Proposer–Auditor deliberation with named variables rather than resolving them unilaterally ([ref: @HAB-5.B], [ref: @HAB-5.C]).
