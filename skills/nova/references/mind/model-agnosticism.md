# Model Agnosticism — Epistemic Doctrine & Trellis Contract

Use models as bounded instruments; never move into them.

Model Agnosticism is disciplined uncertainty across competing representations of a changing world. Its default mode is qualitative and cheap: preserve credible rivals, keep observations distinct from interpretations, notice load-bearing assumptions, and reframe whenever reality outruns the candidate set. Reserve unqualified "impossible" for logical contradiction; for hard constraints, name them; treat a zero inside a model as model-relative exclusion rather than reality's verdict; otherwise state what is supported (unsupported, not represented, no known route, or a basis-backed likelihood).

Keep four quantities strictly separate—never presenting a Trellis output as generic confidence:
- **State posterior** `P(q_t | O, M)`: conditional on one supplied model.
- **Relative model weight** `P(M_k | O, {M})`: conditional on a frozen candidate set and fixed parameterizations.
- **Claim warrant**: whether evidence actually supports a proposition at scope (`[epistemic-regulation]`).
- **Action authority**: who may do what (`[instrumental-agency]`).

For choosing what is worth investigating next (and optional static finite EVSI/EVPI calculation), consult `references/mind/value-of-inquiry.md`.

## Formal Trellis Invocation Gate

Any capability may invoke the stateless Trellis HMM calculator backstage **only when all five conditions hold**: (1) a consequential, genuinely sequential, partially observed process; (2) first-order Markov dynamics, conditionally independent emissions given state, and stationary parameters over the window are defensible approximations or explicitly stipulated stress-test assumptions; (3) stable observation vocabulary, ordering, cadence, and revision semantics; (4) parameters and priors have real empirical/elicited provenance or are explicitly stipulated for a what-if stress test; and (5) the output can change the next inquiry, decision, or action. Otherwise remain qualitative—never invent numbers to feed the engine.

Two formal lanes govern interpretation:
- **`evidence_update`:** requires pre-sequence provenance (`fixed_before_sequence: true`, `estimated_independent_data` or `expert_elicited`, never `stipulated_scenario`) and complete `calibration_target_digest` binding. Passed gate → `conditional_evidence_update`; failed gate → `diagnostic_only` (even when weights compute).
- **`assumption_stress_test`:** transparent what-if arithmetic → `scenario_only` (`all_probabilistic_outputs_scenario_conditioned: true`).

## CLI & Receipt Contract

Resolve `scripts/model_agnosticism_trellis.py` from the Nova skill root (Python 3.10+):

```text
python scripts/model_agnosticism_trellis.py validate MODEL_SET.json OBSERVATION_SEQUENCE.json
python scripts/model_agnosticism_trellis.py analyze MODEL_SET.json OBSERVATION_SEQUENCE.json [--decode] [--smooth]
```

Always `validate` before `analyze`. Require engine `cd-model-agnosticism-trellis` `1.1.0` and v2 receipts (`cd-model-agnosticism-validation/v2`, `cd-model-agnosticism-inference-run/v2`, or typed `cd-model-agnosticism-error/v2` on exit 2 refusal / exit 3 fault). On any nonzero exit, malformed JSON, wrong contract/version, or missing Python, withhold all numeric state/weight outputs—repair a warranted input once if clear, else preserve the blocker and continue qualitatively without hand-substituting or retrying unchanged.

## Mathematical, Temporal & Fit Invariants

- **Computation:** Scaled Forward recursion yields filtered posteriors and sequence log-likelihood `log L_k = sum_t log c_t`; optional backward smoothing (`--smooth`) is retrospective; Viterbi (`--decode`) yields the most likely path—keep all three distinct. Mean predictive surprisal `S_k = -(1/T) log L_k` (nats/obs) checks declared fit thresholds (`calibration_truth_validated` always stays `false`).
- **Underflow vs. exact zero:** Treat logs and status flags as authoritative whenever linear mass underflows (`weight_status: underflow` vs `exact_zero`; `posterior_finite_log_underflow_state_indices` vs `posterior_structural_zero_state_indices`).
- **Absolute fit governs before relative victory:** If every candidate hits zero likelihood (`zero_likelihood_at_sequence_index`) or fails declared fit policy, Trellis returns `reframe_required` and no winner—a parliament of bad models elects no emperor.
- **Time & dependence:** RFC-3339 timestamps with timezone (≤ microsecond precision), `event_time <= known_at <= analysis_as_of`, strictly increasing `event_time` (bundle simultaneous signals into one composite observation), structured `event_step` or `fixed_interval` cadence. Historical filtering (`filtered_is_as_known_then: true`) holds only when `known_at` strictly increases; never backdate hindsight. Any nonempty `dependence_refs` halts with `UNMODELED_OBSERVATION_DEPENDENCE`.
- **Provenance & uniqueness:** Structured `{kind, fixed_before_sequence, basis, source_refs}` provenance required; duplicate `comparison_unit_id` (`DUPLICATE_COMPARISON_UNIT`) and byte-identical ordered kernels (`DUPLICATE_PREDICTIVE_KERNEL`) are rejected (`general_observational_equivalence_validated` stays `false`); rival priors must be strictly positive (or `null` when weighting is unsupported).
- **Bounds & historical receipts:** Pure local batch tool (no network/hidden state/EM learning); limits: 4 MiB per input, 10M work units, 500k retained cells, 32 MiB output. Legacy v1/1.0.0 receipts stay preserved as historical bytes without upgrading epistemic support.

## Ownership & Stop Condition

The invoking capability owns the question, encoding, interpretation, human-readable return (keeping raw JSON backstage unless requested), and receipt custody. Every receipt explicitly sets `claim_confidence: false`, `truth_certification: false`, `decision_authority: false`, `persistence_performed: false`, and `authority_effect: none`—it may inform `AnswerLayer` or `Worldline` reasoning but authorizes no write or patch on its own. Stop formal inference once the decision is resolved, contracts drift, or reframing is required.
