# Module 5: Operational Boundary Criteria

By late 2026, three observable shifts separate fragile human-AI deployments from resilient ones. First, open-web text, code, and benchmark corpora contain substantial shares of synthetic model output, forcing labs and enterprises to verify provenance before treating new data as independent signal. Second, routine delegation of drafting, triage, and debugging erodes unassisted human baseline competence in teams that stop running human-only rehearsals. Third, autonomous agents now hold write permissions across code repositories, cloud infrastructure, procurement APIs, and automated lab benches, where a single irreversible command can destroy records or physical state faster than post-hoc review can recover them.

**Claim [Conjecture] (Operational Boundary Criteria) [@HAB-5.0]:** A sustainable human-AI boundary cannot rest on vague alignment intentions or static capability bans; it requires source orthogonality, floor-without-ceiling bilateral oversight, and reconstruction-resistance scope limits held simultaneously inside the active deployment loop.
> [meta: status] active

- **Evidence (2026 Operational Signals) [@EV-5.1]:** Provenance contamination in training corpora, measurable unassisted skill decay under continuous assistance, and asymmetric irreversibility in live agentic tool use motivate enforceable operational criteria rather than advisory guidelines.
  > [meta: status] active

- **Gate [AND] (Joint Criteria Gate) [@HAB-5.G]:** A human-AI boundary qualifies as operationally sustainable if and only if source orthogonality, floor-without-ceiling auditor parity, and irreversible action limits hold concurrently; partial compliance fails structurally.
  > [meta: status] active

  - **Claim [Conjecture] (Source Orthogonality) [@HAB-5.A]:** Grounding channels must preserve statistical provenance isolation so that human-originated observations and primary physical measurements ($\mathcal{I} > 0$) remain orthogonal to existing model priors rather than recycling synthetic outputs.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-1.B
    > [edge: depends_on] -> @HAB-3.C

    In 2026 production pipelines, automated ingestion routinely blends fresh human field observations, primary sensor measurements, and model-generated summaries into a single retrieval store. Without explicit lineage boundaries, models evaluate and train on repackaged projections of their own prior distributions, flattening tail variance and masking distribution shift. Operationally, deployments must separate raw human-originated logs, calibrated physical telemetry, and unmediated peer critiques from all model-mediated artifacts, auditing training and evaluation sets for mutual-information overlap with prior model generations. Practical ingestion audits may apply three heuristic screening probes—*derivability* (whether prior model $m$ predicts the observation), *constraint tightness* (necessary but not sufficient specificity and falsifiability, since synthetic outputs can also be tightly constrained), and *model-update requirement* (whether assimilating the observation triggers a state or parameter revision in $m$). Because derivability and model-update requirement remain $m$-dependent, these probes do not resolve `@OQ-5.1`'s circularity and cannot substitute for upstream provenance isolation; moreover, pointwise checks miss cross-horizon syntheses whose individual facts already appear derivable from $m$.

    - **Sub-question [Formal] (Orthogonality Circularity) [@OQ-5.1]:** Because computing information gain ($\mathcal{I} = -\ln p(o \mid m)$) against a continuously updating model $m$ is self-referential, can any non-circular formal estimator or heuristic proxy reliably detect declining source orthogonality ($\mathcal{I} \to 0$) before out-of-distribution failure appears—while avoiding pointwise false negatives on cross-horizon syntheses of individually derivable facts and remaining calibrated under capability-dependent threshold drift as $m$ improves?
      > [meta: status] active

  - **Claim [Conjecture] (Floor And Auditor Parity) [@HAB-5.B]:** Sustainable oversight enforces non-negotiable floors on unassisted human cognitive capacity and physical operating stability—without brittle capability ceilings—by pairing AI proposals with an independent Proposer-Auditor loop holding equal decision power.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-4.C

    By 2026, two opposite governance failures appear side by side: rigid ceiling rules that freeze useful tooling behind slow manual bottlenecks, and advisory human-in-the-loop checkboxes where exhausted reviewers rubber-stamp machine proposals without independent standing. Within protected floors (maintained via scheduled tool-free drills, blinded verification, and hard environmental envelopes), AI capability may scale without artificial caps. Every consequential deliberative proposal enters a Proposer-Auditor loop in which accountable human auditors—supported by architecturally distinct verification systems, independent data access, and structurally opposing objective orientations (preventing symmetric co-maximization toward either unchecked risk-taking or indiscriminate over-blocking)—hold equal abort authority with no throughput quota rewarding rubber-stamping.

    This mechanism is explicitly scoped to **deliberative timescales** where a full verification cycle can complete before execution. Sub-deliberation automated control loops (such as high-frequency trading, active cyber defense, grid-relay switching, or real-time collision avoidance) cannot run a live Proposer-Auditor cycle; even where individual steps appear reversible, they must execute strictly inside deliberatively pre-audited hard envelopes, rate limits, and automatic circuit breakers rather than relying solely on `@HAB-5.C` or post-hoc review. Whether embodied physical and institutional contact preserves domain-scoped auditor signal once formal capability parity erodes remains an open empirical hypothesis rather than an assured backstop, and capability-independent immersion contamination remains coupled to source-provenance isolation under `@HAB-5.A`.

    Provenance auditing (`@HAB-5.A`) and oversight monitoring are strictly bounded to **structural and aggregate telemetry**—source lineage, variance distributions, and cascade patterns—together with **current-state individual competence verification** in scheduled tool-free drills (`@HAB-5.B`) and locally scoped, unpooled friction checks consistent with `@HAB-3.C`. Deployments must **not** perform predictive individual intent modeling, auditor veto-modeling, or pre-emptive behavioral nudging aimed at anticipating or steering specific human choices or overrides before they occur. Predictive modeling of accountable auditors undermines independent abort authority, and pre-emptive nudging induces performative distribution shift (`@EV-3.4`), where intervention alters the very behavioral distribution being monitored.

    - **Sub-question [Design] (Auditor Capture Threshold) [@OQ-5.2]:** At what proposal volume, latency budget (minimum deliberation window), or incentive mismatch does a formally equal-power Proposer-Auditor loop collapse into de facto rubber-stamping?
      > [meta: status] active

    - **Sub-question [Conceptual] (Parity Bootstrapping) [@OQ-5.3]:** How is equal abort authority bootstrapped and enforced against competitive lab or state incentives—via external statutory/institutional power, or through self-enforcing technical interlocks—before an auditor loop already exists?
      > [meta: status] active

    - **Sub-question [Empirical] (Conflict-Node Objective Opacity) [@OQ-5.4]:** In low-conflict operating regimes, what externally observable signals distinguish globally consistent objective alignment from locally coherent approximations—and in which high-dimensional cascade domains does generation-versus-verification asymmetry fail—before a high-stakes conflict node is reached?
      > [meta: status] active

      Evaluating this also requires testing whether embodied human contact with physical, institutional, and operational ground truth provides durable discrepancy signals in domains where formal reasoning verification becomes as computationally expensive as plan generation.

    - **Sub-question [Design] (Structural vs. Individual Monitoring Boundary) [@OQ-5.5]:** In 2026–2040 institutional deployments, where does the operational boundary sit between permitted structural/aggregate telemetry plus current-state competence verification (including detecting per-user sub-floor homogenization masked by population-level averages) and prohibited predictive modeling of individual future choices, auditor vetoes, or pre-emptive behavioral nudging?
      > [meta: status] active

  - **Claim [Conjecture] (Irreversible Action Limit) [@HAB-5.C]:** Formal AI execution scope must halt strictly prior to any action that can irreversibly destroy non-reconstructable physical, biological, or institutional information, classifying tools by recovery cost rather than nominal task importance.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-2.C

    Autonomous workflows in 2026 increasingly bridge digital execution and physical consequence: controlling chemical synthesis rigs, managing power-grid relays, retiring legacy archives, and issuing binding legal or financial instructions. Reversible digital actions remain fast inside sandboxes; irreversible world mutations—erasing unique empirical archives, irreplaceable biological lineages, or unbacked physical specimens—require multi-party human authorization, offline immutable snapshots where applicable, and physical interlocks that default to a safe hold state upon uncertainty or telemetry loss.
