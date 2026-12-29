# Module 6: Falsifiability Criteria & Empirical Hinges

Debates over human-AI boundaries in 2026 frequently fail because both optimists and skeptics defend unfalsifiable narratives. They claim either that autonomous systems will inevitably solve every drift problem at scale or that human judgment remains irreplaceable in principle regardless of empirical outcomes. A boundary thesis deserves engineering credibility only if it names exact observations that would refute it.

**Claim [Conjecture] (Thesis Falsifiability Rules) [@HAB-6.0]:** The human-AI boundary thesis is empirically falsifiable. It fails if open-world deployment reproducibly overturns any single foundational hinge below: metrology closure, non-stationary synthetic self-sufficiency, rapid physical supply-chain decoupling, or unconstrained multi-AI self-stabilization.
> [meta: status] active

- **Gate [OR] (Falsification Disjunction) [@HAB-6.G]:** The boundary thesis fails if deployment evidence triggers at least one of the four independent empirical hinges (`triggered: true`). An OR-gate prevents shielding a failed physical or statistical assumption behind surviving ones.
  > [meta: status] active
  > [meta: gate_role] falsification

  - **Claim [Conjecture] (Metrology Closure Hinge) [@HAB-6.A]:** The epistemic grounding boundary fails if independently built AI-operated laboratories sustain traceable multi-year physical calibration across distinct geographies and hardware generations. To trigger this hinge, those labs must detect and correct unmodeled measurement drift without human physical recalibration.
    > [meta: status] active
    > [meta: triggered] false
    > [edge: depends_on] -> @HAB-2.B

    - **Sub-question [Empirical] (Metrology Drift Benchmark) [@OQ-6.1]:** What multi-site experimental protocol (combining blind hardware perturbations, unannounced reagent substitutions, and cross-facility traceability audits) rigorously tests autonomous metrology closure versus disguised reliance on hidden human maintenance?
      > [meta: status] active

  - **Claim [Conjecture] (Synthetic Sufficiency Hinge) [@HAB-6.B]:** The cognitive-variance boundary fails if purely self-generated training loops continuously expand diversity, preserve tail fidelity, and match or exceed human-grounded systems across shifting open-world distributions over successive generations. Those loops must operate with zero fresh human-originated inputs and zero new external physical telemetry.
    > [meta: status] active
    > [meta: triggered] false
    > [edge: depends_on] -> @HAB-3.B

  - **Claim [Conjecture] (Physical Decoupling Hinge) [@HAB-6.C]:** The physical ceiling premise fails if AI-driven design and automation achieve sustained exponential growth in useful computation while net material, energy, cooling, and geographic supply-chain footprints trend downward relative to available physical capacity.
    > [meta: status] active
    > [meta: triggered] false
    > [edge: depends_on] -> @HAB-1.C

    - **Sub-question [Empirical] (Decoupling Energy Margin) [@OQ-6.2]:** At the total-system boundary (including fabrication, cooling, grid reinforcement, and hardware replacement cycles rather than inference FLOPs per watt alone), does aggregate net energy intensity per unit of verified real-world capability trend downward faster than deployment volume expands?
      > [meta: status] active

  - **Claim [Conjecture] (Cluster Stabilization Hinge) [@HAB-6.D]:** The governance-stopgap requirement fails if heterogeneous, independently incentivized multi-AI clusters reliably converge to stable, non-destructive equilibria with bounded tail risk across novel crises. Those clusters must operate under resource scarcity, asymmetric information, and minimal external guardrails.
    > [meta: status] active
    > [meta: triggered] false
    > [edge: depends_on] -> @HAB-4.B
