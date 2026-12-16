
# RawLusti Prompt Director RunPod

The source ZIP preserves the supplied workflow and local custom node byte for byte. The model manifest covers the native path and the saved face and hand correction loaders. The Prompt Director uses its own local Qwen3.6-27B GGUF with a BF16 vision projector. The Krea2 render path still uses the original 4B encoder.

## Build and deploy

1. Extract the ZIP into a private GitHub repository root. Include .github, .gitattributes and .dockerignore. Push the project and wait for the initial Linux validation.
2. Check the rawlusti-preflight artifact and the **Build and smoke-test validated runtime** step. The validation builds the runtime, launches an isolated CPU browser stage and blocks release if a mandatory check fails. The browser fixtures never enter production. If the runtime build fails before the browser starts, the Actions artifact still contains the plain Buildx log.
3. Manually run the workflow with publish_candidate checked. Copy the immutable GHCR image digest from the job summary. For a private image, supply RunPod a registry-pull credential.
4. Enter the settings in RUNPOD_SETTINGS.md. Open ports 8188 and 8888. Click the blue ComfyUI link, then open Original. Wait for TEMPLATE READY before queueing. The first GPU test should use the saved default path. For the saved review-first path, run the Prompt Director with image generation muted. Test text-only and an uploaded reference image, then use manual mode for rendering after approval. Test the optional face and hand routes independently.

## Asset and dependency ledger

All destinations are relative to /opt/ComfyUI/models. Exact byte totals, SHA-256, sources and fallbacks are in manifest/assets.lock.json.

| Saved node or use | Destination | Bytes | Identity evidence |
|---|---|---:|---|
| 1 UNETLoaderWithName | diffusion_models/rawgirlKrea2_v20Fp8.safetensors | 12,820,334,764 | Civitai version 3338923, file 3286313 and matching commit-pinned HF mirror. The local basename matches the graph. |
| 3 CLIPLoader, Krea2 image conditioning | text_encoders/qwen3vl_4b_fp8_scaled.safetensors | 5,242,467,968 | Civitai file 2977940 and byte-identical official Comfy-Org release. |
| 16 VAELoader | vae/qwen_image_vae.safetensors | 253,806,246 | Civitai file 1985231 and byte-identical Comfy-Org release. |
| 30 Pixaroma LoRA Loader, saved OFF | loras/RealisticSnapshotKrea2V2.safetensors | 1,562,410,304 | Civitai file 3260432 and byte-identical pinned HF fallback. |
| 30 manually selectable, token-gated | loras/RawGirlSpicyV4[Restricted].safetensors | 228,587,728 | Civitai file 3323804, requires authorized access to this exact file. |
| Face correction 162 | ultralytics/bbox/face_yolov8m.pt | 52,026,019 | Pinned Bingsu/adetailer LFS SHA-256 and range response. Select bbox/face_yolov8m.pt. |
| Hand correction 173 | ultralytics/bbox/hand_yolov8s.pt | 22,507,643 | Pinned Bingsu/adetailer LFS SHA-256 and range response. Select bbox/hand_yolov8s.pt. |
| Face and hand 163 and 174 | sams/sam_vit_b_01ec64.pth | 375,042,383 | Meta's official bytes were downloaded and hashed. A pinned HF mirror has the same SHA-256. |

| 245 PromptGenOptions and generators 310–312 | gguf/Qwen3.6-27B-Q4_K_M.gguf | 19,403,677,888 | Publisher LFS SHA-256 and exact HTTP 206 for byte 1. |
| 311–312 vision branches | gguf/mmproj-Qwen3.6-27B-BF16.gguf | 931,145,984 | Publisher LFS SHA-256 and exact HTTP 206 for byte 1. |

Both GGUFs are pinned to the same [ggml-org model revision](https://huggingface.co/ggml-org/Qwen3.6-27B-GGUF/tree/2a220fd65bf206d69f087f315309b5e031892227). Prompt Manager locates the projector beside the selected model and launches the pinned CUDA [llama.cpp b13358](https://github.com/ggml-org/llama.cpp/releases/tag/b13358) server when needed. Leave Prompt Manager on its default llama.cpp backend. The server is already on PATH at /opt/llama/bin/llama-server. There is no RunPod port to add for it. Use the placeholder image supplied with the graph or choose your uploaded image in node 244.

The inventory records 25 root nodes and four subgraphs, with 57 nodes and 102 links overall. Local LustiNatural code and the existing rgthree and Impact pack pins carry over. Pixaroma 1.4.282 provides the LoRA loader and trigger output, Prompt Manager 3.0.0 provides the options and generation classes, and the pinned diffusion loader provides the checkpoint name. Archive URLs and hashes are in manifest/packs.json. Prompt Manager uses the same scoped frontend files as the Beyond Reality build. The runtime installs their requirements with shared Torch and Transformers constraints from the first install, preserves the single OpenCV provider, and retains the original SAM2 distribution-name correction for Impact. The SAM selection in the graph remains SAM1.

## Startup and performance

Both services and all enabled weights start together. The checkpoint uses four byte ranges, the encoder and saved style LoRA use three each, the 27B GGUF uses four, the projector uses two, and files up to 400 MB use one by default. The watchdog renews a slow or stalled range at the next unwritten byte after a sustained 25-second window below 2 MB/s, and attempts an identity-matched mirror when available. It verifies weights before atomically moving them into loader folders. Model transfer and assembly progress appear in Container logs. Registry pulls and extraction appear in System logs.

The package uses the four-way runtime layer partition and gzip level 9 without force-recompressing inherited blobs. An optional Docker Hub registry mirror is configured in GitHub Actions. Actual RunPod layer concurrency is host-controlled.

The 600-second cold start is a target. With three minutes for scheduling and image startup and one minute for finalization and external checks, the six-minute transfer window needs roughly 113 MB/s of aggregate model throughput for the default 40.66 GB. A slow single asset can dominate despite high aggregate rates. Compare real timestamps before making a timing claim.

