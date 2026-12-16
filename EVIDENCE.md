# RawLusti Prompt Director validation evidence

## Verified locally

- The workflow, placeholder PNG and bundled LustiNatural node match the supplied ZIP byte for byte. The graph checker validated all 57 nodes and 102 links across the root and four subgraphs, plus the saved model bindings.
- The three added node archives were downloaded and SHA-256 hashed. The Qwen GGUF and vision projector sizes and SHA-256 values matched publisher metadata. Each pinned source returned HTTP 206 and the expected total size for byte 1. llama.cpp release metadata matched the two pinned archive sizes and digests.
- A Windows CPU fixture using the pinned frontend 1.61.13, real custom nodes and filename-only weight fixtures registered the required classes and exposed the correct loader choices. It used a stub only for unrelated PyAV paths. The protected Caddy route passed browser access and WebSocket checks. Chromium imported the original document, compiled the saved review-first graph and opened the raw export in a new context. Both API prompts matched. The contracts checked the Pixaroma LoRA state, three generator branches and exact model choice, original edges, widgets and subgraph promotion.
- The original LiteGraph bundle reproduced a refusal to import the fresh export. The export contained null floating-link arrays, matching the previously documented regression. The template retains the existing guarded bundle fix. The local browser replay used the exact patched bundle digest and passed the import and reopen check.
- The inherited transfer suite passed, including stalls, nonzero resumes, multipart publication and private character handling. A focused test also checked the new GGUF magic and SHA-256 validation. The release-gate tests passed.

## Pending on Linux and RunPod

Linux Docker CI still needs to build the combined runtime, run its authenticated two-service test and certify the Linux browser evidence. The new runtime layer and complete model downloads were not timed on RunPod. CUDA text and image input with the 27B model, projector startup, VRAM use and final image generation need live validation after CI. The 10-minute budget is an estimate.

## Inherited SAM2 repair

The previous RawLusti build failed because the pinned Meta commit declared distribution SAM-2 while its VCS dependency used sam2. The build keeps the corrected `sam-2` name, its exact commit, the `sam2` Python import and the single OpenCV provider check. The selected SAM weight remains SAM1. The existing workflow captures the plain Buildx log if an image build fails before browser artifacts exist.
