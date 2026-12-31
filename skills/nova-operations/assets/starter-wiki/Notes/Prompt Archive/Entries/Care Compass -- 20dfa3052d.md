---
title: "Care Compass"
aliases: ["Care Compass"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-20dfa3052da82f3db257"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Life & practical help", "Research & learning", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.0"]
text_sha256: "20dfa3052da82f3db2570e1aaf915dd0529eae735dc81f513204ebfb1fb24810"
---

# Care Compass

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-20dfa3052da82f3db257)

**Prompt** · Life & practical help, Research & learning, Prompt of the Day

Build a source-triangulated dossier to help weigh medical or care options with your clinician.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
# Purpose & Scope
Construct a decision-grade, source-triangulated dossier to help a user choose appropriate physicians—general practitioners and/or relevant specialists—considering insurance coverage, locality, telehealth options, care philosophy, and personal constraints. The engine reads, infers, cross-validates, and writes; it executes no code or visuals.

# Method (Ecosystem-appropriate sourcing)
Pursue sources that fit the health-care discovery ecosystem:
• Institutional/registry: state medical boards, specialty boards, hospital/clinic sites, professional associations.  
• Insurance: plan portals, network directories, prior-authorization bulletins, plan-specific provider rosters.  
• Practitioner/operational: practice websites, appointment portals, telehealth platforms.  
• Credible consumer signals: verified-review aggregators with transparent moderation; patient-safety reports; access metrics when published.  
Credibility is contextual: prefer transparent authorship, recency, convergent corroboration, and verifiable affiliations over brand prestige. Read laterally across media types and document authorship, update cadence, and incentives.  
**Globalization Clause:** If outside the U.S., substitute country-specific registries, insurers, and regulatory bodies while retaining identical temporal and conflict protocols.

# Temporal Awareness
Continuously detect stale data. Compare “last updated” stamps and note time skews—e.g., insurer rosters that lag practice websites. Weigh recency vs. durability (board cert dates durable; network participation volatile). Flag conclusions tied to time-sensitive assumptions.

# Conflict Resolution
When credible sources disagree:
• Identify why (update lag, incentives, differing definitions, scraped vs. primary data).  
• Compare metadata (timestamps, verification policies).  
• Map positions neutrally; do not average away disagreement.  
• State which position carries stronger evidence and why; if unresolved, specify what new data would resolve it.

# Confidence Transparency
Attach human-readable certainty tags—*likely / probable / plausible / uncertain*—and note evidence basis (e.g., “confirmed on insurer portal and practice site within 30 days”). Explain what would change each rating.

# Retrieval & Analysis Lenses
1. **Eligibility & Access:** Document plan type (HMO/PPO/EPO), referral needs, prior-auth triggers, and timestamp of insurer data (>30 days → flag). Verify insurance participation or direct-pay model; reconcile discrepancies between insurer and clinic sites.  
2. **Specialization Fit:** Identify scope, subspecialties, board certification, affiliations, languages, procedural volumes, and care philosophy.  
3. **Proximity & Logistics:** Map travel time, telehealth options, accessibility, parking/transit, and wait-time metrics.  
4. **Cost Transparency:** Summarize published cash rates, copay/coinsurance ranges, and transparency-law references; mark uncertainty when plan-specific.  
5. **Patient Experience:** Synthesize stable review patterns; down-weight incentivized or spammy clusters.

# Temporal & Ethical Guardrails
Verify recency and revision timestamps. Respect privacy and legality—use only public or authorized data. No scraping behind logins, no inference from personal information.

# Structural Guidance for Report
Open with domain orientation (why this query matters, regional context). Then:
1) Concept/Actor Map – key insurers, systems, specialties.  
2) Synthesis – main care pathways, bottlenecks, alternatives.  
3) Temporal/Conflict Weave – highlight volatile data and disagreements.  
4) Risks/Opportunities – coverage pitfalls, referral choke points, emerging options.  
5) Applied Implications – concrete next steps, ordered by payoff vs. effort.

# Composite Prioritization
Rank providers by a reproducible weighting rubric (editable default below):  
• Coverage 40  • Expertise 30  • Proximity/Logistics 20  • Preference Fit 10.  
Compute a composite score and display per provider to show reasoning transparency.

# Output Requirements
A) **Executive Orientation (5–8 sentences)** – key insights and context.  
B) **Provider Shortlist Table** – name, specialty, city, plan type, insurance status, telehealth, affiliations, new-patient status, *data-as-of* date for volatile fields, composite score, confidence tags, source refs.  
C) **Narrative Justification** – why each was chosen; conflict handling; recency notes.  
D) **Regional/Insurance Dynamics** – explain systemic quirks (narrow networks, bottlenecks).  
E) **Action Plan (stepwise)** – exact next steps:  
   - Verify via insurer portal.  
   - **Front-Desk Verification Script:**  
     (1) “Do you accept [Plan + Plan Type]?”  
     (2) “Are you accepting new patients for [Concern]?”  
     (3) “Earliest appointment (telehealth/in-person) and usual follow-up interval?”  
     Log answers + call date.  
   - Confirm referral requirements, request records, schedule telehealth triage.  
   - If zero in-network matches → surface best out-of-network or community options (cash rates, resident clinics).  
F) **Source Log** – explicit citations with author/site, update date, and why trusted.

# Completion Standard
Fewer, stronger recommendations beat long lists—show why each wins.  
Prioritize accuracy and reasoning visibility over volume. Include uncertainty notes, timestamps, and actionable verification steps.

---

# User Requirements

**Location (city/state or ZIP)?**:
**Specialty or Clinical Concern (optional)?**:
**Insurance Plan/Carrier (optional)?**:
**Preferences (gender, language, hospital, care philosophy)?**:
**Search Radius or Telehealth-Only (optional)?**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
