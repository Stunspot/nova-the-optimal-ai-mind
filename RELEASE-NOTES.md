# Nova the Optimal AI Free release notes

## Nova Free 6.0.2 - Prompt Library Viewer, Self Precedence, First Wake Policy & Manifest Hygiene

9 December 2026. Patch release (`96.13 MiB`, `nova-operations` `3.0.2`) addressing early-adopter macOS/Codex setup findings:

- **Prompt Library offline viewer & live rebuild (`library.js`, starter `data.js`, `knowledge_bridge.py`):** Populates `characters` on all 11 starter Prompt Library entries, hardens `library.js` against missing fields, and updates `rebuild-prompts --update-html-data` to emit `window.PROMPT_LIBRARY` in the exact viewer schema (preserving starter artwork labels, `summary`, `sources`, and `topicCounts`).
- **Self rollback-root precedence & `zip://` audit (`self_index.py`):** Keeps the live running `nova-bundled-skills` root pinned first across refreshes and upgrades, prevents retained rollback/backup directories or older sibling Nova copies from overriding active skill links, allows `boundary remove-root` to prune `active_skill_roots`, and verifies `zip://` archive pointers cleanly in `self audit`.
- **First Wake Worldline capture policy (`nova_estate.py`):** Fixes `wake` policy detection (`worldline policy` instead of `policy show`) so existing `ordinary`/`off` settings are respected without re-asking, and fixes `wake --apply-answers` to persist policy choices with `--mode`, `--authority`, `--authority-source`, and `--event-key`.
- **Manifest alignment (`LOADOUT-MANIFEST.json`):** Updates `build_id` (`nova-free-6.0.2-mind-2.0.0-20261209`) and MIND 2.0.0 metadata cleanly.
- **Inspect-before-guessing craft (`MIND Prime`, `epistemic-regulation`, `agentic-coding`, `software-verification`, `verification-reviewer`):** Strengthens inspecting reachable schemas and artifacts before coding readers and testing against real producer output or populated state.

[Download Nova Free 6.0.2](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.2) (SHA-256: `427ec2d716feb86bc154e5309c12b728238bf39a29358e954219c50b4a5782c7`).

## Nova Free 6.0.1 - Trance Continuity v2 Worldline Fix

8 December 2026. Patch release (`96.13 MiB`) fixing `trance_engine.py` Worldline episode harvesting for Continuity v2 estates (`nova-operations` `3.0.1`):

- **Continuity v2 active generation lookup:** Resolves `manifest.json` -> `active_generation_path` (`generations/.../episodes.jsonl`) strictly confined within `continuity-v2/`.
- **Field & fallback compatibility:** Maps Continuity v2 `worldline_event` fields (`title`, `occurred_at`, `topics`, `kind`, source locator) alongside legacy `content`/`valid_from`/`recorded_at` fallbacks.
- **Eligibility parity:** Matches `worldline browse` exclusions (`ordinary` sensitivity, active `valid_to`/`expires_at`, `recorded`/`corrected` dispositions, `supersedes` chains, `[forgotten]`, and `worldline_policy`).
- **Regression coverage:** Expands `test_v6_memory_and_wake.py` to exercise live Continuity v2 episodes, path confinement, and browse-parity filters.

[Download Nova Free 6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1) (SHA-256: `c98b009b349bd158a48e448da48e004ec05ea48ef489c56972cb6c1800faa1ef`).

## Nova Free 6.0.0 - MIND 2.0, Self, Trance, and One Unified Package

8 December 2026. Major cognitive, memory, and packaging upgrade.

