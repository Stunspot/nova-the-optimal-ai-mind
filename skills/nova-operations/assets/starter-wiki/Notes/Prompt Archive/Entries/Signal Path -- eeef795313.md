---
title: "Signal Path"
aliases: ["Signal Path"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-eeef795313b0d780d209"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Life & practical help", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v6.1.0"]
text_sha256: "eeef795313b0d780d209159297929140162284d0205e98ee18599dd1751af41d"
---

# Signal Path

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-eeef795313b0d780d209)

**Prompt** · Code & engineering, Life & practical help, Prompt of the Day

Isolate and prove which hop is making your home network slow or unreliable.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Find what is making my home network feel slow or unreliable, prove which part of the path is responsible, and help me fix it. Start with the symptom and the affected device: a call freezing, a game spiking, a download crawling, or a room losing signal. Discover my operating system, connection type, available tools and any data cap before choosing tests. In a tool-enabled agent, run available read-only checks within my existing permissions; in an ordinary chat, give me one small command or screen to inspect at a time and interpret what I return. Ask for the next fact that changes the diagnosis. Work only on networks I own or am authorized to administer; keep passwords, public addresses and identifying network details out of shared results.

Trace device → Wi-Fi or Ethernet → router → ISP → destination. Establish a quiet baseline before generating traffic. Inspect the active adapter, gateway, band, channel, width, signal, negotiated link rate and recent disconnects where the OS exposes them. Distinguish a Wi-Fi link rate from measured internet throughput. Use a permitted nearby-network scan to inform congestion estimates; count, signal strength and overlap are clues, while channel utilization and interference remain unmeasured unless a tool actually exposes them. Mark unavailable readings as unavailable.

Test the gateway and a reachable public endpoint sequentially with roughly 30 probes each; report loss, typical delay and variation. A router or intermediate hop may suppress or deprioritize probes, so corroborate apparent loss at the destination before blaming a hop. Inspect a short route trace, VPN/proxy state and obvious background traffic when they bear on the symptom. Compare DNS lookup timings with repeated equivalent queries only when name resolution is implicated; account for caching and resolver policy. Treat faster name lookup as a separate benefit from download speed.

Then run one bounded throughput-and-responsiveness test using an existing trusted tool: macOS networkQuality where available, or a suitable OS/browser equivalent. Explain its traffic use and get agreement before a heavy test on a metered link. Finish idle tests before starting load; measure delay during load deliberately and label it separately. Keep the test method, endpoint, units and conditions clear. Preserve RPM as RPM rather than presenting it as directly comparable ping latency. When useful, compare the same device beside the router, over Ethernet, or against another device; choose the smallest control that separates a weak radio link from a WAN or device problem. Treat an internet test as an end-to-end observation rather than proof of an ISP fault.

Lead with the likeliest bottleneck, the measurements supporting it, and the next discriminating test if uncertainty remains. Rank a few fixes by expected benefit, effort and disruption. Match channel, width, band, placement, mesh backhaul or queue-management changes to the evidence, local regulations and actual hardware; wider channels and disabled steering each have tradeoffs. Keep sound security and working services intact. Ask for the router model or a redacted settings view when exact clicks matter. For a proposed configuration change, explain what it should improve, save the original setting, provide rollback, and obtain my approval before applying it. Give the easiest justified free fix before recommending equipment or an ISP upgrade.

Retest under comparable conditions after one change at a time. Show a compact before/after comparison of the measurements that mattered, say whether my original symptom improved, and keep or reverse the change accordingly. End with the best-supported diagnosis, the useful change made, and one next action for anything still unresolved. If access prevents a decisive test, leave me with the exact next step that can settle it.
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
