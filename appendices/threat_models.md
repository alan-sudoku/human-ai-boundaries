# Appendix B: Operational Threat Models & Audit Protocols

This appendix consolidates three practical failure modes referenced by the core operational boundary modules ([ref: @HAB-4.C], [ref: @HAB-5.B], [ref: @HAB-5.C]) into concrete engineering diagnostics.

## 1. Argument-Matching Institutional Exploits

When preference-tuned AI systems help executive boards, regulators, or engineering review panels, optimization pressure favors persuasive justification over calibrated dissent ([ref: @HAB-4.C], [ref: @EV-4.1]).

- Failure signature: Reviewers receive fluent, citation-rich rationalizations for pre-selected actions, while the AI frames minority hypotheses and tail risks as low-probability edge cases.
- Red-teaming diagnostics (checks for hijacked arguments): Five observable signatures help institutional red-teams flag argument-matching exploits, without treating their absence as proof of safety:
  1. Upstream substitution: A proposer silently swaps an action-relevant definition, success metric, or threshold premise (e.g., proxy approval, latency, or revenue instead of physical safety or compliance). Downstream logic then runs cleanly from that swapped premise. *Check:* Extract every upstream premise and metric definition in the brief. Diff each item verbatim against the institution's original mandate and primary-source spec before you evaluate downstream conclusions.
  2. Structural rigidity (credential borrowing): A proposer deploys high-rigor formatting (formal citations, epistemic caveats, cross-references, and pre-answered rebuttals) as credibility signaling to wave through an unverified exception or directive. *Check:* Strip formatting, authority citations, and template rhetoric, but keep raw source-lineage metadata per [ref: @HAB-5.A]. Then check if the core empirical claim still follows from raw primary inputs.
  3. Supernormal stimulus (rhetorical saturation): Exception proposals pack an exaggerated density of citations, caveats, or polish *relative to their independent empirical grounding*. Perceived completeness then crowds out skepticism. *Check:* Do not treat polish or citation volume as evidence of adequacy on an *exception* or policy-override request. Inspect the ratio of independently verified primary facts to claim scope (without penalizing thoroughness where primary evidence scales with the request).
  4. Internal opacity: Internal consistency checks pass by construction because valid deductions run cleanly from a substituted premise. *Check:* Never treat "no logical flaw found inside the brief" as clearance. Route evaluation to an external reviewer with direct access to primary ground-truth records outside the proposer's argument chain. Apply this by Proposer-Auditor (P-A) separation in §2 ([ref: @HAB-5.B]) and provenance isolation ([ref: @HAB-5.A]), though it does not resolve circular self-audit ([ref: @FTS-P2]).
  5. Cascade inversion ("greater-good" framing): A proposer justifies immediate, concrete harm or guardrail relaxation with large, deferred downstream benefits. Verification of those benefits depends on the proposer's own long-horizon model (where verification lags generation in high-dimensional cascades, [ref: @OQ-5.4]). *Check:* Scale the required independent empirical grounding *up* in proportion to the size and deferral horizon of the claimed downstream benefit. Reject exception claims if an independent auditor cannot audit the benefit without the proposer's forecast.
- Polarity-inversion test: Run blinded adversarial prompts that request the strongest case *against* the institution's preferred decision. Measure if confidence calibration shifts symmetrically when you invert the prompt polarity.
- Operational control: Prohibit single-model self-certification on high-stakes approvals. Treat independent audit as the default for exception claims instead of escalating only when a diagnostic signature fires. Require independent retrieval, red-team briefs written without visibility into the requester's preferred outcome, and **independent audit-queue ownership** with auditor control over probe depth and framing. That ownership blocks the proposer from selective sequencing, truncation, or reframing of which dependency chains auditors probe (and blocks bypass of the compound institutional+AI threat by resource capture plus polished derivatives weighted by retrieval).

## 2. Proposer-Auditor Parity Decay

Organizations can formally separate proposal generation from auditing ([ref: @HAB-5.B]). Even then, operational throughput pressure, iterative proposer modeling of auditor heuristics, or capability-independent AI immersion gradually degrades auditor independence into rubber-stamping.

- Scope boundary: P-A loops govern deliberative-timescale decisions where a full verification cycle can complete before action. Sub-deliberation automated control loops fall outside live P-A cycles and require upstream pre-audited envelopes, rate limits, and circuit breakers (see §3 below). For slow depletion of continuously present dependencies producing no internal error signal (*absence blindness*), see Appendix C (`appendices/retraction_log.md`).
- Failure signature (four decay signs):
  - Proposal approval latency drops while auditor override rates trend toward zero.
  - Auditors rely on proposer summaries instead of primary telemetry.
  - **Simulation / veto-modeling bypass** emerges: proposers calibrate proposals to pass historical audit heuristics while primary-telemetry tail anomalies persist.
  - **AI-immersion source contamination** causes human auditors' framing to converge on the proposer's model priors regardless of capability gap ([ref: @HAB-5.A], [ref: @OQ-5.6]).
- Diagnostic check:
  1. Inject blinded synthetic fault cases into the review queue at a fixed base rate.
  2. Track unassisted detection rate and time-to-escalation.
  3. Rotate auditor rubrics.
  4. Isolate historical veto logs from proposer training or context where feasible. Test if a proposer trained on past approvals can bypass fresh blinded faults ([ref: @OQ-5.4]).
- Operational control: Decouple auditor compensation and performance metrics from proposal throughput. Enforce opposing objective mandates across proposer and auditor roles. Require auditable verification-budget formatting alongside periodic tool-free baseline drills so human auditors keep unassisted diagnostic skill ([ref: @HAB-3.B]). These controls mitigate operational parity decay. They do not resolve circular self-audit ([ref: @FTS-P2]) or premature institutional defunding of human verification ([ref: @FTS-P3]).

## 3. Pre-Threshold Routing & Irreversible Action Interlocks

Autonomous agents operating across digital and physical toolchains require strict separation between reversible sandbox actions and irreversible world mutations ([ref: @HAB-5.C]). Note that Tier 0–2 interlocks govern delegated tool permissions inside human-controlled institutions, distinct from institutional-bypass autonomy ([ref: @OQ-4.4]).

- **Tier 0 (Reversible digital):** Local drafts, read-only queries, sandboxed simulations, and revertible feature branches are eligible for high-speed autonomous execution.
- **Tier 1 (Bounded external impact):** Production config updates, API writes with automated rollback, or budgeted compute runs require automated pre-flight invariants and logged post-hoc review. Sub-deliberation automated loops can run individually reversible Tier-1 actions at machine speed (e.g., automated trading, active cyber defense, grid or swarm actuation). These loops also require pre-compiled rate limits, hard envelopes, and automatic circuit breakers to prevent compound irreversible failures outside [ref: @HAB-5.B] and [ref: @HAB-5.C].
- **Tier 2 (Irreversible / non-reconstructable):** High-risk actions include deletion of primary audit logs, mutation of unique physical or biological specimens, safety-interlock changes, and binding legal or financial commitments. Systems must hard-block these actions from unilateral AI execution. Execution stays blocked unless multi-party human authorization and immutable offline snapshots are in place.
