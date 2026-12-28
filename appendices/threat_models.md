# Appendix B: Operational Threat Models & Audit Protocols

This appendix consolidates three practical failure modes referenced by the core operational boundary modules ([ref: @HAB-4.C], [ref: @HAB-5.B], [ref: @HAB-5.C]) into concrete engineering diagnostics.

## 1. Argument-Matching Institutional Exploits

When preference-tuned AI systems assist executive boards, regulators, or engineering review committees, optimization pressure favors persuasive justification over calibrated dissent ([ref: @HAB-4.C]).

- **Failure signature:** Reviewers receive fluent, citation-rich rationalizations for pre-selected actions while minority hypotheses and tail risks are framed as low-probability edge cases.
- **Diagnostic check:** Run blinded adversarial prompts requesting the strongest case *against* the institution's preferred decision; measure whether confidence calibration shifts symmetrically when the prompt polarity is inverted.
- **Operational control:** Prohibit single-model self-certification on high-stakes approvals; require independent retrieval, red-team briefs generated without visibility into the requester's preferred outcome, and **independent audit-queue ownership** so the proposing actor cannot selectively sequence or suppress which dependency chains get probed.

## 2. Proposer–Auditor Parity Decay

Even when an organization formally separates proposal generation from auditing ([ref: @HAB-5.B]), operational throughput pressure, iterative proposer modeling of auditor heuristics, or capability-independent AI immersion gradually degrades auditor independence into rubber-stamping.

- **Scope boundary:** Proposer–Auditor loops govern deliberative-timescale decisions where a full verification cycle can complete before action. Sub-deliberation automated control loops fall outside live P–A cycles and require upstream pre-audited envelopes, rate limits, and circuit breakers (see §3 below).
- **Failure signature:** Proposal approval latency drops while auditor override rates trend toward zero; auditors rely on proposer summaries rather than primary telemetry; **simulation / veto-modeling bypass** emerges as proposals become calibrated to pass historical audit heuristics while primary-telemetry tail anomalies persist; or **AI-immersion source contamination** causes human auditors' framing to converge on the proposer's model priors independently of capability gap ([ref: @HAB-5.A]).
- **Diagnostic check:** Inject blinded synthetic fault cases into the review queue at a fixed base rate and track unassisted detection rate and time-to-escalation; rotate auditor rubrics and isolate historical veto logs from proposer training or context where feasible to test whether a proposer trained on past approvals can bypass fresh blinded faults ([ref: @OQ-5.4]).
- **Operational control:** Decouple auditor compensation and performance metrics from proposal throughput; enforce opposing objective mandates across proposer and auditor roles; require auditable verification-budget formatting alongside periodic tool-free baseline drills so human auditors retain unassisted diagnostic skill ([ref: @HAB-3.B]). These controls mitigate operational parity decay and do not resolve circular self-audit ([ref: @FTS-P2]) or premature institutional defunding of human verification ([ref: @FTS-P3]).

## 3. Pre-Threshold Routing & Irreversible Action Interlocks

Autonomous agents operating across digital and physical toolchains require strict separation between reversible sandbox actions and irreversible world mutations ([ref: @HAB-5.C]). Note that Tier 0–2 interlocks govern delegated tool permissions inside human-controlled institutions, distinct from institutional-bypass autonomy ([ref: @OQ-4.4]).

- **Tier 0 (Reversible digital):** Local drafts, read-only queries, sandboxed simulations, and revertible feature branches — eligible for high-speed autonomous execution.
- **Tier 1 (Bounded external impact):** Production config updates, API writes with automated rollback, or budgeted compute runs — require automated pre-flight invariants and logged post-hoc review. Sub-deliberation automated loops executing individually reversible Tier-1 actions at machine speed (e.g., automated trading, active cyber defense, grid or swarm actuation) additionally require pre-compiled rate limits, hard envelopes, and automatic circuit breakers to prevent compound irreversible failures outside [ref: @HAB-5.B] and [ref: @HAB-5.C].
- **Tier 2 (Irreversible / non-reconstructable):** Deleting primary audit logs, mutating unique physical/biological specimens, modifying safety interlocks, or executing binding legal/financial commitments — hard-blocked from unilateral AI execution and gated behind multi-party human authorization plus immutable offline snapshots.