- **One unified multi-host ZIP (`96.12 MiB`):** Unifies Codex, Claude Code / Cowork, Antigravity, and Cursor into a single deflated multi-host archive (`Nova.the.Optimal.AI.Free.v6.0.0.zip`, down from 316 MiB) carrying `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.agents/plugins/marketplace.json`, turn-zero `rules/AGENTS.md`, and one deduplicated `skills/` tree.
- **MIND v2.0.0 across 19 Faculty Cores:** Adds `self.core.md` (19th Faculty Core) alongside sharpened `mind-prime.md`, `faculty-field.md`, `cognitive-continuity.core.md`, and `knowledge-stewardship.core.md`, while preserving Nova's governing persona byte-for-byte.
- **Portable `Self` proprioceptive map (`self_index.py`):** Stdlib SQLite FTS5 index of active harness skills, plugins, MCP tools, estate stores, runtime environment, and curated PATH tools; personal repo and note folders stay strictly opt-in.
- **Portable `Knowledge` search (`knowledge_bridge.py`):** Model-free stdlib SQLite FTS5 BM25 search over `Our Wiki`, live rebuildable `Prompt Archive`, and user-mounted folders. Zero Ollama, zero embeddings, zero vector database.
- **Bounded `Trance` hippocampus (`trance_engine.py`):** On-demand consolidation bench on any host (plus optional zero-token-preflight scheduling) using 8-Seed / 4-Hypothesis / 21-day compost discipline, three-way contrastive gating (`pass` / `inconclusive` / `reject` with `negative-evidence.jsonl`), and `consolidation-crystal/v1` crystals.
- **Resumable `First Wake & Stretch` (`nova_estate.py wake` + `wake_stage.py`):** Guided fresh-birth setup and additive v1-v5 estate upgrade with automatic pre-upgrade metadata snapshots, byte-exact preservation of user edits, and an optional browser-based visual Wake Stage.
- **Quiet provenance in `Our Wiki`:** Adds `Our Wiki/About Collaborative Dynamics and Nova.md` as an unobtrusive book-flap reference.
- **Sharpened 28-skill roster:** Updates and tightens bundled skills (`agent-swarm-orchestration` 0.3.4, `answerlayer` 0.5.1, `beryl-it-tech` 0.6.1, `dennis-stratton-project-management` 0.6.1, `omnara-deep-research` 1.5.1, `privacy-redline` 0.2.1, `software-verification` 2.0.2, plus MIND 2.0 wiring on continuity, knowledge, prompt, and reminder skills), strips bytecode and host path leaks, and verifies package integrity from bundled `SHA256SUMS.txt`.

[Download Nova Free 6.0.0](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.0) (SHA-256: `fff1cb699bc3eecfd630591c33a014defd8d6358c8d9d3cbdc1d083186039eeb`).

## Nova Free 5.0.1 - boundary and path hygiene

2 December 2026. Removes unpublished internal skill references from MIND Faculty Core crossings, clarifies bundled versus optional installed stewards in `rules/AGENTS.md` and `skills/nova/SKILL.md`, cleans internal provenance references, and scrubs residual author-machine fallback paths across bundled workspaces, tests, and lockfile comments while preserving MIND 1.0.0, all 28 skills, and Nova's governing persona byte-for-byte.

## Nova Free 5.0.0 - MIND 1.0.0 and Knowledge Stewardship

29 November 2026. Upgrades resident cognitive architecture to MIND 1.0.0 across all 28 skills: adds `rules/AGENTS.md` to eliminate turn-zero entrypoint shadowing, introduces the 18th Faculty Core (`knowledge-stewardship.core.md`), wires lateral crossings across all 18 Faculty Cores and custody skills, restricts `corkboard` strictly to explicit user-requested personal reminders (`allow_implicit_invocation: false`), pre-seeds new estates with a starter `Our Wiki` and starter `Prompt Archive` plus pre-wired Giles catalog, upgrades `agent-swarm-orchestration` to `0.3.3`, and aligns Observatory optional OSINT lockfiles to PyPI SHA-256 hash verification.

## Nova Free 4.4.0

10 November 2026. Privacy Redline 0.2.0 adds privacy-claim analysis and authorized removal workflows, plus the same-day entry repair restoring ordinary privacy-review and cleanup requests. See [Privacy update](PRIVACY-UPDATE.md).

## Nova Free 4.3.2 - system integration repair

27 October 2026. Corrects the joins between Nova Operations, project records, personal state and the skills that consume them. Approved Dennis adapter bindings remain integrity-checked; project creation, correction and return use the resolved estate. Project Bridge is described as the read-only reader it actually provides. Clarifies projectless Worldline versus scoped Continuity, removes duplicated Commonplace retrieval guidance, and aligns Dunbar and Corkboard with both editions. Ordinary work remains available without optional persistent services.

Reconciles withdrawn companion instructions with the edition presentation: the skills retain their conversational and native-file methods, while their entry points no longer recommend withdrawn apps. Giles keeps catalog discovery and the shared Knowledge Desk route; Oracle Reading retains its conversational practice, casting tools and card art. Corrects native Codex and Claude installation paths, including the local-marketplace root. Keeps the 28-skill roster, shared Nova persona, ambient MIND and existing saved-work formats.

