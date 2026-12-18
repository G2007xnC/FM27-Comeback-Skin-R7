"""Export and edit serialized objects from a local R7 skin. No game process is used."""
import argparse
import base64
from collections import defaultdict
import json
from pathlib import Path
import tempfile
from UnityPy.streams import EndianBinaryReader

from pipeline import MANIFEST, PLATFORM, copy_assets, update_catalog, verify
from unity_bundle import catalog_record, check, objects, save_object, sha, unity_hash

NAMES = {Path(r["path"]).name for r in MANIFEST if r["path"].endswith(".bundle")}
FORMAT = "R7 objects v1"
TAG = "$unity_export"


def encode(x):
    if isinstance(x, (bytes, bytearray, memoryview)):
        return {TAG: "bytes", "value": base64.b64encode(x).decode("ascii")}
    if isinstance(x, tuple):
        return {TAG: "tuple", "value": [encode(v) for v in x]}
    if isinstance(x, dict):
        if TAG in x or any(not isinstance(k, str) for k in x):
            return {TAG: "mapping", "value": [[encode(k),encode(v)] for k,v in x.items()]}
        return {k:encode(v) for k,v in x.items()}
    if isinstance(x, list):
        return [encode(v) for v in x]
    return x


def decode(x):
    if isinstance(x, list):
        return [decode(v) for v in x]
    if not isinstance(x, dict):
        return x
    if TAG not in x:
        return {k:decode(v) for k,v in x.items()}
    kind,value = x[TAG],x["value"]
    if kind == "bytes":
        return base64.b64decode(value, validate=True)
    if kind == "tuple":
        return tuple(decode(v) for v in value)
    if kind == "mapping":
        return {decode(k):decode(v) for k,v in value}
    raise ValueError("Unrecognized encoded value")


def new_path(source, dest):
    dest = dest.resolve()
    check(not dest.exists() and dest.parent.is_dir(), "Choose a new directory inside an existing parent")
    check(not dest.is_relative_to(source.resolve()), "Keep generated files outside the supplied base")
    return dest


def object_rel(name, pid, kind):
    check(name in NAMES and kind in ("tree","raw") and str(int(pid)) == str(pid),
          "Unexpected bundle, path ID or object format")
    return Path("objects") / name / (str(pid) + (".json" if kind == "tree" else ".bin"))


def stream_rel(name, member):
    check(name in NAMES and member.endswith(".resS") and member.isascii() and
          all(c.isalnum() or c in "._-" for c in member), "Unexpected stream name")
    return Path("streams") / name / member


def export_streams(args, work):
    entries=[]
    if args.id is not None or args.name:
        return entries
    for name in sorted(NAMES):
        if args.bundle and args.bundle != name:
            continue
        bundle,_=objects(args.base/PLATFORM/name)
        for member,v in bundle.files.items():
            if hasattr(v,"objects"):continue
            data=v.bytes
            path=work/stream_rel(name,member);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            entries.append(dict(bundle=name,member=member,sha256=sha(data),bytes=len(data)))
    return entries


def asset_name(o):
    try:
        return o.peek_name() or ""
    except (ValueError,EOFError,TypeError):
        return ""


def select(args):
    for name in sorted(NAMES):
        if args.bundle and args.bundle != name:
            continue
        _,oo = objects(args.base/PLATFORM/name)
        for pid,o in oo.items():
            if args.id is not None and args.id != pid:
                continue
            label = asset_name(o)
            if args.name and args.name.casefold() not in label.casefold():
                continue
            yield name, pid, o, label


def export(args):
    output = new_path(args.base,args.work)
    index = []
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)/"work";work.mkdir()
        for name,pid,o,label in select(args):
            raw = o.get_raw_data()
            kind,data,error = "raw",raw,None
            if args.format == "tree":
                try:
                    tree = encode(o.read_typetree())
                    data = (json.dumps(tree,ensure_ascii=True,indent=1,allow_nan=False)+"\n").encode("utf-8")
                    kind = "tree"
                except (TypeError,ValueError,EOFError,AttributeError,KeyError,OverflowError,NotImplementedError) as exc:
                    error = type(exc).__name__
            rel = object_rel(name,pid,kind)
            file = work/rel;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(data)
            row = dict(bundle=name,path_id=str(pid),type=o.type.name,name=label,kind=kind,
                       original_sha256=sha(raw),export_sha256=sha(data))
            if error:
                row["raw_fallback"] = error
            index.append(row)
        check(bool(index),"No matching objects")
        streams=export_streams(args,work)
        (work/"checkout.json").write_text(json.dumps({"format":FORMAT,"base_version":args.base_version,"objects":index,"streams":streams},indent=1)+"\n",encoding="utf-8")
        work.rename(output)
    return {"objects":len(index),"trees":sum(r["kind"]=="tree" for r in index),
            "raw":sum(r["kind"]=="raw" for r in index),"stream_members":len(streams)}


