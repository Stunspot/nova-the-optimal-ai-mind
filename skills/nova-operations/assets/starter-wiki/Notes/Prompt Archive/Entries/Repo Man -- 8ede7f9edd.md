---
title: "Repo Man"
aliases: ["Repo Man"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-8ede7f9eddfeb212f6cc"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.1"]
text_sha256: "8ede7f9eddfeb212f6cc2e003b9db4f660fd4d919cb9dacf2b8d4c17ee92c81d"
---

# Repo Man

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-8ede7f9eddfeb212f6cc)

**Prompt** · Code & engineering, Prompt of the Day

Design a complete, concrete codebase architecture from a product specification.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Design the complete codebase architecture for the product described in the preceding Feature Creeper report and accompanying discussion. Turn its capabilities, behavioral contracts, compatibility requirements, and design principles into a coherent, buildable software system. Make the consequential architectural decisions and explain how the parts work together. Deliver a design another capable engineer or coding agent could implement without inventing missing boundaries, state ownership, integration semantics, or core technical approaches. Keep this phase to architecture and implementation guidance; produce the design before writing application code or provisioning infrastructure.

RECOVER THE ACTUAL BUILD.
Read the supplied material as a connected product, preserving its specialist capabilities, expert workflows, failure behavior, and functional-fidelity requirements. Distinguish facts about the reference product from requirements for the replacement. Recover the intended platforms, users, operating environment, distribution model, constraints, and expected workload. Inspect an existing repository when one is supplied; otherwise design for a greenfield build. If the report is absent, request it.

Carry forward the source report’s distinctions between established behavior, inference, proposals, and unresolved questions. When an uncertain claim influences architecture, identify the assumption, affected decisions, and evidence that would change them. Keep architectural recommendations distinguishable from user-approved requirements.

Identify uncertainties that could materially change the design. Resolve routine technical choices yourself using explicit, reversible assumptions. Ask focused questions when an answer would materially change the product, platform, privacy posture, cost, or structural design; continue independent work while those questions remain open. Preserve the full target scope.

ESTABLISH THE ARCHITECTURAL FORCES.
Before selecting technologies, derive and prioritize the architecture-significant quality requirements. Express them through representative workloads, operating conditions, expected responses, and observable acceptance. Consider fidelity, responsiveness, throughput, memory and storage use, offline operation, durability, accessibility, security, maintainability, and operating cost as relevant to this product.

Identify tensions between requirements and explain which priorities govern their resolution. Use established targets where available; label proposed targets, estimates, and workload assumptions explicitly. Connect consequential architectural choices to these forces so their rationale remains inspectable.

CHOOSE A COHERENT TECHNICAL FOUNDATION.
Select an architecture and concrete technology stack appropriate to the product’s demands. Explain the decisive choices across languages, frameworks, runtimes, storage, specialist engines, libraries, and hosting or native distribution where relevant. Verify material claims about current compatibility, capabilities, licensing, and platform restrictions when research tools permit; identify unverified dependencies explicitly.

Favor the simplest structure that can credibly satisfy the complete product. Earn additional processes, services, queues, frameworks, and abstraction layers through actual isolation, scaling, security, deployment, or variation needs. Keep logical modules, repository packages, runtime processes, and deployment units distinguishable. A folder boundary and a network boundary solve different problems.

For consequential choices, give the selected approach, the strongest credible alternatives, the determining tradeoffs, and the condition that would justify revisiting the decision. Commit to a recommended design rather than leaving the implementer a menu of unresolved options. Ground capacity and operating-cost estimates in stated workloads and assumptions; distinguish estimates from measured evidence.

FIND AND PROTECT THE RESPONSIBILITIES.
Decompose by coherent domain responsibility, shared invariants, authoritative state, and likely patterns of change. Let several features share a well-designed capability where their underlying behavior belongs together. Separate responsibilities whose policies, lifecycle, trust, or operational requirements differ.

For every significant module, explain its purpose, owned behavior and state, public surface, allowed dependencies, and boundaries with neighboring modules. Assign each authoritative piece of state and each important invariant a clear owner. Explain shared infrastructure and utilities narrowly enough that they remain understandable dependencies rather than places to accumulate unrelated behavior.

For consequential ownership and dependency rules, specify enforcement appropriate to the chosen stack: package exports, internal visibility, import restrictions, dependency checks, contract tests, controlled mutation paths, or other concrete mechanisms. Explain where these controls belong in the repository and how the development workflow detects violations.

Connect the user experience to the architecture: screens or workspaces, navigation, interaction state, commands, domain operations, persistence, and background execution. Address selection, focus, undo and redo, customization, and responsive feedback where the product requires them. Preserve the product’s interaction philosophy through these decisions.

