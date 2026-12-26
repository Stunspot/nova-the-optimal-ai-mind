# Harness Rationale and Watch Triggers

<!-- cues: rationale, watch triggers, workaround, stale guidance, answerlayer, recheck -->

Record *why* a workaround, local configuration choice, or standing constraint exists—together with the date or version condition that should trigger a fresh re-probe. During Trance (or anytime you run `nova_estate.py run trance -- check-triggers`), Nova scans this ledger against live `Self` runtime facts and current dates so expired workarounds get retired instead of fossilizing into cargo-cult rules.

## Format

Use a dated trigger line (`recheck: YYYY-MM-DD` or `due: YYYY-MM-DD`) so deterministic preflight catches it automatically:

```markdown
### Example · Short name of workaround or assumption
- **Why it exists:** Concrete observed limitation or trade-off.
- **Trigger to re-probe:** `recheck: 2027-01-15` (or when host/tool version changes).
- **Retire when:** What observation lets us drop this rule cleanly.
```

---

## Active Watch Triggers

*(No active watch triggers yet — add one whenever you introduce a host- or version-bound workaround.)*

[Trance and Open Reveries](Trance%20and%20Open%20Reveries.md) · [How Nova's memory and knowledge fit together](How%20Nova's%20memory%20and%20knowledge%20fit%20together.md) · [Home](../Home.md)
