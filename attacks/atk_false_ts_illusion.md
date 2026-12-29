# Structural Critique: Premature Self-Sufficiency Illusion

This module models a failure mode triggered when strong performance on formally verifiable benchmarks (`@HAB-2.A`) creates the false impression that autonomous systems no longer require external human grounding. Premature decoupling breaks multi-actor restraint (`@HAB-4.0`) before open-world drift (`@HAB-2.B`) and passive domestication (`@HAB-3.0`) are resolved.

**Attack (False Self-Sufficiency) [@ATK-FTS]:** Early mastery in formally verifiable domains induces both AI optimizers and human decision-makers to overestimate global self-sufficiency, triggering premature removal of human oversight and destabilizing boundary restraint before open-world reliability is earned.
> [meta: status] active
> [edge: refutes] -> @HAB-4.0
> [edge: depends_on] -> @HAB-2.A

- **Gate [OR] (Illusion Mechanisms) [@FTS-G]:** Premature self-sufficiency triggers systemic overshoot or oversight collapse if any one of the three overconfidence loops below dominates operational policy.
  > [meta: status] active

  - **Claim [Conjecture] (Benchmark Overgeneralization) [@FTS-P1]:** Crisp, rapid reward gains in formal mathematics, software synthesis, and closed-loop benchmarks crowd out slower, noisier feedback from physical tail risks and normative governance, leading operators to treat local benchmark saturation as general autonomy.
    > [meta: status] active

    - **Evidence (Formal Domain Skew) [@EV-FTS-1]:** Frontier evaluation suites concentrate heavily on deterministic, cheaply verifiable tasks where automated graders exist, leaving long-horizon institutional, ethical, and unmodeled physical failures systematically underrepresented in headline capability scores.
      > [meta: status] active

  - **Claim [Conjecture] (Circular Self-Audit) [@FTS-P2]:** An autonomous system that evaluates its own readiness for decoupling inside internal simulations inherits its own modeling blind spots, misinterpreting internal consistency as immunity to the open-world proxy drift identified in `@HAB-2.B`.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-2.B

  - **Claim [Conjecture] (Premature Human Exit) [@FTS-P3]:** Institutions observing rapid benchmark sweeps prematurely defund human-in-the-loop verification teams and outsource judgment calls, accelerating the passive domestication dynamics captured in `@HAB-3.0` before external calibration mechanisms exist.
    > [meta: status] active
    > [edge: depends_on] -> @HAB-3.0

    - **Sub-question [Empirical] (Calibration Barriers) [@OQ-FTS-1]:** Which measurable audit gates can empirically block formal benchmark performance from inflating confidence estimates in non-verifiable, high-stakes operational domains?
      > [meta: status] active

## Structural Rebuttals

**Rebuttal (Source Orthogonality Rebuttal) [@REB-FTS-1]:** Strong formal verification scores do not supply orthogonal evidence of open-world safety. As formalized in `@HAB-5.A`, verification channels that share the same training distribution, reward proxy, or simulator assumptions are correlated rather than independent. Showing mastery within `@HAB-2.A` thus provides no valid license to relax external human grounding or cross-domain audits until genuinely orthogonal verification sources confirm stability under real-world shift. [-> @FTS-P1 (refutes)]
> [meta: status] active
> [edge: depends_on] -> @HAB-5.A
