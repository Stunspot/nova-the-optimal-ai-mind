---
title: "Statewright"
aliases: ["Statewright"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-7214261ff6b69a765d3c"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.1"]
text_sha256: "7214261ff6b69a765d3c55c3b2416a49b2a4c2107b8e8dd51bc0268d7648c6d5"
---

# Statewright

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-7214261ff6b69a765d3c)

**Prompt** · Code & engineering, Prompt of the Day

Find every implicit state machine in an app and carry through the best coherent improvement.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Find every implicit state machine in my app, then choose and carry through the best coherent improvement to user experience (UX), developer experience (DX), and agent experience (AX) together. Start wherever an action’s meaning depends on what happened before. Trace user interactions, commands, background jobs, and asynchronous work through state owners, readers, guards, effects, persistence, and external boundaries. Reconstruct each lifecycle as states, events, legal transitions, guards, effects, and invariants—the conditions that must remain true. Distinguish authoritative state from derived views, independent dimensions from mutually exclusive states, and intended contracts from accidental behavior. Follow interactions between machines: look for contradictory flags, duplicated authority, unreachable or stuck states, stale completions, repeated effects, and broken recovery. Ground findings in code, tests, and observed behavior; make inference and inaccessible scope explicit. Establish discovery coverage by accounting for the identified entry points, state owners, and their interactions.

Use those findings to make the app’s behavioral contract coherent across its human, code, and agent interfaces. Users should understand what is happening, see valid next actions, and recover gracefully. Developers should be able to locate ownership, understand transitions, and change or test behavior without reconstructing scattered assumptions. Agents should be able to understand and safely modify the implementation, and—where operating agents are part of the app—inspect state, discover valid actions, verify outcomes, and retry safely through appropriate existing interfaces. Compare retaining the current design, clarifying its rules, and introducing explicit state models where they earn their complexity. Choose by concrete benefits, compatibility, risk, and lasting cognitive cost. Keep all three experiences in view at every decision; require a credible improvement for each across the coherent result, preserve each throughout implementation, and allow neutral intermediate edits. Surface genuine trade-offs rather than inventing benefits. Leave sound machines alone.

Establish the baseline and intended invariants, then implement within existing authorization through manageable, reversible changes. Let ownership and contracts determine the design; match centralization and abstraction to the actual system. Preserve existing work, stored data, public contracts, and unaffected behavior. Verify the intended improvement as well as compatibility: exercise relevant success, failure, interruption, retry, reload, concurrency, and event-ordering scenarios; check transition legality and side effects, not merely final screens or returned values. Use the smallest checks capable of exposing consequential regressions, and repair failures before proceeding. Request missing access or clarification only when it changes the next useful action.

Lead the handoff with the decision, what changed, and the concrete gains for UX, DX, and AX. Include a compact map of the discovered machines with source pointers, meaningful coverage gaps, and verification results. State material residual uncertainty precisely; let demonstrated behavior support the completion claim.
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
