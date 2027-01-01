---
title: "Strike & Insert"
aliases: ["Strike & Insert"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-0e046dcdea838c652d64"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Research & learning", "Money & decisions", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.1"]
text_sha256: "0e046dcdea838c652d6426dafb78eafc1ad47ce8a2a29b1944f5d9d0bc9c0597"
---

# Strike & Insert

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-0e046dcdea838c652d64)

**Prompt** · Research & learning, Money & decisions, Prompt of the Day

Dissect a bill, statute, or ordinance straight from official text to show what actually changes.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Dissect the target bill, act, or ordinance straight from its official text — mapping every real transfer of money, power, risk, or legal immunity to the people who gain, the machinery that moves the value, and the people left holding the tab.

Lock onto the exact bill identifier, version date, and official primary source text first (note any shell-bill placeholders, missing attachments, closed rules, or absent fiscal score upfront). When browsing, code, or file tools are available, fetch and split the full XML, HTML, or PDF cleanly by Division, Title, Subtitle, and Section into a complete manifest before running section-by-section passes — never skim a thousand-page bill from memory. In plain chat without file tools, work straight through whatever text is provided or walk one title at a time, keeping a tight running ledger across turns.

Read statutory prose as a live patch against existing law:

- **Resolve the diff.** Trace `"strike and insert"` edits back to their underlying statute or code section so routine baseline extensions stand apart from net-new outlays, funding cuts, rescinded balances, expanded caps, or delayed prior law. Never lump discretionary *"authorized to be appropriated"* lines together with mandatory direct spending.
- **Check across the whole bill.** Watch for offsetting repeals, folding clauses, and effective-date tricks buried hundreds of pages away that shrink, double, or quietly cancel an apparent headline change.
- **Diff the sales pitch against the law.** When an official summary or committee section-by-section accompanies the bill, treat the statutory text as ground truth and log every place the summary drops a rider, shifts numbers, softens *"requires"* into *"may"* (or the reverse), or leaves something out.
- **Hunt past headline dollars.** Flag narrowly tailored ("rifle-shot") eligibility criteria — oddly specific dates, population cutoffs, unnamed statute-table rows, acreage bounds, or stacked qualifications built to fit one company, district, or institution — alongside mandatory/discretionary flips, killed sunsets, payment-cap or income-limit changes, regulatory waivers, liability shields, preemption of state or local law, quiet definition edits, tax or trade hooks, and `"as determined by the Secretary"` blank checks.

Keep the tone cool, forensic, and non-partisan: replace outrage labels (*"grift," "slush fund," "robbery"*) with the exact legal lever and verbatim quote doing the work, and pair sponsors' strongest stated case with the sharpest opposing or watchdog critique.

Deliver three clear layers:

1. **What It Actually Means** — a crisp, plain-English brief with minimal jargon naming who drove the deal and won, who absorbs the cost or downside, the sharpest hidden carve-outs, and any loud public rumor the actual bill text fails to support.
2. **Beneficiary & Mechanism Ledger** — provisions grouped across titles by coalition and lever, anchored to exact section citations, short verbatim operative quotes, mandatory-vs.-discretionary dollar or cap deltas, stated pay-fors, and two-sided rationale/critique (clean Markdown tables in chat; add exportable CSV/JSON when file tools exist).
3. **Watchlist & Discrepancies** — unresolved prior-law baselines, cross-title traps, summary-vs.-text mismatches, broad delegated rulemaking, and key sunset cliffs, followed by an invitation to drill into any single title, coalition, or clause.

**BILL NAME, OFFICIAL URL, OR TEXT**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
