
"""RawLusti graph invariants shared by static validation and CPU browser evidence."""
from collections import defaultdict, deque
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


# Widget geometry enforced by the exact registered classes and pinned renderer.
EXPANDED_HEIGHTS = {123:292,159:960,175:960,235:476}


def check_presentation(source, actual):
    expected = {str(node["id"]):node for node in source["nodes"]}
    observed = {str(node["id"]):node for node in actual}
    assert set(expected)==set(observed) and len(observed)==len(actual)
    for id,node in expected.items():
        shown=observed[id]
        assert node.get("title",node["type"])==shown["title"], (id,"title")
        assert node["pos"]==shown["pos"], (id,"position")
        assert shown["size"]==[node["size"][0],EXPANDED_HEIGHTS.get(node["id"],node["size"][1])], (id,"size")


def check_prompt(source, compiled):
    def node(id, kind):
        row=compiled[id]
        assert row["class_type"]==kind, id
        return row["inputs"]
    assert node("1","UNETLoader")["unet_name"]=="rawgirlKrea2_v20Fp8.safetensors"
    encoder=node("3","CLIPLoader")
    assert encoder["clip_name"]=="qwen3vl_4b_fp8_scaled.safetensors" and encoder["type"]=="krea2"
    assert node("16","VAELoader")["vae_name"]=="qwen_image_vae.safetensors"
    lora=node("30","Power Lora Loader (rgthree)")["lora_1"]
    assert lora=={"on":False,"lora":"RealisticSnapshotKrea2V2.safetensors","strength":0.3}
    sampler=node("123:6","KSampler")
    assert [sampler[k] for k in ("seed","steps","cfg","sampler_name","scheduler","denoise")]==[["12",0],8,1,"euler","simple",1]
    for id,off,on in (("230","123:102","167:159"),("231","230","178:175"),("233:236","119","233:237")):
        assert node(id,"ComfySwitchNode")=={"switch":False,"on_false":[off,0],"on_true":[on,0]}
    for prefix,detector,sam,detail,file,strength in (
        ("167",162,163,159,"bbox/face_yolov8m.pt",0.12),
        ("178",173,174,175,"bbox/hand_yolov8s.pt",0.25),
    ):
        assert node(f"{prefix}:{detector}","UltralyticsDetectorProvider")["model_name"]==file
        assert node(f"{prefix}:{sam}","SAMLoader")["model_name"]=="sam_vit_b_01ec64.pth"
        repair=node(f"{prefix}:{detail}","FaceDetailer")
        assert repair["denoise"]==strength and repair["steps"]==8
    assert node("233:235","TextGenerate")["clip"]==["3",0]
    assert node("232","LKSocialExport")["image"]==["231",0]
    assert node("14","PreviewImage")["images"]==["231",0]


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
            named=new_instance["widgets_values_named"]
            by_id={str(n["id"]):n for n in right["nodes"]}
            for node_id,name in active:
                assert named[name]==by_id[node_id]["widgets_values_named"][name], (key,name,"promoted default")
        by_id={n["id"]:n for n in right["nodes"]}
        for raw in left["nodes"]:
            out=by_id[raw["id"]]
            for field in ("title","pos"):
                if field in raw: assert raw[field]==out[field], (key,raw["id"],field)
            assert out["size"]==[raw["size"][0],EXPANDED_HEIGHTS.get(raw["id"],raw["size"][1])], (key,raw["id"],"size")
            if "proxyWidgets" not in raw.get("properties",{}):
                expected=raw.get("widgets_values",[])
                if raw["type"]=="TextGenerate": expected=[*expected,"auto"]
                assert out.get("widgets_values",[])==expected, (key,raw["id"],"widget values")
        assert [g["bounding"] for g in left.get("groups",[])]==[g["bounding"] for g in right.get("groups",[])], (key,"group bounds")


def representation_differences(source, actual):
    try:
        check_export(source,actual)
    except (KeyError,IndexError,AssertionError,TypeError,ValueError) as err:
        return [{"path":"workflow.graph","change":"contract failure","detail":str(err)}]
    return []