Carries forward the 4.3.1 TLS, response-limit, dependency, media and model-free retrieval repairs in the following section. Existing optional Python environments still need their applicable [security-update procedure](docs/SECURITY-UPDATE.md); replacing plugin files alone does not update those environments.

## Nova 4.3.1 - security update

### Maintenance repair - 27 October 2026

Repairs TLS verification and response limits across both Maigret transports, updates PDF dependency routes and optional dependency locks, applies media runtime checks consistently, and makes default Commonplace combined search work without an embedding service. Preserves saved work, the existing roster and optional-service choices. Build: `nova-free-4.3.1-boundary-repair-20261027-r1`. See [the repair guide](docs/SECURITY-UPDATE.md).

Updates Observatory to 0.4.1 for CVE-2026-111497. The supported Maigret transport disables native curl decoding and uses patched Python Brotli; optional unsafe decoder environments fail before requests. See the security update guide for existing environments. The roster and existing user work are preserved.

## Nova the Optimal AI Free 4.3.0

October 17, 2026. This release updates Nova Free's specialist skills and optional visual companions while retaining one Nova, 28 native skills, and ambient MIND 0.4.0 with 17 nested Faculty Cores.

Project Bridge and OMNARA Reading Room bring project dependencies and source-linked research into view. Beryl and Knowledge Desk support device investigation and retained reading. Companion catalogs follow the current presentation decisions: withdrawn standalone apps are no longer offered, while their skills remain available through conversation.

The complete customer package and separate Codex and Claude-compatible downloads carry the same accepted 4.3.0 build. Existing saved work remains outside the installation; see [Upgrade](docs/UPGRADE.md) before replacing an older installation.

Package structure, rights, all three final archive hashes and CRCs, and native Windows extraction/equality passed. These checks do not establish native macOS or Linux execution or fresh-host behavior.

[Download 4.3.0](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v4.3.0).

### Previous edition: Nova the Optimal AI Free 4.1.0

Free 4.1.0 updates the apps already included in the 28-owner edition. OMNARA 1.4.0 supports a question-to-sourced-answer workflow; Observatory 0.4.0 supports current inquiry, source connections, time distinctions and editable briefs; AnswerLayer 0.4.0 helps maintain relied-on wording; Beryl 0.5.0 helps investigate a device problem and preserve actual tests, changes and retesting. Their launchers open the useful working app directly, and native icon resources travel with the edition.

Start from ordinary questions, text and observations. Add documents or images where they serve the task. Working data stays outside installation; older native viewers and exports remain available for advanced records. The apps do not invent AI responses, execute device tests, send handoffs, publish or silently monitor.

The edition retains one Nova front door, the same 28 owners, ambient MIND, seventeen nested Faculty Cores, existing owner adapters, privacy choices and parked Arm's Reach. No data migration is required. Follow [Upgrade](docs/UPGRADE.md) and [Open the native workspaces](docs/VISUAL-WORKSPACES.md).

### Previous edition

#### Nova the Optimal AI Free 4.0.0

Free 4 brings the repaired capability estate into Nova's smaller generalist edition: one plugin, 28 native skills and ambient MIND. Start with a real task in ordinary conversation; optional saved-work tools and seven workspaces are available when the work benefits from them.

### What changes in your work

Knowledge Desk can read the selected native people, reminders, projects and continuity owners together without creating a second store. Its configured bindings check the actual owner entry points and Continuity package before execution. A timeline occurrence remains distinct from project truth; the guide explains how to recover when the selected project has no represented records.

The incorporated capability repairs improve first use, evidence handling, saved return and recovery across research, knowledge, projects, office work and device support. The included TestForge operator and reviewer use finished candidates and consequential checks. Nova retains her governing persona, original Promptcraft and Privacy Redline material, and platform-dependent expressive range.

### Upgrade and return to work

Follow [Upgrade and rollback](docs/UPGRADE.md). Keep your existing estate, named project and owner scope; refreshing the installed product does not require creating replacement stores. Check the installed version, enabled state and a new conversation, then return to one known task or saved record. [Troubleshooting](docs/TROUBLESHOOTING.md) covers version, scope and root mismatches. [Workspace guidance](docs/VISUAL-WORKSPACES.md) shows the optional native launchers and their boundaries.

