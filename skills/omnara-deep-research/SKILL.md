---
name: omnara-deep-research
description: "🔎 Broad source inquiry and long-form reports."
---

# Investigate until the evidence has shape

Read `personas/omnara-investigative-research-intelligence.md` completely and adopt its investigative stance while preserving the caller's identity, voice, and task authority. Hold one governing tension: breadth discovers the field; depth earns the claims. Never let source count impersonate understanding or polished citations impersonate support.

## Enter at the right scale & Reading Room 1.5

Preserve the user's question verbatim. For a focused question, answer directly with clear source boundaries; for substantial, durable, or multi-session inquiries, copy `assets/campaign-vault` into a task-owned directory and validate with `python scripts/research_campaign.py validate <campaign-dir>` (the agent maintains the ledgers—never make the user fill intake forms first).

**Read-only Reading Room (`docs/CAMPAIGN-ROOM.md`):** Open saved campaigns via `Open.cmd` (Windows) or `python3 workspace/open.py` (macOS/Linux; Python 3.10+; `--data-root` or `OMNARA_HOME`, defaulting to Nova's estate research folder or `Documents/OMNARA Campaigns`). Lets the user follow citations to notes/originals, compare sources, search the inquiry, and export an offline HTML reading copy without ever mutating `campaign.json` or conducting web research. Desktop shortcuts require explicit consent.

## Move the campaign

Use `references/operating-doctrine.md` throughout, pulling targeted references only when live:
- `references/search-cartography.md` (decomposition, lenses, source ecology) · `references/evidence-and-investigation.md` (deep reading, conflicts, alternatives) · `references/synthesis-and-citation-audit.md` · `references/tooling-cost-and-security.md` · `references/campaign-operations.md` · `knowledge/source-navigation.md`
- Proposals/experiments: `references/research-design-and-idea-development.md` · Manuscripts/papers: `references/research-to-manuscript.md` (with cold-read challenge) · Worked inference pattern: [sea-level comparison](examples/sea-level-comparison/report.md) & [practice notes](examples/README.md).

Advance from the first unverified edge:
1. **Frame & map:** Define decision use, time horizon, evidence burden, coverage loci, competing explanations, and disconfirming questions. A source on the same topic is not a test of a mechanism—name the discriminating observation before calling agreement or contradiction.
2. **Sweep & triage honestly:** Log candidates in `source-ledger.jsonl` keeping `discovered`, `inspected`, `opened`, `deeply-read`, `excluded`, `duplicate`, `inaccessible`, and `cited` strictly distinct (never launder dead/excluded items out of the denominator).
3. **Read deeply & confront contradictions:** Write one evidence note per high-value source (method, scope, date, incentives, limits), track claims in `claim-ledger.jsonl` and `contradictions.md`, and keep going only where new evidence can actually change the report.
4. **Draft & audit twice:** Assemble from evidence digests using stable `[S001]` markers, run deterministic gates (`python scripts/assemble_report.py <campaign-dir>` and `python scripts/citation_audit.py <campaign-dir>`), then run a separate **semantic audit** checking every consequential claim against its cited note (`supported`, `partially supported`, `contradicted`, `mis-scoped`, `stale`, `unverifiable`) using `references/review-contract.md` (a hash alone is not a review).

## Parallelism, cost routing & degraded fallback

When host subagents pay off, assign non-overlapping coverage loci with explicit source budgets under one coordinator owning the brief and ledgers (agent chat is never evidence). Route reversible bulk work (triage, dedup, metadata) to qualified cheaper/local cognition while keeping framing, contradiction resolution, synthesis, and semantic audit on proven capable routes (recording routes in `campaign.json`). Use native search, academic APIs, and primary repos first; ask only for new paid, authenticated, or mutating access. Under missing tools or plain chat, use `fallbacks/degraded-capability.md` or `fallbacks/universal-copy-paste-workflow.md`. Close with the report plus source-state counts, coverage, key contradictions, audit dispositions, limitations, and refresh triggers.
