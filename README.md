
# RawLusti Natural v1.1 RunPod

The source ZIP preserves the supplied workflow and local custom node byte for byte. The model manifest covers the native path and the saved face and hand correction loaders. The optional Qwen rewrite uses the same Qwen encoder already needed by the workflow. No separate prompt model or upscaler is installed.

## Build and deploy

1. Extract the ZIP into a private GitHub repository root. Include .github, .gitattributes and .dockerignore. Push the project and wait for the initial Linux validation.
2. Check the rawlusti-preflight artifact and the **Build and smoke-test validated runtime** step. The validation builds the runtime, launches an isolated CPU browser stage and blocks release if a mandatory check fails. The browser fixtures never enter production. If the runtime build fails before the browser starts, the Actions artifact still contains the plain Buildx log.
3. Manually run the workflow with publish_candidate checked. Copy the immutable GHCR image digest from the job summary. For a private image, supply RunPod a registry-pull credential.
4. Enter the settings in RUNPOD_SETTINGS.md. Open ports 8188 and 8888. Click the blue ComfyUI link, then open Original. Wait for TEMPLATE READY before queueing. The first GPU test should use the saved default path. Test the optional face, hand and prompt routes individually on the intended GPU.

## Asset and dependency ledger

All destinations are relative to /opt/ComfyUI/models. Exact byte totals, SHA-256, sources and fallbacks are in manifest/assets.lock.json.

| Saved node or use | Destination | Bytes | Identity evidence |
|---|---|---:|---|
| 1 UNETLoader | diffusion_models/rawgirlKrea2_v20Fp8.safetensors | 12,820,334,764 | Civitai version 3338923, file 3286313 and matching commit-pinned HF mirror. The local basename matches the graph. |
| 3 CLIPLoader, native conditioning and optional rewrite | text_encoders/qwen3vl_4b_fp8_scaled.safetensors | 5,242,467,968 | Civitai file 2977940 and byte-identical official Comfy-Org release. |
| 16 VAELoader | vae/qwen_image_vae.safetensors | 253,806,246 | Civitai file 1985231 and byte-identical Comfy-Org release. |
| 30 Power LoRA Loader, saved OFF | loras/RealisticSnapshotKrea2V2.safetensors | 1,562,410,304 | Civitai file 3260432 and byte-identical pinned HF fallback. |
| 30 manually selectable, token-gated | loras/RawGirlSpicyV4[Restricted].safetensors | 228,587,728 | Civitai file 3323804, requires authorized access to this exact file. |
| Face correction 162 | ultralytics/bbox/face_yolov8m.pt | 52,026,019 | Pinned Bingsu/adetailer LFS SHA-256 and range response. Select bbox/face_yolov8m.pt. |
| Hand correction 173 | ultralytics/bbox/hand_yolov8s.pt | 22,507,643 | Pinned Bingsu/adetailer LFS SHA-256 and range response. Select bbox/hand_yolov8s.pt. |
| Face and hand 163 and 174 | sams/sam_vit_b_01ec64.pth | 375,042,383 | Meta's official bytes were downloaded and hashed. A pinned HF mirror has the same SHA-256. |

The graph inventory covers 15 root nodes and four subgraphs. The pinned registry archives are rgthree-comfy 1.0.2605082257, Impact Pack 8.28.3 and Impact Subpack 1.3.5. The graph records Impact 8.28.1 on SAMLoader and 8.28.3 on FaceDetailer. One compatible pack supplies both classes. The bundled LustiNatural pack supplies the resolution preset, prompt fallback and social exporter.

Build the three packs into the image. Install their combined requirements under the torch constraints, including pinned Ultralytics and SAM2. Use one OpenCV provider. Ultralytics requires opencv-python, which provides the cv2 API both Impact packs use. The build checks the provider and exercises a small cv2 operation. SAM2's optional CUDA extension is disabled. The selected SAM weight is SAM1. The packs' standalone installers are deliberately omitted because they download weights independently of this package's range and integrity checks.

## Startup and performance

Both services and all enabled weights start together. The checkpoint uses four byte ranges, the encoder and saved style LoRA use three each, and the VAE uses three. The watchdog renews a slow or stalled range at the next unwritten byte after a sustained 25-second window below 2 MB/s, and attempts an identity-matched mirror when available. It verifies weights before atomically moving them into loader folders. Model transfer and assembly progress appear in Container logs. Registry pulls and extraction appear in System logs.

The package uses the four-way runtime layer partition and gzip level 9 without force-recompressing inherited blobs. An optional Docker Hub registry mirror is configured in GitHub Actions. Actual RunPod layer concurrency is host-controlled.

The 600-second cold start is a target. With three minutes for scheduling and image startup and one minute for finalization and external checks, the six-minute transfer window needs roughly 57 MB/s of aggregate model throughput for the default 20.33 GB. A slow single asset can dominate despite high aggregate rates. Compare real timestamps before making a timing claim.