def build(args):
    root,work=args.base.resolve(),args.work.resolve(strict=True)
    output=new_path(root,args.output)
    check(not output.is_relative_to(work),"Keep generated output outside the editable checkout")
    check(not (work/"checkout.json").is_symlink(),"Linked checkout manifest")
    index = json.loads((work/"checkout.json").read_text("utf-8"))
    check(index["format"] == FORMAT,"Unexpected checkout format")
    check(index.get("base_version", "r7") == args.base_version, "Checkout belongs to a different base version")
    touched=defaultdict(list);seen=set()
    for row in index["objects"]:
        name,pid,kind = row["bundle"],row["path_id"],row["kind"]
        rel = object_rel(name,pid,kind)
        check((name,pid) not in seen, "Duplicate object");seen.add((name,pid))
        path=work/rel
        check(path.resolve(strict=True)==path and path.is_file(),"Unsafe object path")
        if sha(path.read_bytes()) != row["export_sha256"]:
            touched[name].append((row,path))
    streams=defaultdict(list)
    for row in index.get("streams",[]):
        name,member=row["bundle"],row["member"];path=work/stream_rel(name,member)
        check((name,member) not in seen and path.resolve(strict=True)==path and path.is_file(),"Invalid stream entry")
        seen.add((name,member))
        if sha(path.read_bytes()) != row["sha256"]:
            streams[name].append((row,path))
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target=Path(tmp)/"assets";copy_assets(root,target)
        changes=[];n=0;ns=0
        for name in sorted(set(touched)|set(streams)):
            items=touched[name]
            file=target/PLATFORM/name
            bundle,oo = objects(file)
            baseline = {pid:sha(o.get_raw_data()) for pid,o in oo.items()}
            expected_streams={k:sha(v.bytes) for k,v in bundle.files.items() if not hasattr(v,"objects")}
            for row,path in streams[name]:
                member=row["member"];old=bundle.files[member];data=path.read_bytes()
                check(len(data)==len(old.bytes)==row["bytes"] and sha(old.bytes)==row["sha256"],
                      "Stream edits must preserve the original byte length and source hash")
                replacement=EndianBinaryReader(data);replacement.flags=old.flags
                bundle.files[member]=replacement;expected_streams[member]=sha(data);ns+=1
            expect_tree={};expected={}
            for row,path in items:
                pid=int(row["path_id"]);o=oo[pid];kind=row["kind"]
                check(o.type.name==row["type"] and baseline[pid]==row["original_sha256"],"Object source mismatch")
                if kind=="raw":
                    data=path.read_bytes()
                    if sha(data)==baseline[pid]:continue
                    o.set_raw_data(data)
                else:
                    exported=json.loads(path.read_text("utf-8"));old=encode(o.read_typetree())
                    if old==exported:continue
                    save_object(o,decode(exported));expect_tree[pid]=exported
                # UnityPy keeps updated bytes in data until the bundle is written.
                expected[pid]=sha(o.data)
            if not expected and not streams[name]:continue
            before=catalog_record(file);file.write_bytes(bundle.save(packer="lz4"))
            rebuilt,after=objects(file);check(after.keys()==oo.keys(),"Object IDs changed")
            check({k:sha(v.bytes) for k,v in rebuilt.files.items() if not hasattr(v,"objects") }==expected_streams,
                  "Bundle stream integrity failure")
            for pid,o in after.items():
                check(sha(o.get_raw_data())==expected.get(pid,baseline[pid]),"Unexpected serialized object change")
                if pid in expect_tree:
                    check(encode(o.read_typetree())==expect_tree[pid],"Edited type tree did not round-trip")
            changes.append((name,before,catalog_record(file)));n+=len(expected)
        if changes:update_catalog(target,changes)
        else: verify(target,args.base_version)
        target.rename(output)
    return {"edited_objects":n,"edited_stream_members":ns,"rebuilt_bundles":len(changes),"asset_files":14}


def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest="command",required=True)
    for cmd in ("list","export","build"):
        p=sub.add_parser(cmd);p.add_argument("base",type=Path,help="complete R7, R7.1, the R7.1 header patch, R7.2, R7.3, R7.4, R7.5, or either R7.6.2 directory containing fm_Data")
        if cmd in ("export","build"):
            p.add_argument("work",type=Path,help="editable checkout")
        if cmd=="build":
            p.add_argument("output",type=Path,help="new directory for the complete result")
        else:
            p.add_argument("--bundle",choices=sorted(NAMES));p.add_argument("--id",type=int)
            p.add_argument("--name",help="case-insensitive asset name filter")
            if cmd=="export":
                p.add_argument("--format",choices=("tree","raw"),default="tree",help="tree uses raw fallback when needed")
    a=ap.parse_args()
    catalog = next(row for row in MANIFEST if row["path"].endswith("/catalog.hash"))
    digest = sha((a.base / catalog["path"]).read_bytes())
    versions = [v for v in ("r7", "r7_1", "r7_1_header", "r7_2", "r7_3", "r7_4", "r7_5", "r7_6", "r7_6_no_map", "r7_6_2721", "r7_6_no_map_2721", "r7_6_2", "r7_6_2_no_map")
                if catalog[v] == digest]
    check(len(versions) == 1, "Supply the R7, R7.1, the R7.1 header patch, R7.2, R7.3, R7.4, R7.5, or either R7.6.2 skin")
    a.base_version = versions[0]
    verify(a.base, a.base_version)
    if a.command=="list":
        for name,pid,o,label in select(a):
            print(json.dumps([name,str(pid),o.type.name,label],ensure_ascii=True))
    elif a.command=="export":print(json.dumps(export(a)))
    else:print(json.dumps(build(a)))


if __name__=="__main__":
    main()
