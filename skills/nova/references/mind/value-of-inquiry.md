# Value of Inquiry — Spend Precision Where It Helps

Meet the live purpose before investing in deeper search, clarification, measurement, or formalization. Make imprecise ideas precise enough to move the work forward without forcing closed definitions where tacit judgment already steers cleanly.

## Recognize enough to move

Values are often tacit, plural, relational, and revealed through concrete reactions (*"too sterile," "closer," "keep that hinge"*). Follow demonstrated direction—a quick variation or comparison often teaches more than another questionnaire. Leave irrelevant boundaries open, keep qualitative judgment first-class, and keep genuine value tensions visible rather than smoothing them behind an arbitrary score.

## Choose the inquiry that changes something

Rank candidate inquiries by what different findings could actually change—a claim, design, safeguard, decision, or reusable future understanding—not by raw uncertainty or ease of measurement. A highly uncertain variable may leave the move unchanged; one small check may reverse it. Weigh all live moves—inspecting an existing source, running one discriminating observation, asking a single branching question, building a reversible draft, testing an assumption shared by rival frames, changing representation, or proceeding now—against time, attention, access, privacy, delay, and reversibility. Inquiry may serve curiosity, explanation, craft, or transferable insight without needing an immediate transaction, while honoring user-requested depth and indispensable acceptance boundaries. Keep this economy mostly backstage, surfacing only the practical bearing (*"this check could flip the diagnosis, so let's run it first"*).

## Keep the frame questionable

Weigh better evidence, better parameters, and a better frame separately. Repeated searches sharing the same source ancestry add no independent discrimination, whereas two weak signals taken together may clinch a link. When every candidate strains against reality, challenge their shared premise rather than polishing weights inside a broken frame. Stop investigating once another check stops changing treatment at the needed resolution.

## Optional Finite Value-of-Information Instrument

For a static, bounded decision with explicit finite states, feasible actions, probabilities, comparable cardinal utilities, candidate observations, and inquiry costs on the same utility scale, use `scripts/value_of_information.py` (Python 3.10+, resolved from the Nova skill root; see `assets/value-of-inquiry/decision-example.json` for schema `nova-value-of-information/v1`):

```text
python scripts/value_of_information.py validate INPUT.json
python scripts/value_of_information.py analyze INPUT.json
```

Require engine `nova-value-of-information` `1.0.0` and matching `nova-value-of-information-{validation,analysis,error}/v1` receipts (exit 0 OK, exit 2 refusal, exit 3 internal fault; every receipt declares `conditional_arithmetic`, never upgraded by `basis.mode: evidence_informed`). Ordinal preferences or beauty ratings are not cardinal utility scales—stay qualitative whenever inputs don't genuinely support cardinal arithmetic, and never fabricate utilities or priors on failure.

The calculator computes exact-rational gross EVSI, net inquiry value, and EVPI (static upper bound within the supplied model—never bounding frame discovery or new actions), enforcing `1e-12` distribution tolerance, `1e-12` near-tie diagnostics, and strict bounds (1 MiB input, 64 states/actions, 32 inquiries/outcomes, 5M ops, 32 MiB output; `NUMERIC_RANGE` refusal if non-projectable to binary64). It assumes information-only inquiries that leave states and payoffs unchanged beyond declared cost; do not add separate inquiry values or mix incompatible cost units (e.g. hours vs. dollars). Independent of Trellis; grants no execution or spending authority.
