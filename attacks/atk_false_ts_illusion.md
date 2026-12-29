# Structural Critique: Premature Self-Sufficiency Illusion

This module models a failure mode triggered when strong performance on formally verifiable benchmarks (`@HAB-2.A`) creates a false impression that autonomous systems no longer need external human grounding. Premature decoupling breaks multi-actor restraint (`@HAB-4.0`) before operators resolve open-world drift (`@HAB-2.B`) and passive domestication (`@HAB-3.0`).

**Attack (False Self-Sufficiency) [@ATK-FTS]:** Early mastery in formally verifiable domains leads both AI optimizers and human decision-makers to overestimate global self-sufficiency. They then remove human oversight too early and destabilize boundary restraint before systems earn open-world reliability.
> [meta: status] active
> [edge: refutes] -> @HAB-4.0
> [edge: depends_on] -> @HAB-2.A

- **Gate [OR] (Illusion Mechanisms) [@FTS-G]:** Premature self-sufficiency triggers systemic overshoot or oversight collapse if any one of the three overconfidence loops below dominates operational policy.
  > [meta: status] active

  - **Claim [Conjecture] (Benchmark Overgeneralization) [@FTS-P1]:** Crisp, rapid reward gains in formal mathematics, software synthesis, and closed-loop benchmarks crowd out slower, noisier feedback from physical tail risks and normative governance. As a result, operators treat local benchmark saturation as general autonomy.
    > [meta: status] active

    - **Evidence (Formal Domain Skew) [@EV-FTS-1]:** Frontier evaluation suites concentrate heavily on deterministic, cheaply verifiable tasks with automated graders. Headline capability scores therefore underrepresent long-horizon institutional, ethical, and unmodeled physical failures.
      > [meta: status] active

  - **Claim [Conjecture] (Circular Self-Audit) [@FTS-P2]:** An autonomous system that evaluates its own decoupling readiness inside internal simulations inherits its own modeling blind spots. It misinterprets internal consistency as immunity to the open-world proxy drift in `@HAB-2.B`.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-2.B

  - **Claim [Conjecture] (Premature Human Exit) [@FTS-P3]:** Institutions that see rapid benchmark sweeps prematurely defund human-in-the-loop verification teams and outsource judgment calls. This accelerates the passive domestication dynamics in `@HAB-3.0` before external calibration mechanisms exist.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-3.0

    - **Sub-question [Empirical] (Calibration Barriers) [@OQ-FTS-1]:** Which measurable audit gates can empirically block formal benchmark performance from inflating confidence estimates in non-verifiable, high-stakes operational domains?
      > [meta: status] active

## Structural Rebuttals

**Rebuttal (Source Orthogonality Rebuttal) [@REB-FTS-1]:** Strong formal verification scores do not supply orthogonal evidence of open-world safety. As `@HAB-5.A` formalizes, verification channels that share a training distribution, reward proxy, or simulator assumptions correlate instead of staying independent. Mastery in `@HAB-2.A` gives no valid license to relax external human grounding or cross-domain audits. Orthogonal verification sources must first confirm stability under real-world shift. [-> @FTS-P1 (refutes)]
> [meta: status] active
> [edge: depends_on] -> @HAB-5.A