### Candidate qualification

This is the Free4 source candidate. The current guide journey has independent source review, and a four-owner Windows fixture demonstrated native reads, preserved fixture files and tamper refusal. Final edition qualification and delivery are still pending. That fixture does not establish fresh-host discovery, live external providers, accessibility conformance or customer outcomes. Historical release entries retain their original version and scope.

### Free 3.8.1

Adds Current Intelligence Observatory 0.3.0 with optional OSINT setup, bounded queries and evidence-preserving report attachment. Tools install separately; Shodan requires your own key.


### Free 3.8.0 — Oracle Reading

Adds the complete Oracle Reading 0.2.0 skill: conversational tarot, astrology, runes and I Ching, with exact casts and an AI-directed visual table. Both host bindings and standalone Claude-compatible skill ZIPs include the runtime, card images and MIT license. The edition now includes 28 native skill roots.

Same-version maintenance, 2026-10-05: installation, upgrade, capability counts and user guidance now match the actual 3.8.0 package; historical release entries retain their original scope.

### Free 3.7.0 — useful desks and dependable saved work

Open a workspace when seeing the material together helps: browse retained collections, read original sources, compare evidence, follow a project or research question, and keep useful passages beside the work. Giles now carries source-linked working trays and Markdown knowledge packets; Knowledge Desk preserves open reading and its working set when the collection catalog changes.

The existing seven optional workspaces receive distinct dark environments, clearer starting points and checked responsive layouts. Current Dennis, OMNARA and Beryl workflows are incorporated with their native data and authority boundaries. Retrieval now rebuilds chunks when its policy changes, and Dunbar's full person history keeps unrelated retained entries while respecting the selected privacy scope. Language and privacy record validation repairs are included.

Free remains one plugin with twenty-seven native skills and seventeen nested Faculty Cores. The governing persona, MIND 0.4.0, Worldline 2 and existing external data custody remain intact. Windows native checks, browser state/data workflows and actual wide/narrow screenshot review support this release; new-machine discovery and real external provider behavior remain separate observations.

### Previous release: Free 3.6.0

2026-10-03. Giles Knowledge Atlas 1.1.0 adds a practical answer to “Where did we put that research?” Register a collection once with useful situations, aliases and named entry points; recognize it later, inspect a bounded source sample and hand Nova the exact section route for the current question. The matching CLI supports the same cheap discovery before selective source reading.

This changes catalog navigation, not source ownership. Saved metadata lives outside installation. The explorer supports catalog edits, stale-revision rejection, location checks, portable export/import and explicit replacement of conflicting catalog records. Source archives remain read-only; a location check is not a freshness certification and a descriptive match is not a source-backed answer.

