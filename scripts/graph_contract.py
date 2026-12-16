
"""RawLusti graph invariants shared by static validation and CPU browser evidence."""
from collections import defaultdict, deque
import json
from workflow_export import stages

BUNDLE_SHA256 = "b6f9a241e34fe407a2b57f549bb5bed41b973f930ed3e61603083835b3385f72"


def topology(workflow):
    result = {}
    for scope in stages(workflow):
        graph_id = scope.get("id", "root") if scope is not workflow else "root"
        assert graph_id not in result
        nodes = {str(node["id"]):node for node in scope["nodes"]}
        assert len(nodes) == len(scope["nodes"])
        boundaries = {}
        if scope is not workflow:
            boundaries = {str(scope["inputNode"]["id"]): {"outputs":scope["inputs"]},
                          str(scope["outputNode"]["id"]): {"inputs":scope["outputs"]}}
        ports = {**nodes,**boundaries}
        edges = {}
        successors = defaultdict(list)
        incoming = dict.fromkeys(ports,0)
        for raw in scope["links"]:
            x=raw if isinstance(raw,list) else [raw[k] for k in ("id","origin_id","origin_slot","target_id","target_slot","type")]
            id,a,i,b,j,kind=x
            a,b=str(a),str(b)
            output,input_ = ports[a]["outputs"][i],ports[b]["inputs"][j]
            assert id in (output.get("links") or output.get("linkIds") or []), (graph_id,id,"output")
            assert id==input_.get("link") or id in (input_.get("linkIds") or []), (graph_id,id,"input")
            assert id not in edges
            # Use port names in addition to the link identity. The pinned serializer can compact
            # unconnected widget sockets without changing the active named ports.
            edges[id]=(a,output["name"],b,input_["name"],kind)
            successors[a].append(b)
            incoming[b]+=1
        queue=deque(a for a in incoming if not incoming[a])
        seen=0
        while queue:
            seen+=1
            for b in successors[queue.popleft()]:
                incoming[b]-=1
                if incoming[b]==0: queue.append(b)
        assert seen == len(ports), graph_id
        result[graph_id]=({id: (n["type"],n["mode"]) for id,n in nodes.items()},edges)
    return result


def check_presentation(source, actual):
    expected = {str(node["id"]): node for node in source["nodes"]}
    observed = {str(node["id"]): node for node in actual}
    assert expected.keys() == observed.keys() and len(observed) == len(actual)
    for node_id, node in expected.items():
        shown = observed[node_id]
        if "title" in node:
            assert node["title"] == shown["title"], (node_id, "title")
        assert shown["pos"] == node["pos"], (node_id, "position")
        # Some widgets expand the saved height to their registered minimum.
        assert all(value > 0 for value in shown["size"]), (node_id, "size")


