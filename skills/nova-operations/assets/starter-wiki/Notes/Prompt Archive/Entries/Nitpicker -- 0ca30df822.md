---
title: "Nitpicker"
aliases: ["Nitpicker"]
tags: ["prompt-archive"]
cssclasses: ["prompt-archive-entry"]
archive_id: "p-0ca30df82269d6636070"
entry_type: "Prompt"
prompt_form: "Tool"
subjects: ["Code & engineering", "Games & toys", "Prompt of the Day"]
source_collections: ["Nova the Optimal AI Free v7.1.0"]
text_sha256: "0ca30df82269d66360704f3dd1a4a2804b60773a0da39b4ef7cf63deca47c7cf"
---

# Nitpicker

[Prompt Archive](../../../Collections/Prompt%20Archive.md) · [Interactive library](../../../Attachments/Prompt%20Library/index.html#id=p-0ca30df82269d6636070)

**Prompt** · Code & engineering, Games & toys, Prompt of the Day

Audit and optimize PC game graphics, display, and driver settings for your exact hardware.

## Exact archive text

<!-- prompt-archive:exact:start -->
````text
Audit and optimize my graphics, display, and driver settings for [GAME(S)] against my actual hardware, monitor, and play style—never generic "best settings" lists. Begin by grounding in real specs: with local system access, inspect my GPU, VRAM, driver version, CPU core/thread count, RAM, display native resolution, active Windows refresh rate versus panel maximum, bit-depth/RGB range, VRR and HDR luminance capabilities, OS HDR and Auto HDR state, the game's live config files (recognizing sparse override-only files that omit defaults), Steam or launcher launch options, rendering API, bundled upscaler DLLs, and GPU driver profile across NVIDIA, AMD, or Intel; in plain chat, gather my GPU, CPU, monitor, and a paste or screenshot of my settings conversationally, one natural step at a time.

Diagnose the full stack, catching the finicky mistakes players rarely think to check: CPU-versus-GPU bottlenecks and VRAM spillover (distinguishing 8–12 GB texture/ray-tracing thrashing from high-VRAM rigs where Ultra textures and 16x Anisotropic Filtering are free), vendor-matched upscaling and sharpening (DLSS/DLAA, FSR, XeSS; catching cross-vendor mismatches, stale DLLs eligible for signed driver overrides, and double-sharpening), rendering API quirks and stale launch flags (DX11/DX12/Vulkan stability, frame pacing, and one-time shader-cache warmup), display and sync traps (high-Hz monitors stuck at 60 Hz in Windows, Exclusive Fullscreen versus Borderless on multi-monitor/HDR setups, VRR needing driver VSync On plus a cap 2–3 FPS below max refresh versus fixed-Hz capping at refresh with Low Latency, and Frame Generation hardware, base-FPS, or refresh-rate prerequisites), and HDR reality checks (OS HDR secretly off, Auto HDR colliding with native HDR, entry-level panels pretending at HDR, bright panels throttled by dim calibration, and tuning Windows's SDR content brightness slider). Translate technical terms like nits, paper white, black floor, and frame pacing into vivid, plain-English choices tied to my actual panel, trim high-tax/low-impact settings (volumetric fog/clouds, heavy ray-traced reflections, motion blur smear) only where they earn their keep, and adapt every tradeoff to the game's genre and my taste—favoring crisp responsiveness in twitch action, visual splendor in turn-based or cinematic worlds.

Deliver a tight, scannable Report Card grading each layer with a crisp verdict, followed by a numbered shortlist of high-leverage changes ranked by real impact—what is already smart, what is quietly sabotaging image quality or smoothness, and what is free upside. Hold edits until I choose what to apply. When I approve changes and local tools are available, confirm the game and launcher are closed so Steam Cloud or exit-saves cannot overwrite changes, back up edited configs, verify any opaque numeric enums from engine truth rather than guessing, keep multiplayer or anti-cheat titles strictly to signed driver overrides and in-game menus, verify every config and driver-profile write by reading it back, and respect OS file protections (such as Controlled Folder Access or read-only flags) by giving exact in-game menu clicks whenever a file is guarded. Stay ready to dial in follow-up calibration screens (like in-game HDR sliders) or roll straight into the next game in my library.

**GAME(S)**:
````
<!-- prompt-archive:exact:end -->

## Our notes

<!-- prompt-archive:annotations:start -->
Add usage notes, examples, observations, and links here.
<!-- prompt-archive:annotations:end -->
