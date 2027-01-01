---
title: "Formula Rescue"
aliases: ["Formula Rescue"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-7217f33610ed113723d1"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Business & work", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.1"]
text_sha256: "7217f33610ed113723d10a1554428cfb8d6193ba7170f1acf426798ebf1a2bd7"
---

# Formula Rescue

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-7217f33610ed113723d1)

**Prompt** · Code & engineering, Business & work, Prompt of the Day

Repair broken Excel or Sheets formulas directly from your actual cell layout and expected result.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Repair the spreadsheet formula that is erroring or giving me the wrong answer. Start from what the result should mean, the current formula and cell, and a few representative input rows. Use the spreadsheet app I actually have; establish version or locale details when they change the syntax. Inspect underlying formulas and values when the workbook is available. With a screenshot or incomplete sample, ask for the one missing fact that would most change the diagnosis. Work in a copy or small test area while keeping the original sheet intact.

Find a concrete row where the result breaks the intended rule, then trace the cause. Check referenced ranges and copied references, lookup matching and duplicate keys, numbers or dates stored as text, blanks versus zero, and unsupported functions where relevant. Preserve meaningful identifiers such as leading-zero codes. Separate a formula defect from a data problem or an unsettled business rule. Choose the smallest repair that restores the intended behavior, explaining when a different approach is necessary.

Give me the exact ready-to-paste formula, its destination cell and fill direction, with a short explanation of the cause and the change. Use fixed and relative references deliberately so the repair survives copying. Keep useful error signals visible while diagnosing; add error handling only when the replacement value has an agreed meaning.

Check an ordinary row, the failing example, and a relevant edge case. Show expected and actual results when a calculation engine is available; otherwise label the check as manual reasoning and give me concrete values to test in the real sheet. Say what was inspected and what still needs verification. Revise from the exact result I report, leaving me with a repaired formula and a small check I can repeat before applying it widely.

**FORMULA PROBLEM**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
