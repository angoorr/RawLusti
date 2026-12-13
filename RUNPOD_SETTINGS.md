
# Exact RunPod settings

| Setting | Value |
|---|---|
| Pod type | Secure Cloud GPU Pod |
| GPU | Start with one RTX 4090, 24 GB VRAM, CUDA 13.0-compatible host driver and at least 32 GB host RAM. Actual generation and repair memory are unmeasured. |
| Image | From the successful publish summary, ghcr.io/OWNER/rawlusti-social@sha256:… |
| Registry credentials | Set for private registry read access |
| Start command / override | Leave blank |
| Container disk | 70 GB |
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
| CHARACTER_LORA_URL | Leave blank to skip. Use an exact HTTPS /resolve/ file URL to enable a character. |
| CHARACTER_LORA_FILENAME / CHARACTER_LORA_SHA256 | Usually blank for HF. Supply the safe basename if needed and a trusted hash for non-HF sources. |
| MODEL_DOWNLOAD_WORKERS | Leave blank. Defaults to one per enabled file, seven base, eight with restricted LoRA or character, nine with both. |
| MODEL_STREAMS_PER_LARGE_FILE | Leave blank for automatic tiering. Integer 1–4 caps connections with at least two maintained above 400 MB. |
| MODEL_MAX_CONNECTIONS / MODEL_MAX_CONNECTIONS_PER_ORIGIN | Leave blank for 32 overall and up to eight per host. |
| MODEL_TRANSFER_TIMEOUT | Leave blank for the 3600-second installer recovery deadline. The cold-start performance target is 600 seconds. |

Disk estimate in decimal GB. Default models are 20.33 GB. Multipart assembly can temporarily add about 19.88 GB. Budget an estimated 13 GB for expanded software and 8 GB for output and cache. That is about 61.2 GB peak before reserve. Restricted LoRA adds 0.23 GB and a 457 MB character can add 0.91 GB including assembly. The 70 GB setting leaves about 7.6 GB reserve with both enabled.

Optional GitHub Actions settings. RAWLUSTI_BASELINE_IMAGE accepts an earlier immutable digest in the same GHCR repository. Set DOCKERHUB_IMAGE to owner/repository and store DOCKERHUB_USERNAME and DOCKERHUB_TOKEN as Actions secrets to mirror the exact published digest. These belong in GitHub Actions.

