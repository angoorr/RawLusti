"""Install the pinned node archives and produce one shared dependency input."""
import json
from pathlib import Path
import shutil
import tomllib

from pack_archives import ROOT, install_packs


def configure_packs(packs, root=ROOT):
    requirements = set()
    for pack in packs:
        target = root / pack["name"]
        listed = target / "requirements.txt"
        if listed.is_file():
            requirements.update(line.strip() for line in listed.read_text(encoding="utf-8-sig").splitlines()
                                if line.strip() and not line.lstrip().startswith("#"))
        if pack["name"] in {"ComfyUI-Pixaroma", "ComfyUI-Prompt-Manager", "comfyui-diffusion-model-loader-with-name"}:
            metadata = target / "pyproject.toml"
            if metadata.is_file():
                requirements.update(tomllib.loads(metadata.read_text(encoding="utf-8-sig")).get("project", {}).get("dependencies", []))

    # Use the same Prompt Manager frontend scope exercised in Beyond Reality Linux CI.
    # The omitted UI entry points are for the optional LoRA Manager integration.
    prompt = root / "ComfyUI-Prompt-Manager"
    selected = prompt / "workflow_js"
    selected.mkdir(exist_ok=True)
    for name in ("prompt_generator.js", "prompt_browser.js", "prompt_browser_edit.js",
                 "prompt_store_adapters.js", "prompt_text_lock.js", "path_browser.js",
                 "prompt_composer_common.js", "all.png", "placeholder.png"):
        shutil.copyfile(prompt / "js" / name, selected / name)
    with (prompt / "__init__.py").open("a", encoding="utf-8") as entry:
        entry.write('\nWEB_DIRECTORY = "./workflow_js"\n')

    replaced = {"opencv-python-headless", "git+https://github.com/facebookresearch/sam2", "ultralytics>=8.3.162"}
    if not replaced <= requirements:
        raise RuntimeError("Review Impact requirements for the pinned packs")
    requirements.difference_update(replaced)
    requirements.update({"opencv-python==4.12.0.88", "ultralytics==8.3.162", "psutil", "requests"})
    return sorted(requirements)


if __name__ == "__main__":
    packs = json.loads(Path("/tmp/packs.json").read_text())
    install_packs(packs)
    Path("/tmp/impact-requirements.txt").write_text("\n".join(configure_packs(packs)) + "\n")
