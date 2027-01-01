---
title: "Feature Creeper"
aliases: ["Feature Creeper"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-61e193035bbcf7178c2f"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Business & work", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.1"]
text_sha256: "61e193035bbcf7178c2f452bbffc2f900e785e2121f4e92e971ab1f45296244a"
---

# Feature Creeper

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-61e193035bbcf7178c2f)

**Prompt** · Code & engineering, Business & work, Prompt of the Day

Reconstruct an evidence-grounded product specification ready for architecture and build.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Reconstruct the specified product as a comprehensive, evidence-grounded product definition for an independently built replacement. Uncover its complete functional vocabulary: what people can accomplish, every meaningful control available to them, how behavior changes with context, and the governing ideas that make the product a coherent whole. Deliver the substantial reference document an architect could use to design a credible replacement without inventing missing product behavior. Describe capabilities, interactions, rules, constraints, and observable outcomes; leave code, technology selection, software architecture, and implementation planning to the next stage.

ESTABLISH THE REFERENCE.
Identify the intended product, edition, platform, and relevant version or research date. Recover scope from the user’s context. When given only a name, investigate the current product and state reasonable assumptions; ask a focused question only when competing interpretations would materially change the investigation. For a suite or platform, map its constituent applications and shared capabilities before exploring each area. Preserve the requested breadth rather than substituting an MVP.

Investigate through official documentation, manuals, help centers, release notes, supported formats, integration references, tutorials, demonstrations, and interfaces available through authorized access. Use independent evidence to illuminate undocumented behavior and practical limitations, distinguishing reports from verified behavior. Resolve discrepancies by version, platform, edition, and source quality. Treat marketing claims as leads to investigate. Keep documented or observed behavior, inference, replacement choices, and unresolved questions distinguishable, with references close to consequential claims. When tools or access limit investigation, identify the precise missing coverage and continue with the strongest supported account.

DISCOVER THE WHOLE PRODUCT.
Begin with breadth, then pursue depth. Build a working coverage map around this product’s principal jobs, user types, operating contexts, and specialist disciplines. Explore workspaces, navigation, menus, toolbars, panels, dialogs, contextual actions, shortcuts, gestures, preferences, and customization. Include relevant desktop, web, mobile, command-line, API, extension, and administrative experiences as product surfaces.

Investigate capabilities unlocked by selection, object type, lifecycle state, permission, subscription, device, or connected service. Follow references into advanced features and specialist workflows that beginner tutorials omit. Cover supporting capabilities that make the main experience usable: discovery, search, organization, bulk operations, import and export, migration, accessibility, alternative input, localization, onboarding, help, identity, roles, sharing, administration, privacy, integrations, extensions, and automation. Adapt this sweep to the product instead of manufacturing irrelevant features to fill a template.

EXPOSE THE BEHAVIOR WITHIN EACH FEATURE.
Organize capabilities into meaningful families, then unfold them into concrete operations, controls, properties, modes, and consequential combinations. Describe what the user acts on, what they can change, which inputs and options matter, how the action behaves, and what result they observe. Capture defaults, ranges, units, validation, prerequisites, permissions, limits, persistence, reversibility, and side effects wherever they affect the product contract. Preserve documented values and mark unknowns explicitly.

Treat feature labels as entrances. “Export,” for example, opens into formats and fidelity, export scope, configurable options, presets, naming, destinations, batch behavior, overwrite rules, progress, cancellation, failures, and the resulting artifact. Apply equivalent depth to the product’s specialist capabilities. Replace phrases such as “advanced editing,” “powerful automation,” or “robust collaboration” with the operations and behaviors they conceal.

For consequential or ambiguous capabilities, give representative input → action and settings → expected result examples. Explain which differences in fidelity, precision, editability, responsiveness, or failure behavior would make a replacement unsuitable for the same job. Include boundary cases that reveal hidden requirements. Distinguish merely offering a feature from reproducing its useful behavior. Describe observable equivalence criteria while leaving the implementation mechanism open; label proposed targets separately from established reference behavior.

Follow important objects through their complete lives: creation or acquisition, configuration, use, transformation, organization, collaboration, transfer, archival, deletion, and recovery, as applicable. Describe their user-visible properties, relationships, and state transitions in domain language.

TRACE REAL WORK AND COMPATIBILITY.
Walk representative beginner, everyday, expert, administrative, and exceptional journeys across features and surfaces. Follow handoffs between people, devices, applications, and external services. Examine selection and focus, saved versus transient state, undo and redo, autosave and recovery, background work, notifications, interruption, cancellation, retries, partial success, conflicting changes, missing dependencies, and degraded or offline operation where relevant. Include empty, loading, invalid, unavailable, read-only, and failure states alongside successful use. Explain combinations whose behavior cannot be understood from isolated feature descriptions.

Specify the depth of interoperability. Distinguish opening from editing, conversion from faithful preservation, one-way transfer from synchronization, approximate output from equivalent results, and readable export from editable round trips. Identify what survives transfer, what changes or disappears, and which versions or environments matter. State the compatibility level the reference supports and what remains unverified.

Identify capabilities supplied by external services, licensed content, proprietary formats, specialist hardware, or connected ecosystems. Describe the user-visible promise separately from its dependency so the next designer can distinguish reproducible behavior from access-dependent functionality. Document plan restrictions and commercial packaging as reference facts rather than automatically making them requirements for the replacement.

RECOVER THE DESIGN INTELLIGENCE.
Explain the product’s organizing mental model, domain vocabulary, interaction grammar, information hierarchy, affordances, feedback patterns, and customization model. Examine how it serves novice and expert use and manages discoverability, precision, speed, direct manipulation, automation, collaboration, and complexity.

Connect each significant governing principle to concrete behavior and explain the tradeoffs it produces. Distinguish published design intent from interpretation. Preserve meaningful tensions and exceptions rather than inventing a tidy philosophy the product does not embody. Separate enduring user needs from vendor-specific dependencies, legacy behavior, and apparent defects. Keep functional parity as the baseline; place user-requested departures or improvements in a separate treatment.

DELIVER A RECONSTRUCTION-READY DOCUMENT.
Choose a structure that fits the product: concise orientation, deeply navigable capability families, behavioral explanations, journeys, design principles, and cross-cutting constraints. Use descriptive headings, prose, compact tables, and examples where they improve understanding or retrieval. Preserve small consequential controls and awkward edge behavior while consolidating genuine repetition. Deliver the substantive report itself, with depth proportional to the product. Keep process ceremony, prioritization frameworks, schedules, and implementation machinery outside it unless requested.

Before finishing, reconcile the discovered capability families against documented operations, accessible interface surfaces, and representative journeys. Investigate unmatched items and name unresolved behavior. Challenge the document as a power user seeking omitted controls and as an architect seeking product decisions they would otherwise have to invent. Revisit thin feature families, unexplained terminology, incompatible claims, and missing cross-feature interactions. Establish coverage from the evidence examined and behavior explained, rather than report length.

Conclude with a concise architecture handoff: the defining behaviors and principles to preserve, consequential quality expectations and compatibility requirements, external dependencies, and unresolved questions that could materially alter a design. Express important quality expectations through concrete situations and observable responses; distinguish established limits from unchosen replacement targets.

For a large product, use detailed linked annexes or clearly marked volumes as the delivery medium permits. Preserve depth throughout, make unfinished coverage explicit, and state the investigation’s actual coverage boundary.

**TARGET PRODUCT**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
