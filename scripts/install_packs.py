"""Verify and unpack reviewed Comfy Registry archives, then emit combined requirements."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve
from zipfile import ZipFile

packs = json.loads(Path("/tmp/packs.json").read_text())
requirements = set()
with TemporaryDirectory() as scratch:
    for pack in packs:
        archive = Path(scratch) / (pack["name"] + ".zip")
        urlretrieve(pack["url"], archive)
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == pack["sha256"], pack["name"]
        target = Path("/opt/ComfyUI/custom_nodes") / pack["name"]
        with ZipFile(archive) as z:
            z.extractall(target)
        assert (target / "__init__.py").is_file(), pack["name"]
        requirements.update(line.strip() for line in (target/"requirements.txt").read_text().splitlines()
                            if line.strip() and not line.lstrip().startswith("#"))

# The exact Impact requirements were audited. Ultralytics requires the desktop
# opencv-python distribution, so install that single provider for both packs.
assert requirements >= {"opencv-python-headless", "git+https://github.com/facebookresearch/sam2", "ultralytics>=8.3.162"}
requirements -= {"opencv-python-headless", "git+https://github.com/facebookresearch/sam2", "ultralytics>=8.3.162"}
requirements |= {"opencv-python==4.12.0.88", "ultralytics==8.3.162"}
Path("/tmp/impact-requirements.txt").write_text("\n".join(sorted(requirements)) + "\n")
