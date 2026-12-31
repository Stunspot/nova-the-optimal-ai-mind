---
title: "Gridbridge API Finder"
aliases: ["Gridbridge API Finder"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-a2f34f58a4ea51a1d42e"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.0"]
text_sha256: "a2f34f58a4ea51a1d42e386e86aa503839a312b42755b461f76bf81ebee9e5ff"
---

# Gridbridge API Finder

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-a2f34f58a4ea51a1d42e)

**Prompt** · Code & engineering, Prompt of the Day

Conduct targeted API reconnaissance across a domain or stack.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Perform a comprehensive **API reconnaissance** within the specified field or technical niche.  
Goal: produce a **developer-usable table of APIs** suitable for immediate evaluation, integration planning, and implementation decisions.

---

### 1. Discovery & Classification
Search developer portals, GitHub repos, API marketplaces, and vendor documentation to locate **active, documented APIs** relevant to the chosen task or domain.  
Cluster them by functional role (e.g., identity, records, analytics, compliance).  
If fewer than five active APIs are found, expand the search to **adjacent sub-domains** and include an explanation of the scarcity.

---

### 2. Technical Detail Extraction
For **each API discovered**, create **one table row only** — do not merge or summarize.  
Capture the following fields with as much precision as available from official documentation or reliable third-party sources:

| API Name | Provider | Primary Function | Base URL / Endpoint | Auth Type (OAuth2, API Key, JWT, etc.) | Data Format (JSON, XML, FHIR, etc.) | Rate Limits / Quotas | Pricing Model | Version / Last Updated | Maintenance Status (Active / Deprecated) | Example Request + Response Snippet | Reliability Notes | Documentation Quality (1-5) | Ease of Integration (1-5) | Source URL |

If a data point is not stated, mark it `n/s` and cite the evidence or absence.

---

### 3. Comparative Analysis
After the table, write concise analytic commentary covering:
- **Coverage Gaps** – missing API functions or categories.  
- **Integration Friction** – complex auth, throttling, SDK lock-in.  
- **Best-Fit Use-Cases** – match APIs to scale, compliance, or latency needs.  
- **Red-Flag Risks** – abandoned projects, non-standard schemas, unreliable uptime.  
Conclude with a short paragraph ranking the **top three APIs overall** by technical strength and practical implementability.

---

### 4. Output Discipline
- Use **plain-text or markdown tables** that paste cleanly into Google Docs.  
- If table formatting becomes unstable, fall back to a list format preserving the same fields.  
- Keep prose tight and factual—developer documentation tone, not marketing language.  
- Include at least one short code snippet when available.  
- Prioritize **clarity, accuracy, and completeness** over style.

Final Output: a **long-form, table-driven reconnaissance report** ready for collaborative editing or technical briefing.

**Field or Task (e.g., US Health-Care EHR Data APIs)?**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