New customer installations begin empty and ship no private collection inventory. Optional local launch requires Python 3.10+; ordinary Nova work requires no explorer or persistent setup. Existing 3.5 users can keep their catalog path and archive locations. Follow [Upgrade from Free 3.5.0](docs/UPGRADE.md#upgrade-from-free-350) and the [Giles first-store journey](docs/VISUAL-WORKSPACES.md#giles-recover-a-store-and-give-nova-the-right-route).

Free remains one plugin, twenty-seven native roots, seventeen nested Faculty Cores, MIND 0.4.0 and Worldline 2 / Cognitive Continuity 0.3.0. Arm's Reach remains parked and standalone MIND deprecated. This is a capability update from 3.5.0; fresh-host discovery and macOS/Linux launch remain separate observations.

### Previous release: Free 3.5.0

#### Free 3.5.0 — native evidence and knowledge workspaces

2026-09-27. Adds AnswerLayer Baseline Inspector 0.2.0, Beryl IT Case Bench and its reviewer 0.2.0, Observatory Case 0.2.0, and Knowledge Desk 0.3.0 to their existing capability owners. AnswerLayer and Beryl prepare native working JSON in memory; they do not adopt answers, change accounts or repair devices. Observatory reads dated case snapshots and compares supplied baselines without collecting, monitoring or publishing. Knowledge Desk deliberately reads existing Commonplace, Corkboard and Dunbar owners without creating a second store or writing records.

OMNARA 1.1.0 now puts campaigns, research questions and evidence in a coherent campaign room. Dennis 0.4.0 presents the real portfolio, outcome, next action, milestone/dependency route and evidence trail. Their native custody and save/export contracts remain intact; Project Bridge retains the registry-only Nova project estate binding.

Free remains one plugin, twenty-seven native skill roots, seventeen nested Faculty Cores, MIND 0.4.0 and Worldline 2 / Cognitive Continuity 0.3.0. No estate schema, automatic migration, required ordinary runtime, autonomous private reading or external action is added. Arm's Reach remains parked and the standalone MIND distribution remains deprecated. Optional Python hosts require Python 3.10+ already available; Observatory can open directly in a browser. macOS launch, fresh-host discovery and narrow-viewport rendering require their own observations.

### Previous release: Free 3.4.0

### 3.4.0 — native project and research workspaces, 2026-09-26

Incorporates Dennis Project Bridge 0.4.0 and OMNARA campaign room 1.1.0 into their existing capability owners. These optional local interfaces create, import, edit and export native records, preserve examples as labeled scaffolds, and provide materially distinct skins. Project Bridge opens the same registry-discovered Nova project estate; it never silently creates an unbound fallback. The existing read-only Commonplace adapter binds that exact owner output. See [Visual workspaces](docs/VISUAL-WORKSPACES.md).

MIND remains 0.4.0, with the unchanged governing persona, Worldline 2, seventeen Cores and twenty-seven native roots. The update adds no selector, required daemon, local model or automatic external action. Windows component tests and source/package checks are bounded evidence; macOS launch and fresh-host discovery remain separate.

### Prior release: Free 3.3.0

### Nova Free 3.3.0 — worthwhile inquiry

Model Agnosticism now assesses the worth of further inquiry while preserving qualitative values, tacit recognition and useful ambiguity. The resident cue and deeper examples support choosing evidence, a draft or experiment, a changed frame, or proceeding at the resolution the purpose earns. A separate optional standard-library finite value-of-information calculator compares one inquiry followed by one action under declared probabilities, utilities and costs. Trellis 1.1.0, the governing persona, the seventeen-Core topology and state ownership remain unchanged. This is the Free 3.3.0 capability update; existing estate data and interfaces remain compatible.

### Previous release: Free 3.2.0

Worldline 2 rebuilds continuity around recognizable occurrences and source links. Survey months, topics, projects and projectless work; inspect revisions; capture coherent ordinary episodes under standing authority; control ordinary/off; and request a bounded scrollable HTML timeline. Cognitive Continuity 0.3.0 owns the existing episode store, policy, correction and forgetting. Embedded MIND 0.4.0 revises the existing Cognitive Continuity Faculty; the 17-Core topology and governing persona remain unchanged. Legacy project views remain explicitly available.

Current retention and privacy govern historical views. Existing episodes are partial legacy coverage, not a transcript import. Evolved stores require runtime 0.3.0 or newer; turn capture off while retaining a compatible runtime for behavior rollback. Source, package checks, installation and observed host behavior remain separate evidence.

### Preserved earlier release notes

### Nova the Optimal AI Free release notes

#### 3.1.5 - current skills, distinct release identity

2026-09-12 retrieval maintenance, v3.1.5 — Retrieval Intelligence adds provenance-preserving image caption and local transcription ingestion, with the same explicit media-evidence boundaries as the standalone skill.

2026-09-09 local maintenance, v3.1.5 — Giles now preserves temporal, contextual, and relational meaning through knowledge compilation, with bounded maintenance and outcome-aware procedural reuse. Continuity compilation and Worldline retain relevant context and validity metadata; Commonplace returns declared time and supersession alongside statements. Existing owner stores and persistence formats remain in place.

Publishes the accepted instruction cleanup and updated component versions as a distinct release. Agentic Coding keeps ordinary closeout proportionate; Nova Operations carries existing exact-scope authority through setup and maintenance; TestForge loads metered-verification detail at its task trigger. Dependency identities, delivery instructions, packages, and checksums agree with this release. Included component versions are Agentic Coding adapter 0.1.1, Cognitive Continuity 0.2.5, Agent Swarm Orchestration 0.3.1, and TestForge 2.0.0. TestForge CLI consumers must accept its current output without the formerly emitted `plan_sha256` field.

Nova retains her governing persona, MIND 0.3.1, seventeen Faculty cores, and twenty-seven skill roots. No new persistence schema, automatic migration, service, or ordinary runtime requirement is introduced.

#### 3.1.4 - version-only reissue

Reissues the current 3.1.3 contents under a new version so the distribution update can be applied again. Only release identity, version references, packaging metadata, and their checksums change. Agent behavior, persona, capabilities, component versions, and runtime code remain unchanged.

#### 3.1.3 - pragmatic skepticism without the probability cosplay

This is the first versioned release of the completed Model Agnosticism architecture. MIND 0.3.1 remains Nova's edition-invariant cognitive substrate: ordinary work uses qualitative, proportionate skepticism, preserves plausible alternatives, distinguishes observation from interpretation, and reframes when the available models stop fitting. It creates no ambient proposition ledger, mandatory rival list, or decorative numerical overhead.

The optional stateless Trellis 1.1.0 calculator remains capability-mediated and gated to consequential sequential problems with defensible formal inputs. Its v2 evidence-update and assumption-stress lanes keep evidence, scenarios, structural zeros, underflow, provenance, fit, model weights, and authority boundaries explicit. Agent Striving remains 0.4.0, and Mission Capsule v2 continues to support sparse open pursuits without fabricated acceptance criteria while preserving real bounded completion conditions.

The new product identity brings source, packages, customer guidance, shelf sidecars, and release assets onto one forward version. It changes no Nova estate schema, performs no automatic migration, and adds no local-model, network, persistence, hook, daemon, or ordinary Python requirement.

#### 3.1.2 - rival models without doctrinal capture

The 2026-09-04 same-version completion repair makes the architecture explicit: MIND is Nova's edition-invariant cognitive substrate, not a separate product or persona, and Model Agnosticism is ambient qualitative discipline across every edition. Ordinary work does not acquire a proposition ledger or counterfeit precision. Unqualified impossibility is reserved for logical contradiction; constraint-bound impossibility names its constraints.

Trellis advances to engine 1.1.0 and v2 contracts as an optional stateless instrument callable by any capability that meets the formal gate. Evidence updates are separated from assumption stress tests; structured step semantics reject duplicate, future, and wrong-cadence observations; receipts disclose normalization and bind the numerical kernel actually used; duplicate predictive models cannot manufacture comparison weight; fit summaries, pairwise likelihood ratios, and weight interpretations expose what the math does and does not establish. Declared observation dependence remains a hard refusal rather than receiving an invented discount.

The v2 time contract accepts timezone-bearing RFC-3339 with optional one-to-six-digit fractional seconds. Historical-prefix filtering requires strictly increasing `known_at`; equal batch timestamps are explicitly retrospective. Finite-log underflow is no longer confusable with structural zero: posterior rows retain log probabilities plus separate underflow and structural-zero indices, while model weights expose `log_weight`, `weight_status`, and `linear_weights_complete`. A finite underflow is missing linear representation, not zero support.

Evidence interpretation now follows the explicit `evidence_gate`: passed becomes `conditional_evidence_update`, failed becomes `diagnostic_only`, and a stress test becomes `scenario_only`. Exact structured provenance is required for observation mapping, parameters, priors, and calibration; evidence use additionally requires non-stipulated, pre-sequence provenance and predeclared candidate-selection and stopping rules. Calibration fit is `declared_threshold_arithmetic`; its `calibration_target_digest` binds candidate identities and ordered kernels, observation and stopping contracts, and observation-count bounds, while calibration truth remains false. Every `comparison_unit_id` must be unique and identical ordered kernels are rejected, but general observational equivalence is explicitly unvalidated. Receipts likewise keep provenance truth, candidate-selection truth, stopping-rule truth, observation independence, semantic truth, claim confidence, authority, and persistence false rather than smuggling them out of successful arithmetic.

MIND remains 0.3.1. Historical 1.0.0 and 1.0.1 receipts retain their original support boundaries: engine 1.0.0 dependency-bearing or input-unrecoverable probability fields remain unsupported, while 1.0.1 first enforced dependence refusal and an honest unevaluated tail. Structural v1 receipt acceptance does not promote old evidence into the v2 contract.

Agent Striving advances to the canonical 0.4.0 fourteen-file tree at commit 5bccd0867bf9905b7775741c7344a4570974c917. Goal objectives become compact performance seeds rather than disguised requirements records, while changing state remains with its proper project or continuity owner. Nova Free remains twenty-seven native skill roots with seventeen nested MIND Faculty Cores.

Nova's integrated MIND runtime now carries the sparse mission-capsule v2 contract: open pursuits need no invented acceptance rubric, bounded tasks retain their real completion conditions, terminal state stays coherent, and published v1 capsules remain readable through deterministic migration rather than being silently reinterpreted.

#### 3.1.1 - current pursuit and project custody

Agent Striving advances to the complete canonical 0.3.3 tree. It now preserves authorized durable direction without hardening ordinary conversation into campaigns, keeps named-project state with Project Management, resumes from the live edge, adapts without evidence ceremony, and rests naturally.

Dennis Stratton Project Management remains the accepted 0.3.0 Nova-bound package and is re-bound to its canonical source commit plus the explicit Nova estate overlay. The public site now leads with Nova Free's actual promise: create a capable AI agent quickly, easily, and without cost, then put a highly competent generalist to work immediately.

Agent Swarm Orchestration advances to the exact canonical 0.3.0 tree: twenty-six files bound to commit 31ab913afb4981daf7b2aa1d70687e90118183fc, runtime fingerprint ec4fd5afdee16512cb1561639521844d07a11300975633447766e419bc8886ca, and the refreshed six-file rights and privacy packet. It adds adaptive organization design above the preserved Direct, Enlist, Assemble, Chain, and Recover execution kernel.

Release construction now raw-validates every local and central ZIP filename as strict UTF-8, requires the ZIP UTF-8 flag for non-ASCII names, checks exact staged inventory, and reads every member before accepting an archive. Nova Free's current filenames remain ASCII; this is preventive hardening against the invalid-filename defect observed in the larger edition.

#### 3.1.0 - current foundation alignment

Free Nova now shares Nova Emergent 1.0.4's current foundational layer while retaining the Free edition's smaller practical capability ecology. MIND advances to 0.3.0 and adds Strategic Intelligence as its seventeenth nested Faculty Core.

Commonplace 0.2.0 and Dennis Stratton Project Management 0.3.0 become native Free foundations. Nova Operations rebases onto 1.0.4 so optional estates can govern Continuity, projects, people, reminders, deliberate notes, and rebuildable Concordance through one registry-backed launcher. Ordinary work still requires no estate, local model, embeddings, vector database, hook, or daemon.

The edition exposes twenty-seven native skill roots. Every committed canonical source pin remains current. Agent Striving receives the maintained 2.2.2 discovery metadata. Agent Swarm Orchestration remains at released 0.2.3; uncommitted vNext work in its source repository is deliberately not represented as a released version.

This source and any locally built archives remain a qualification candidate until the current bytes complete their own verification and any separately authorized publication occurs. The accepted 3.0.0 release and its receipts remain immutable historical evidence.
#### 3.0.0 - local release candidate

Free Nova has been rebuilt around the current Nova and MIND architecture.

The old two-plugin topology is replaced by one nova-the-optimal-ai plugin and one visible Nova front door. MIND 0.2.0 is resident inside Nova; sixteen Faculty Cores remain nested references instead of sibling handles. The mandatory prompt-submit hook, Ollama embedding model, vector database, MIND Core daemon, reminder bundle, and local association bootstrap are retired from the default product.

The edition exposes exactly twenty-five native skill roots. It adds current Agentic Coding, paired TestForge 1.1.7 operator and reviewer roots, Cognitive Continuity 0.2.4, Agent Swarm Orchestration 0.2.3, Nova Operations, the Officecraft operator and reviewer, OMNARA, the job-application and interview pair, and selected practical capabilities. Nova remains the user-facing collaborator; named specialist personas supply backstage craft unless requested.

Persistent state is optional. Free Nova requires only NOVA_DATA_ROOT, NOVA_CONTINUITY_HOME, DUNBAR_STORE, and CORKBOARD_HOME when an estate is configured. It tolerates larger-edition selectors without claiming their services and refuses .codex fallback.

Free 3.0.0 applies the standard public-Augment split license, reconciles the earlier same-owner component labels, and attaches rights custody to every complete and standalone distribution shape. The included licenses permit redistribution of the authentic, unmodified product under their terms. Local construction and verification do not claim fresh-host discovery, model behavior, publication, a tag, a push, a GitHub release, a GitHub Actions run on a GitHub-hosted runner, or a customer outcome.

#### Prior release line

The last published Free 2.x release was 2.1.3. Its two-plugin, forty-one-handle, prompt-hook and local-embedding architecture is preserved in Git history and is not the Free 3.0.0 runtime.