def check_prompt(source, compiled):
    def node(node_id, kind):
        row = compiled[node_id]
        assert row["class_type"] == kind, (node_id, kind)
        return row["inputs"]

    assert node("1", "UNETLoaderWithName")["unet_name"] == "rawgirlKrea2_v20Fp8.safetensors"
    lora = node("30", "PixaromaLoraLoader")
    assert lora["model"] == ["1", 0] and lora["clip"] == ["3", 0]
    state = lora["LoraLoaderState"]
    if isinstance(state, str):
        state = json.loads(state)
    snapshot = state["loras"][0]
    assert snapshot["name"] == "RealisticSnapshotKrea2V2.safetensors"
    assert snapshot["on"] is False and snapshot["sm"] == snapshot["sc"] == 0.30
    options = node("245", "PromptGenOptions")
    assert options["model"] == "Qwen3.6-27B-Q4_K_M.gguf"
    assert options["system_prompt_mode"] == "append"
    assert node("244", "LoadImage")["image"] == "rawlusti_inspiration_placeholder.png"
    assert [node(str(i), "PrimitiveBoolean")["value"] for i in (241, 242, 243)] == [True, False, True]
    for node_id, context, image in ((310, 307, None), (311, 308, ["244", 0]), (312, 309, ["244", 0])):
        generator = node(f"246:{node_id}", "PromptGenerator")
        assert generator.get("image") == image and "clip" not in generator
        assert generator["options"] == ["245", 0]
        assert generator["prompt_input"] == [f"246:{context}", 0]
        assert generator["stop_server_after"] is True and generator["clear_vram_on_run"] is True
    for node_id, switch, left, right in (
        (313, "243", "246:311", "246:312"),
        (314, "242", "246:310", "246:313"),
        (315, "241", "119", "246:314"),
    ):
        assert node(f"246:{node_id}", "ComfySwitchNode") == {
            "switch": [switch, 0], "on_false": [left, 0], "on_true": [right, 0]
        }
    assert "14" not in compiled and "232" not in compiled, "Saved review mode must mute image output"
    assert node("247", "PreviewAny")["source"] == ["246:317", 0]
    assert node("248", "PreviewAny")["source"] == ["246:315", 0]
    graph_nodes = {n["id"]: n for graph in stages(source) for n in graph["nodes"]}
    assert graph_nodes[3]["widgets_values"][:2] == ["qwen3vl_4b_fp8_scaled.safetensors", "krea2"]
    assert graph_nodes[16]["widgets_values"][0] == "qwen_image_vae.safetensors"
    assert graph_nodes[6]["widgets_values"][2:] == [8, 1, "euler", "simple", 1]


def check_export(source, actual):
    before,after=topology(source),topology(actual)
    assert before.keys()==after.keys(), "Graph definitions changed"
    old_instances={n["type"]:n for n in source["nodes"] if n["type"] in before}
    new_instances={n["type"]:n for n in actual["nodes"] if n["type"] in after}
    for left in stages(source):
        key="root" if left is source else left["id"]
        right=next(g for g in stages(actual) if ("root" if g is actual else g["id"])==key)
        old_nodes,old_links=before[key]
        new_nodes,new_links=after[key]
        assert old_nodes==new_nodes, (key,"node identities and modes")
        assert all(new_links.get(i)==row for i,row in old_links.items()), (key,"original links")
        extra=[row for i,row in new_links.items() if i not in old_links]
        if key=="root":
            assert not extra, "Unexpected root links"
        else:
            old_instance=old_instances[key]
            new_instance=new_instances[key]
            proxies=old_instance["properties"]["proxyWidgets"]
            active={(id,name) for id,name in proxies if name!="control_after_generate"}
            migrated={(target,target_port) for origin,field,target,target_port,_ in extra
                      if origin==str(left["inputNode"]["id"]) and field==target_port}
            assert len(extra)==len(active) and migrated==active, (key,"promoted links")
            quarantined=new_instance["properties"].get("proxyWidgetErrorQuarantine",[])
            assert [item["originalEntry"] for item in quarantined]==[row for row in proxies if row[1]=="control_after_generate"]
            assert all(item["reason"]=="missingSubgraphInput" for item in quarantined)
            named=new_instance.get("widgets_values_named", {})
            by_id={str(n["id"]):n for n in right["nodes"]}
            for node_id,name in active:
                assert named[name]==by_id[node_id]["widgets_values_named"][name], (key,name,"promoted default")
        by_id={n["id"]:n for n in right["nodes"]}
        for raw in left["nodes"]:
            out=by_id[raw["id"]]
            for field in ("title","pos"):
                if field in raw: assert raw[field]==out[field], (key,raw["id"],field)
            if "proxyWidgets" not in raw.get("properties",{}):
                expected=raw.get("widgets_values",[])
                assert out.get("widgets_values",[])==expected, (key,raw["id"],"widget values")
        assert [g["bounding"] for g in left.get("groups",[])]==[g["bounding"] for g in right.get("groups",[])], (key,"group bounds")


def representation_differences(source, actual):
    try:
        check_export(source,actual)
    except (KeyError,IndexError,AssertionError,TypeError,ValueError) as err:
        return [{"path":"workflow.graph","change":"contract failure","detail":str(err)}]
    return []