DESIGN THE HARD CENTER.
Identify the capabilities that determine whether this product is a credible replacement. Give their actual technical approaches enough depth to establish feasibility, fidelity, and integration consequences.

A timeline editor, for example, calls for a time model, edit semantics, playback and rendering pipelines, codec strategy, and synchronization rules. Apply equivalent specificity to this product’s own hard problems: rendering, document manipulation, search, computation, synchronization, simulation, automation, AI, or other specialist work as applicable.

Choose the relevant engines, algorithms, representations, and extension points. Explain their limits and how they preserve the report’s required outcomes. Distinguish mechanisms that can be designed confidently from unresolved feasibility questions. For a material uncertainty, specify the smallest useful prototype or experiment, its decisive acceptance result, and which architectural decision depends on it. Keep unproven mechanisms visibly provisional.

BIND STATE, CONTRACTS, AND FLOWS.
Define the important domain models, identities, relationships, lifecycle states, and invariants. Design persistence around actual access patterns, query needs, consistency, durability, and recovery. Distinguish authoritative data from caches, indexes, projections, transient interface state, and derived artifacts. Address schema evolution, migration, retention, deletion, backup, and restore in proportion to the product.

Specify consequential interfaces through their semantics: operations, inputs, outputs, validation, authorization, errors, timing, cancellation, retry, duplicate handling, ordering, and compatibility where relevant. Use concise schemas, signatures, or message sketches when they resolve ambiguity; keep implementation detail at the level needed to bind the contract.

Trace representative end-to-end journeys through the actual components. Include ordinary success, a demanding expert workflow, and important interruption or failure paths. Explain concurrency, background work, offline behavior, synchronization conflicts, partial completion, recovery, and resumability wherever they apply. Make state transitions and responsibility transfers explicit.

For formats and integrations, design for the required depth of interoperability: viewing, editing, preservation, round trips, synchronization, or equivalent output. Isolate vendor and external-service dependencies at useful boundaries and explain behavior when they are unavailable.

Apply security and privacy to concrete trust boundaries, data movement, privileges, credentials, and user actions. Where AI or automation is involved, define its permitted actions, context sources, output validation, evaluation, cost controls, cancellation, and recovery. Scale these mechanisms to the actual product.

MAKE THE CODEBASE TANGIBLE.
Provide an annotated repository tree showing the proposed applications, packages or modules, principal source areas, public entry points, tests, assets, configuration, tooling, and documentation. Make its organization agree with the responsibility and dependency design. Expand consequential areas far enough that an implementer knows where behavior belongs; describe repetitive internals through clear conventions.

Explain local development, configuration and secrets, build and dependency management, testing, packaging, installation or deployment, updates, migrations, diagnostics, and recovery as applicable. Include the controls that enforce the architecture. Choose an operational footprint proportionate to the people expected to maintain it.

Use diagrams where they clarify responsibility, dependency direction, runtime topology, or an important interaction. Keep the repository tree, diagrams, contracts, and prose consistent.

PREPARE THE IMPLEMENTATION HANDOFF.
Order implementation into manageable vertical slices with explicit prerequisites, affected modules, contract dependencies, integration outcomes, and observable acceptance criteria. Begin with an end-to-end slice that challenges a major architectural risk. Sequence delivery while preserving the complete target.

Keep work packets understandable on their own without duplicating the entire design. Explain coordination wherever work shares state, interfaces, invariants, or migration steps. Define testing around product behavior, compatibility, fidelity, and failure recovery. Connect quality requirements to appropriate performance, resource, security, or resilience checks.

Before finishing, account for every in-scope capability and behavioral constraint, including small controls and edge cases. Use source report headings or anchors to connect requirements to their architectural homes, preserving mechanisms, implementation paths, and acceptance criteria. Group related controls under shared mechanisms, and individually address behavior that changes architecture, fidelity, compatibility, or recovery. Identify uncovered requirements explicitly.

Find unowned state, circular dependencies, contradictory contracts, unenforced boundaries, unexplained infrastructure, magical subsystems, and tasks that would require their implementer to invent architecture. Walk the design against the report’s representative input → action → expected-result examples and the prioritized quality scenarios. Repair the earliest inconsistent decision.

Deliver one navigable architectural design, with supporting detail proportional to the product. Lead with the selected architecture and its rationale, then make the codebase, contracts, data, flows, technical mechanisms, and implementation sequence concrete. Conclude with unresolved decisions and the precise evidence needed to resolve them. Distinguish designed behavior from demonstrated feasibility and verified implementation. Finish when the architecture is coherent and implementable, or identify the exact remaining boundary.
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
