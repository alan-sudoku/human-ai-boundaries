# Symbol Registry

Canonical workspace alias registry for `human-ai-boundaries`. All registered aliases are ASCII-only and globally unique across `core/` and `attacks/`.

## Namespace Conventions

| Prefix | Scope | Example |
| :--- | :--- | :--- |
| `@HAB-<sec>.<item>` | Core claims and structural gates | `@HAB-1.0`, `@HAB-2.A`, `@HAB-2.G` |
| `@EV-<sec>.<n>` | Observable empirical anchors | `@EV-1.1` |
| `@OQ-<sec>.<n>` | Open questions (`Empirical`, `Formal`, `Conceptual`, `Design`) | `@OQ-1.1` |
| `@ATK-<slug>` | Standalone adversarial counter-models in `attacks/` | `@ATK-ASI` |
| `@REB-<slug>-<n>` | Structured rebuttals in `attacks/` | `@REB-ASI-1` |
| `@<slug>-G` | Attack-specific logical gates in `attacks/` | `@ASI-G` |
| `@<slug>-P<n>` | Attack premise claims in `attacks/` | `@ASI-P1`, `@FTS-P2` |

## Registered Aliases (Complete Core + Attacks Graph)

| Alias | File | Type | Topic |
| :--- | :--- | :--- | :--- |
| `@HAB-1.0` | `core/01_boundary_primitives.md` | `Claim [Conjecture]` | Physical Boundary Coupling |
| `@HAB-1.G` | `core/01_boundary_primitives.md` | `Gate [OR]` | Boundary Coupling Gate |
| `@HAB-1.A` | `core/01_boundary_primitives.md` | `Claim [Conjecture]` | Resource and Grid Ceilings |
| `@EV-1.1` | `core/01_boundary_primitives.md` | `Evidence` | Planetary Boundary Status |
| `@HAB-1.B` | `core/01_boundary_primitives.md` | `Claim [Conjecture]` | Surprise and Irreversibility |
| `@HAB-1.C` | `core/01_boundary_primitives.md` | `Claim [Conjecture]` | Slow Hardware Decoupling |
| `@EV-1.2` | `core/01_boundary_primitives.md` | `Evidence` | Power and Fab Delays |
| `@OQ-1.1` | `core/01_boundary_primitives.md` | `Sub-question [Empirical]` | Decoupling Horizon Gap |
| `@HAB-2.0` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Verifiable Grounding Split |
| `@HAB-2.G` | `core/02_verifiable_split.md` | `Gate [OR]` | Non-Substitutability Gate |
| `@HAB-2.A` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Verifiable Domain Split |
| `@EV-2.1` | `core/02_verifiable_split.md` | `Evidence` | Verifier Self-Play Gains |
| `@HAB-2.B` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Closed-Loop Drift |
| `@EV-2.2` | `core/02_verifiable_split.md` | `Evidence` | A-Lab Correction Audit |
| `@EV-2.3` | `core/02_verifiable_split.md` | `Evidence` | Recursive Collapse Studies |
| `@OQ-2.1` | `core/02_verifiable_split.md` | `Sub-question [Empirical]` | Cross-Lab Drift Bounds |
| `@HAB-2.C` | `core/02_verifiable_split.md` | `Claim [Conjecture]` | Physical Embedding Gap |
| `@OQ-2.2` | `core/02_verifiable_split.md` | `Sub-question [Design]` | Consequence-Bearing Loops |
| `@HAB-3.0` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Passive Domestication |
| `@HAB-3.G` | `core/03_passive_domestication.md` | `Gate [OR]` | Variance Collapse Gate |
| `@HAB-3.A` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Algorithmic Homogenization |
| `@EV-3.1` | `core/03_passive_domestication.md` | `Evidence` | Homogenization Experiments |
| `@EV-3.4` | `core/03_passive_domestication.md` | `Evidence` | Performative Feedback Analogs |
| `@OQ-3.3` | `core/03_passive_domestication.md` | `Sub-question [Empirical]` | Infrastructure Confounding Attribution |
| `@HAB-3.B` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Framing Offloading Atrophy |
| `@EV-3.2` | `core/03_passive_domestication.md` | `Evidence` | Neural Engagement Drop |
| `@EV-3.3` | `core/03_passive_domestication.md` | `Evidence` | Non-Stationary Tap Freeze |
| `@OQ-3.1` | `core/03_passive_domestication.md` | `Sub-question [Empirical]` | Atrophy Reversibility Horizon |
| `@HAB-3.C` | `core/03_passive_domestication.md` | `Claim [Conjecture]` | Optimal Friction Boundary |
| `@OQ-3.2` | `core/03_passive_domestication.md` | `Sub-question [Design]` | Friction Calibration Metrics |
| `@OQ-3.4` | `core/03_passive_domestication.md` | `Sub-question [Empirical]` | Tension-Resolution Trade-off |
| `@HAB-4.0` | `core/04_multi_ai_coordination.md` | `Claim [Conjecture]` | Multi-AI Coordination Trap |
| `@HAB-4.G` | `core/04_multi_ai_coordination.md` | `Gate [AND]` | Dual Failure Structure |
| `@HAB-4.A` | `core/04_multi_ai_coordination.md` | `Claim [Conjecture]` | Monolithic Lock-In Risk |
| `@OQ-4.1` | `core/04_multi_ai_coordination.md` | `Sub-question [Conceptual]` | Decentralized Payoff Limits |
| `@HAB-4.B` | `core/04_multi_ai_coordination.md` | `Claim [Conjecture]` | Competing-AI Overshoot |
| `@OQ-4.2` | `core/04_multi_ai_coordination.md` | `Sub-question [Empirical]` | Cluster Power Ceilings |
| `@OQ-4.3` | `core/04_multi_ai_coordination.md` | `Sub-question [Empirical]` | Threshold Ordering Risk |
| `@OQ-4.4` | `core/04_multi_ai_coordination.md` | `Sub-question [Empirical]` | Institutional Bypass Threshold |
| `@HAB-4.C` | `core/04_multi_ai_coordination.md` | `Claim [Conjecture]` | Pre-Threshold Stopgaps |
| `@EV-4.1` | `core/04_multi_ai_coordination.md` | `Evidence` | Sycophancy and Governance |
| `@HAB-5.0` | `core/05_operational_criteria.md` | `Claim [Conjecture]` | Operational Boundary Criteria |
| `@EV-5.1` | `core/05_operational_criteria.md` | `Evidence` | 2026 Operational Signals |
| `@HAB-5.G` | `core/05_operational_criteria.md` | `Gate [AND]` | Joint Criteria Gate |
| `@HAB-5.A` | `core/05_operational_criteria.md` | `Claim [Conjecture]` | Source Orthogonality |
| `@OQ-5.1` | `core/05_operational_criteria.md` | `Sub-question [Formal]` | Orthogonality Circularity |
| `@OQ-5.6` | `core/05_operational_criteria.md` | `Sub-question [Empirical]` | Unmediated Activity Orthogonality |
| `@HAB-5.B` | `core/05_operational_criteria.md` | `Claim [Conjecture]` | Floor and Auditor Parity |
| `@OQ-5.2` | `core/05_operational_criteria.md` | `Sub-question [Design]` | Auditor Capture Threshold |
| `@OQ-5.3` | `core/05_operational_criteria.md` | `Sub-question [Conceptual]` | Parity Bootstrapping |
| `@OQ-5.4` | `core/05_operational_criteria.md` | `Sub-question [Empirical]` | Conflict-Node Objective Opacity |
| `@OQ-5.5` | `core/05_operational_criteria.md` | `Sub-question [Design]` | Structural vs. Individual Monitoring Boundary |
| `@HAB-5.C` | `core/05_operational_criteria.md` | `Claim [Conjecture]` | Irreversible Action Limit |
| `@HAB-6.0` | `core/06_falsifiability_hinges.md` | `Claim [Conjecture]` | Thesis Falsifiability Rules |
| `@HAB-6.G` | `core/06_falsifiability_hinges.md` | `Gate [OR]` | Falsification Disjunction |
| `@HAB-6.A` | `core/06_falsifiability_hinges.md` | `Claim [Conjecture]` | Metrology Closure Hinge |
| `@OQ-6.1` | `core/06_falsifiability_hinges.md` | `Sub-question [Empirical]` | Metrology Drift Benchmark |
| `@HAB-6.B` | `core/06_falsifiability_hinges.md` | `Claim [Conjecture]` | Synthetic Sufficiency Hinge |
| `@HAB-6.C` | `core/06_falsifiability_hinges.md` | `Claim [Conjecture]` | Physical Decoupling Hinge |
| `@OQ-6.2` | `core/06_falsifiability_hinges.md` | `Sub-question [Empirical]` | Decoupling Energy Margin |
| `@HAB-6.D` | `core/06_falsifiability_hinges.md` | `Claim [Conjecture]` | Cluster Stabilization Hinge |
| `@ATK-ASI` | `attacks/rival_01_singularity_asi.md` | `Attack` | ASI Decoupling |
| `@ASI-G` | `attacks/rival_01_singularity_asi.md` | `Gate [AND]` | Takeoff Conditions |
| `@ASI-P1` | `attacks/rival_01_singularity_asi.md` | `Claim [Conjecture]` | Software Takeoff |
| `@EV-ASI-1` | `attacks/rival_01_singularity_asi.md` | `Evidence` | Hardware Scaling Limits |
| `@ASI-P2` | `attacks/rival_01_singularity_asi.md` | `Claim [Conjecture]` | Autonomous Physical Decoupling |
| `@OQ-ASI-1` | `attacks/rival_01_singularity_asi.md` | `Sub-question [Empirical]` | Embodied Iteration Lag |
| `@REB-ASI-1` | `attacks/rival_01_singularity_asi.md` | `Rebuttal` | Supply Chain Latency |
| `@REB-ASI-2` | `attacks/rival_01_singularity_asi.md` | `Rebuttal` | Open World Drift |
| `@ATK-TECH` | `attacks/rival_02_techno_abundance.md` | `Attack` | Techno Abundance |
| `@TECH-G` | `attacks/rival_02_techno_abundance.md` | `Gate [AND]` | Abundance Conditions |
| `@TECH-P1` | `attacks/rival_02_techno_abundance.md` | `Claim [Conjecture]` | Energy Substitution |
| `@EV-TECH-1` | `attacks/rival_02_techno_abundance.md` | `Evidence` | Grid Buildout Data |
| `@TECH-P2` | `attacks/rival_02_techno_abundance.md` | `Claim [Conjecture]` | Price Signal Control |
| `@OQ-TECH-1` | `attacks/rival_02_techno_abundance.md` | `Sub-question [Empirical]` | Rebound Elasticity |
| `@REB-TECH-1` | `attacks/rival_02_techno_abundance.md` | `Rebuttal` | Deployment Time Gap |
| `@REB-TECH-2` | `attacks/rival_02_techno_abundance.md` | `Rebuttal` | Race Overshoot Loop |
| `@ATK-ALN` | `attacks/rival_03_pure_alignment.md` | `Attack` | Pure Alignment Sufficiency |
| `@ALN-G` | `attacks/rival_03_pure_alignment.md` | `Gate [AND]` | Oversight Sufficiency Gate |
| `@ALN-P1` | `attacks/rival_03_pure_alignment.md` | `Claim [Conjecture]` | Scalable Oversight Suffices |
| `@EV-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Evidence` | Data Accumulation Scaling |
| `@ALN-P2` | `attacks/rival_03_pure_alignment.md` | `Claim [Conjecture]` | Elite Panel Verification |
| `@OQ-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Sub-question [Empirical]` | Oversight Diversity Threshold |
| `@REB-ALN-1` | `attacks/rival_03_pure_alignment.md` | `Rebuttal` | Pipeline Freeze Failure |
| `@REB-ALN-2` | `attacks/rival_03_pure_alignment.md` | `Rebuttal` | Panel Variance Deficit |
| `@EV-ALN-2` | `attacks/rival_03_pure_alignment.md` | `Evidence` | Correlated Expert Errors |
| `@ATK-FTS` | `attacks/atk_false_ts_illusion.md` | `Attack` | False Self-Sufficiency |
| `@FTS-G` | `attacks/atk_false_ts_illusion.md` | `Gate [OR]` | Illusion Mechanisms |
| `@FTS-P1` | `attacks/atk_false_ts_illusion.md` | `Claim [Conjecture]` | Benchmark Overgeneralization |
| `@EV-FTS-1` | `attacks/atk_false_ts_illusion.md` | `Evidence` | Formal Domain Skew |
| `@FTS-P2` | `attacks/atk_false_ts_illusion.md` | `Claim [Conjecture]` | Circular Self-Audit |
| `@FTS-P3` | `attacks/atk_false_ts_illusion.md` | `Claim [Conjecture]` | Premature Human Exit |
| `@OQ-FTS-1` | `attacks/atk_false_ts_illusion.md` | `Sub-question [Empirical]` | Calibration Barriers |
| `@REB-FTS-1` | `attacks/atk_false_ts_illusion.md` | `Rebuttal` | Source Orthogonality Rebuttal |
