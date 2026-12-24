"""Portable Design DNA, immutable snapshots, safe manifests and exports."""
from __future__ import annotations
import hashlib,json,re,shutil,zipfile,os
from pathlib import Path,PurePosixPath
from svg_tools import checks,read_svg,ValidationError

VERSION="2.0.0"
ID=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VER=re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
ROLES={"references","motifs","icons","previews"}
ROOT_FILES={"preset.json","visual-grammar.md","tokens.json","manifest.json","LICENSE","LICENSE.md"}
def digest(b): return hashlib.sha256(b).hexdigest()
def canonical(obj): return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def read_json(path):
    if path.stat().st_size>1_000_000: raise ValidationError("JSON exceeds size limit")
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValidationError("Duplicate JSON key")
            d[k]=v
        return d
    def bad_number(v): raise ValidationError("Non-finite JSON number")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=pairs,parse_constant=bad_number)
def write_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
def safe_file(root,rel,required=True):
    if not isinstance(rel,str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/") or any(ord(c)<32 for c in rel): raise ValidationError("Unsafe package path")
    p=PurePosixPath(rel)
    if str(p)!=rel or any(x in {".",".."} or x.startswith(".") for x in p.parts): raise ValidationError("Unsafe package path: "+rel)
    if (len(p.parts)==1 and rel not in ROOT_FILES) or (len(p.parts)>1 and p.parts[0] not in ROLES): raise ValidationError("Unrecognized package asset: "+rel)
    if len(p.parts)>1 and (len(p.parts)!=2 or not re.fullmatch(r"[a-z0-9][a-z0-9-]*\.(svg|png)",p.name)): raise ValidationError("Unexpected asset name or type: "+rel)
    if root.is_symlink(): raise ValidationError("Symlink package root")
    out=root
    for part in p.parts:
        out=out/part
        if out.is_symlink(): raise ValidationError("Symlinks forbidden")
    if required and not out.is_file(): raise ValidationError("Missing asset: "+rel)
    if out.exists() and not out.is_file(): raise ValidationError("Expected a file: "+rel)
    return out
def shape(p):
    if not isinstance(p,dict): raise ValidationError("Profile must be an object")
    required={"schema_version","id","name","version","status","generator_version","brief","grammar","assets","constraints","visibility"}
    allowed=required|{"parent","lock","intended_sizes","license","provenance","extensions"}
    if not required<=p.keys() or p.keys()-allowed: raise ValidationError("Missing or unknown profile fields")
    if p["schema_version"]!="1.0.0" or not isinstance(p["id"],str) or not ID.fullmatch(p["id"]) or len(p["id"])>64: raise ValidationError("Invalid schema or DNA id")
    for k in ("version","generator_version"):
        if not isinstance(p[k],str) or not VER.fullmatch(p[k]): raise ValidationError("Invalid "+k)
    for k in ("name","brief"):
        if not isinstance(p[k],str) or not p[k].strip(): raise ValidationError("Missing "+k)
    if p["status"] not in ("draft","approved") or p["visibility"] not in ("private","public-candidate"): raise ValidationError("Invalid state")
    if p["status"]=="draft" and "lock" in p: raise ValidationError("Draft cannot contain approved lock")
    if p["status"]=="approved" and not isinstance(p.get("lock"),str): raise ValidationError("Approved profile missing lock")
    if p["grammar"]!="visual-grammar.md": raise ValidationError("Expected visual-grammar.md")
    if not isinstance(p["assets"],list) or any(not isinstance(x,str) for x in p["assets"]): raise ValidationError("Invalid assets")
    if len(p["assets"])!=len(set(p["assets"])) or len(p["assets"])>100: raise ValidationError("Duplicate or excessive anchors")
    if not isinstance(p["constraints"],dict) or p["constraints"].keys()-{"viewBox","palette","stroke_widths"}: raise ValidationError("Unknown measurable constraint")
    for k,v in p["constraints"].items():
        if not isinstance(v,list) or not v: raise ValidationError("Empty constraint")
        if k=="palette":
            if any(not isinstance(x,str) or not (re.fullmatch(r"#[0-9a-fA-F]{3,8}",x) or x in {"black","white"}) for x in v): raise ValidationError("Invalid palette")
        else:
            if any(type(x) not in (int,float) or not -1e6<=x<=1e6 for x in v): raise ValidationError("Invalid numeric constraint")
            if k=="viewBox" and (len(v)!=4 or min(v[2:])<=0): raise ValidationError("Invalid viewBox constraint")
            if k=="stroke_widths" and min(v)<0: raise ValidationError("Invalid stroke constraint")
    if "intended_sizes" in p and (not isinstance(p["intended_sizes"],list) or any(type(x)!=int or not 1<=x<=4096 for x in p["intended_sizes"])): raise ValidationError("Invalid intended sizes")
    if "parent" in p:
        parent=p["parent"]
        if not isinstance(parent,dict) or set(parent)!={"id","version","lock"} or not isinstance(parent["id"],str) or not ID.fullmatch(parent["id"]) or not isinstance(parent["version"],str) or not VER.fullmatch(parent["version"]) or not isinstance(parent["lock"],str) or not re.fullmatch(r"[0-9a-f]{64}",parent["lock"]): raise ValidationError("Invalid parent snapshot")
    for k in ("license","provenance"):
        if k in p and not isinstance(p[k],str): raise ValidationError("Invalid "+k)
    if "extensions" in p and not isinstance(p["extensions"],dict): raise ValidationError("Invalid extensions")
    return p
def lock_hash(root,p):
    # Only the lock itself is excluded; identity, status, provenance and asset list are protected.
    core={k:v for k,v in p.items() if k!="lock"}
    entries={}
    for rel in [p["grammar"],*p["assets"]]:
        f=safe_file(root,rel)
        if f.stat().st_size>1_000_000: raise ValidationError("Anchor exceeds limit")
        entries[rel]=digest(f.read_bytes())
    return digest(canonical({"profile":core,"files":entries}))
def validate(root, require_approved=False):
    root=Path(root)
    p=shape(read_json(safe_file(root,"preset.json")))
    grammar=safe_file(root,p["grammar"])
    if not grammar.read_text(encoding="utf-8").strip(): raise ValidationError("Empty visual grammar")
    for rel in p["assets"]:
        if rel=="tokens.json":
            read_json(safe_file(root,rel)); continue
        if not rel.startswith(("references/","motifs/")) or not rel.endswith(".svg"): raise ValidationError("Only reference/motif SVGs and optional tokens may be locked assets")
        checks(read_svg(safe_file(root,rel)),p if rel.startswith("references/") else None)
    if p["status"]=="approved":
        if len([x for x in p["assets"] if x.startswith("references/")])<2: raise ValidationError("Two reference anchors required")
        if p.get("lock")!=lock_hash(root,p): raise ValidationError("Approved DNA has been changed; create a new revision")
    elif require_approved: raise ValidationError("DNA is still draft")
    return p
def approve(root,yes):
    if not yes: raise ValidationError("Explicit user approval required (--approve)")
    root=Path(root); p=validate(root)
    if p["status"]!="draft": raise ValidationError("Already locked; do not overwrite")
    if len([x for x in p["assets"] if x.startswith("references/")])<2: raise ValidationError("Two reference anchors required")
    p["status"]="approved";p["lock"]=lock_hash(root,p);write_json(root/"preset.json",p)
    return validate(root,True)
def revision(root,dest,version,kind):
    root,dest=Path(root),Path(dest);p=validate(root,True)
    if not VER.fullmatch(version): raise ValidationError("Invalid version")
    a,b=[tuple(map(int,x.split("."))) for x in (p["version"],version)]
    if b<=a or (kind=="patch" and b[:2]!=a[:2]) or (kind=="minor" and not (b[0]==a[0] and b[1]>a[1] and b[2]==0)) or (kind=="major" and not (b[0]>a[0] and b[1:]==(0,0))): raise ValidationError("Version does not match change class")
    dest.mkdir(parents=True,exist_ok=False)
    for rel in [p["grammar"],*p["assets"]]:
        out=dest/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(safe_file(root,rel),out)
    p["parent"]={"id":p["id"],"version":p["version"],"lock":p["lock"]};p.pop("lock")
    p.update(version=version,status="draft",visibility="private");write_json(dest/"preset.json",p)
    return validate(dest)
def build_manifest(root):
    root=Path(root);p=validate(root,True);items=[]
    icons=root/"icons"
    if icons.exists():
        if icons.is_symlink() or not icons.is_dir(): raise ValidationError("Invalid icons directory")
        for f in sorted(icons.iterdir()):
            rel="icons/"+f.name
            f=safe_file(root,rel)
            if f.suffix!=".svg" or not ID.fullmatch(f.stem): raise ValidationError("Icons must be kebab-case SVGs")
            stats=checks(read_svg(f),p)
            items.append({"id":f.stem,"path":rel,"sha256":digest(f.read_bytes()),"dna_id":p["id"],"dna_version":p["version"],"generator_version":VERSION,"technical":"passed","visual":"unreviewed","provenance":"not independently verified","aliases":[],"categories":[],"stats":stats})
    result={"schema_version":"1.0.0","dna_id":p["id"],"dna_version":p["version"],"lock":p["lock"],"icons":items}
    write_json(root/"manifest.json",result);return result
def pack(root,dest):
    root,dest=Path(root),Path(dest);p=validate(root,True)
    if dest.exists() or dest.is_symlink(): raise ValidationError("Export destination exists")
    manifest=build_manifest(root)
    files=[ "preset.json",p["grammar"],*p["assets"],"manifest.json",*[x["path"] for x in manifest["icons"]]]
    # Only explicit whitelisted data; no recursive directory sweep.
    for optional in ("LICENSE","LICENSE.md"):
        if safe_file(root,optional,False).is_file(): files.append(optional)
    files=sorted(set(files))
    with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for rel in files: z.write(safe_file(root,rel),rel)
    return files
def unpack(archive,dest):
    dest=Path(dest)
    if dest.exists(): raise ValidationError("Import destination exists")
    import tempfile
    if not dest.parent.is_dir(): raise ValidationError("Import parent must exist")
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        stage=Path(td)
        with zipfile.ZipFile(archive) as z:
            entries=z.infolist()
            if len(entries)>1000 or sum(x.file_size for x in entries)>30_000_000: raise ValidationError("Archive exceeds limits")
            seen=set()
            for e in entries:
                rel=e.filename
                if rel in seen or e.is_dir() or (e.external_attr>>16)&0o170000==0o120000: raise ValidationError("Unsafe archive entry")
                seen.add(rel);target=safe_file(stage,rel,False);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(e))
        p=validate(stage,True)
        if (stage/"manifest.json").exists():
            m=read_json(stage/"manifest.json")
            if not isinstance(m,dict) or m.get("schema_version")!="1.0.0" or not isinstance(m.get("icons"),list) or any(not isinstance(x,dict) for x in m["icons"]): raise ValidationError("Invalid icon manifest")
            if m.get("lock")!=p["lock"] or m.get("dna_id")!=p["id"] or m.get("dna_version")!=p["version"]: raise ValidationError("Manifest DNA mismatch")
            actual={f.relative_to(stage).as_posix() for f in (stage/"icons").glob("*.svg")}
            listed={x["path"] for x in m["icons"]}
            if actual!=listed or len(listed)!=len(m["icons"]): raise ValidationError("Manifest contents mismatch")
            for x in m["icons"]:
                if x.get("dna_id")!=p["id"] or x.get("dna_version")!=p["version"] or not x["path"].startswith("icons/") or not x["path"].endswith(".svg"): raise ValidationError("Manifest entry mismatch")
                f=safe_file(stage,x["path"])
                if digest(f.read_bytes())!=x["sha256"]: raise ValidationError("Altered output icon")
                checks(read_svg(f),p)
        elif (stage/"icons").exists(): raise ValidationError("Missing manifest")
        # Reject undeclared files, including preview data and unused references.
        allowed={"preset.json",p["grammar"],*p["assets"],"manifest.json","LICENSE","LICENSE.md"}
        if (stage/"manifest.json").exists(): allowed|=listed
        if seen-allowed: raise ValidationError("Undeclared archive assets")
        shutil.copytree(stage,dest)
    return p
