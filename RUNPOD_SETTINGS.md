
# Exact RunPod settings

| Setting | Value |
|---|---|
| Pod type | Secure Cloud GPU Pod |
| GPU | Prefer one RTX 5090 (32 GB VRAM) with a CUDA 13.0-compatible host driver and at least 64 GB host RAM for the 27B vision route. A 4090 (24 GB) has tighter headroom. Exact memory and timing are unmeasured. |
| Image | From the successful publish summary, ghcr.io/OWNER/rawlusti-social@sha256:… |
| Registry credentials | Set for private registry read access |
| Start command / override | Leave blank |
| Container disk | 110 GB |
| Volume disk / network volume | 0 GB / none |
| HTTP services | 8188 ComfyUI, 8888 JupyterLab |
| TCP, UDP, SSH | Leave blank or off |

| Environment variable | Value |
|---|---|
| JUPYTER_PASSWORD | Required. Bind a RunPod secret used as the Jupyter token. |
| COMFYUI_PASSWORD | Required in protected mode. Separate URL-safe 32–64 character secret. Sign in as admin. |
| COMFYUI_PUBLIC | Leave blank for protected mode. Set 1 for the blue-link passwordless ComfyUI experience. Anyone with the proxy URL can access the editor and API. |
| CIVITAI_TOKEN | Optional secret. Prefers Civitai for token-gated fixed sources, with matching HF fallbacks. Also enables RawGirl Spicy, so grant access to file 3323804. Leave blank to skip that restricted file. |
| HF_TOKEN | Leave blank for public assets. Bind a private-repository read secret if using a private HF character. |
| CHARACTER_LORA_URL | Leave blank to skip. Use an exact HTTPS /resolve/ file URL to enable a character. Select the installed file under character/ in Pixaroma’s LoRA loader. |
| CHARACTER_LORA_FILENAME / CHARACTER_LORA_SHA256 | Usually blank for HF. Supply the safe basename if needed and a trusted hash for non-HF sources. |
| MODEL_DOWNLOAD_WORKERS | Leave blank. Defaults to one per enabled file, nine base, ten with restricted LoRA or character, eleven with both. |
| MODEL_STREAMS_PER_LARGE_FILE | Leave blank for automatic tiering. Integer 1–4 caps connections with at least two maintained above 400 MB. |
| MODEL_MAX_CONNECTIONS / MODEL_MAX_CONNECTIONS_PER_ORIGIN | Leave blank for 32 overall and up to eight per host. |
| MODEL_TRANSFER_TIMEOUT | Leave blank for the 3600-second installer recovery deadline. The cold-start performance target is 600 seconds. |

Disk estimate in decimal GB. Default raw weights are 40.66 GB. Multipart assembly can temporarily add about 39.96 GB. Allow roughly 16 GB for expanded software and 8 GB for workspace output and cache. Estimated peak is 104.62 GB before the optional assets, 105.53 GB with a 457 MB character, or 105.76 GB with the restricted LoRA as well. Allocate 110 GB. Actual image expansion and disk throughput remain to be measured on the chosen host.

Optional GitHub Actions settings. RAWLUSTI_BASELINE_IMAGE accepts an earlier immutable digest in the same GHCR repository. Set DOCKERHUB_IMAGE to owner/repository and store DOCKERHUB_USERNAME and DOCKERHUB_TOKEN as Actions secrets to mirror the exact published digest. These belong in GitHub Actions.

