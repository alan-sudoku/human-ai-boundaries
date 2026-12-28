# Symbol Registry

Canonical workspace alias registry for `human-ai-boundaries`. All aliases are ASCII-only and globally unique across `core/`, `appendices/`, and `attacks/`.

## Namespace Conventions

| Prefix | Scope | Example |
| :--- | :--- | :--- |
| `@HAB-<sec>.<item>` | Core claims and structural gates | `@HAB-2.0`, `@HAB-2.A`, `@HAB-2.G` |
| `@EV-<sec>.<n>` | Observable empirical anchors | `@EV-2.1` |
| `@OQ-<sec>.<n>` | Open questions (`Empirical`, `Formal`, `Conceptual`, `Design`) | `@OQ-2.1` |
| `@ATK-<slug>` | Standalone adversarial counter-models in `attacks/` | `@ATK-ALN` |
| `@REB-<slug>-<n>` | Structured rebuttals in `attacks/` | `@REB-ALN-1` |

## Registered Aliases (Phase 1 Vertical Slice)

| Alias | File | Type | Topic |
| :--- | :--- | :--- | :--- |
| `@HAB-2.0` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Verifiable Grounding Split |
| `@HAB-2.G` | `core/02_verifiable_split.md` | `Gate [AND]` | Non-Substitutability Gate |
| `@HAB-2.A` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Verifiable Domain Split |
| `@EV-2.1` | `core/02_verifiable_split.md` | `Evidence` | Verifier Self-Play Gains |
| `@HAB-2.B` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Closed-Loop Drift |
| `@EV-2.2` | `core/02_verifiable_split.md` | `Evidence` | A-Lab Correction Audit |
| `@EV-2.3` | `core/02_verifiable_split.md` | `Evidence` | Recursive Collapse Studies |
| `@OQ-2.1` | `core/02_verifiable_split.md` | `Sub-question [Empirical]` | Cross-Lab Drift Bounds |
| `@HAB-2.C` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Physical Embedding Gap |
| `@OQ-2.2` | `core/02_verifiable_split.md` | `Sub-question [Design]` | Consequence-Bearing Loops |
| `@HAB-3.0` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Passive Domestication |
| `@HAB-3.G` | `core/03_passive_domestication.md` | `Gate [AND]` | Variance Collapse Gate |
| `@HAB-3.A` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Algorithmic Homogenization |
| `@EV-3.1` | `core/03_passive_domestication.md` | `Evidence` | Homogenization Experiments |
| `@HAB-3.B` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Framing Offloading Atrophy |
| `@EV-3.2` | `core/03_passive_domestication.md` | `Evidence` | Neural Engagement Drop |
| `@EV-3.3` | `core/03_passive_domestication.md` | `Evidence` | Non-Stationary Tap Freeze |
| `@OQ-3.1` | `core/03_passive_domestication.md` | `Sub-question [Empirical]` | Atrophy Reversibility Horizon |
| `@HAB-3.C` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Optimal Friction Boundary |
| `@OQ-3.2` | `core/03_passive_domestication.md` | `Sub-question [Design]` | Friction Calibration Metrics |
| `@ATK-ALN` | `attacks/rival_03_pure_alignment.md` | `Attack` | Pure Alignment Sufficiency |
| `@ALN-G` | `attacks/rival_03_pure_alignment.md` | `Gate [AND]` | Oversight Sufficiency Gate |
| `@ALN-P1` | `attacks/rival_03_pure_alignment.md` | `Claim [Conjecture]` | Scalable Oversight Suffices |
| `@EV-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Evidence` | Data Accumulation Scaling |
| `@ALN-P2` | `attacks/rival_03_pure_alignment.md` | `Claim [Conjecture]` | Elite Panel Verification |
| `@OQ-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Sub-question [Empirical]` | Oversight Diversity Threshold |
| `@REB-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Rebuttal` | Pipeline Freeze Failure |
| `@REB-ALN-2` | `attacks/rival_03_pure_alignment.md` | `Rebuttal` | Committee Variance Deficit |
| `@EV-ALN-2` | `attacks/rival_03_pure_alignment.md` | `Evidence` | Correlated Expert Errors |
