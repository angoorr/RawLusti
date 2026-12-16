
import hashlib
import json
from graph_contract import stages, topology
from pathlib import Path

root = Path(__file__).resolve().parents[1]
def read(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result
    return json.loads((root/path).read_bytes(), object_pairs_hook=unique)

source = (root/"workflows/Original.json").read_bytes()
doc = read("workflows/Original.json")
audit = read("manifest/graph-audit.json")
assert hashlib.sha256(source).hexdigest() == audit["sha256"]
assert hashlib.sha256((root/"custom_nodes/ComfyUI-LustiNatural/__init__.py").read_bytes()).hexdigest() == audit["custom_source_sha256"]
assert len(doc["nodes"]) == audit["root_nodes"]
assert len(doc["definitions"]["subgraphs"]) == audit["subgraphs"]
for name, digest in audit["input_sha256"].items():
    assert hashlib.sha256((root/"input"/name).read_bytes()).hexdigest() == digest
inventory = [(g.get("name","root"),n["id"],n["type"]) for g in stages(doc) for n in g["nodes"]]
assert set(inventory) == {(n["graph"],n["id"],n["type"]) for n in read("manifest/nodes.json")}
assert len(inventory) == audit["total_nodes"] == len(set(inventory))
assert sum(len(g["links"]) for g in stages(doc)) == audit["links"]
topology(doc)
all_nodes = {n["id"]:n for g in stages(doc) for n in g["nodes"]}
assets=read("manifest/assets.lock.json")
assert len(assets)==len({a["destination"] for a in assets})==10
for a in assets:
    name = Path(a["destination"])
    assert not name.is_absolute() and ".." not in name.parts and a["bytes"]>0 and len(a["sha256"])==64
    for id in a["nodes"]:
        row=all_nodes[id]["widgets_values"]
        if a["id"] == "snapshot_v2":
            lora = next(entry for entry in row[0]["loras"] if entry["name"] == name.name)
            assert lora["on"] is False and lora["sm"] == lora["sc"] == 0.30
        elif a["id"] == "prompt_projector":
            assert all_nodes[id]["type"] == "PromptGenerator"
            assert any(port["name"]=="image" and port["link"] is not None for port in all_nodes[id]["inputs"])
        elif a["required"]:
            expected="/".join(name.parts[1:]) if a["id"].endswith("_detector") else name.name
            assert row[0] == expected, (id, expected)
assert "workflows/Original.json -text" in (root/".gitattributes").read_text()
assert all_nodes[244]["widgets_values"][0] in audit["input_sha256"]
assert all(all_nodes[id]["widgets_values"][6:8] == [True, True] for id in (310,311,312))
print(f"Verified workflow bytes, {audit['total_nodes']} nodes, {audit['links']} links, input image and {len(assets)} asset bindings.")

