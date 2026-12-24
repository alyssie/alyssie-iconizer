#!/usr/bin/env python3
"""CLI for local, portable Iconizer DNA and SVG operations."""
from __future__ import annotations
import argparse,base64,html,json,sys,subprocess,tempfile,shutil
from pathlib import Path
from svg_tools import SIGNATURE,ValidationError,read_svg,checks,normalize
import dna

def emit(obj): print(json.dumps(obj,ensure_ascii=False,indent=2))
def write_new(path,data):
    with Path(path).open("xb") as f:f.write(data)
def init(path,id,name,brief):
    p=Path(path);p.mkdir(parents=True,exist_ok=False)
    for sub in ("icons","references","motifs"): (p/sub).mkdir()
    profile={"schema_version":"1.0.0","id":id,"name":name,"version":"1.0.0","status":"draft","generator_version":dna.VERSION,"brief":brief,"grammar":"visual-grammar.md","assets":[],"constraints":{},"visibility":"private","intended_sizes":[],"license":"not specified","provenance":"user-created draft"}
    dna.shape(profile);dna.write_json(p/"preset.json",profile)
    (p/"visual-grammar.md").write_text("# Visual grammar\n\nDraft: document the creative concept, linework, form, palette, background, motifs, fixed family rules, permitted variations, and visual references.\n",encoding="utf8")
    return profile

def context(root,anchors=()):
    """Validate the entire lock locally; return a small context-loading plan."""
    p=dna.validate(root,True)
    refs=[rel for rel in p["assets"] if rel.startswith("references/")]
    if len(anchors)>4 or len(set(anchors))!=len(anchors):
        raise ValidationError("Select up to four distinct reference paths")
    if any(rel not in refs for rel in anchors):
        raise ValidationError("Requested anchor is not a locked reference")
    return {"id":p["id"],"name":p["name"],"version":p["version"],
            "lock_verified":True,"grammar":p["grammar"],
            "constraints":p["constraints"],"intended_sizes":p.get("intended_sizes",[]),
            "anchors":list(anchors) or refs[:2],"reference_count":len(refs),
            "tokens":"tokens.json" if "tokens.json" in p["assets"] else None,
            "motifs":[rel for rel in p["assets"] if rel.startswith("motifs/")]}

def find(root,names):
    """Find exact normalized identifiers without loading a collection into the model."""
    root=Path(root)
    p=dna.validate(root,True)
    icons=root/"icons"
    if icons.exists() and (icons.is_symlink() or not icons.is_dir()):
        raise ValidationError("Invalid icons directory")
    results=[]
    for query in names:
        name="-".join(query.strip().lower().replace("_"," ").split())
        if not dna.ID.fullmatch(name) or len(name)>128:
            raise ValidationError("Use valid icon IDs or simple space-separated names")
        rel="icons/"+name+".svg"
        f=dna.safe_file(root,rel,False)
        if f.is_file():
            checks(read_svg(f),p)
            results.append({"id":name,"path":rel,"kind":"output","technical":"passed","visual":"review required"})
        else:
            ref="references/"+name+".svg"
            if ref in p["assets"]:
                results.append({"id":name,"path":ref,"kind":"locked reference","technical":"passed"})
            else:
                results.append({"id":name,"path":None,"kind":"not found"})
    return {"dna":p["id"],"version":p["version"],"results":results}

def preview(root,out,sizes,backgrounds,raster):
    root=Path(root);p=dna.validate(root);files=[]
    files.extend(pth for pth in p["assets"] if pth.startswith("references/"))
    if (root/"icons").exists():
        files.extend("icons/"+f.name for f in sorted((root/"icons").glob("*.svg")))
    if not files: raise ValidationError("No reference icons or outputs to preview")
    if raster and not shutil.which("inkscape"): raise ValidationError("Raster preview needs installed Inkscape; use HTML preview without --raster")
    if any(not 1<=s<=512 for s in sizes): raise ValidationError("Preview size must be 1–512")
    if len(files)*len(sizes)*len(backgrounds)>400: raise ValidationError("Preview too large; use fewer sizes or icons")
    for color in backgrounds:
        if not (len(color) in (4,7) and color.startswith("#") and all(c in "0123456789abcdefABCDEF" for c in color[1:])): raise ValidationError("Use hexadecimal backgrounds")
    rows=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for rel in files:
            data=read_svg(dna.safe_file(root,rel));checks(data,p)
            imgs=[]
            for size in sizes:
                if raster:
                    src=tmp/"safe.svg"; dest=tmp/"render.png"
                    src.write_bytes(data)
                    subprocess.run(["inkscape",str(src),"--export-type=png","--export-filename="+str(dest),"--export-width="+str(size),"--export-height="+str(size)],check=True,timeout=20,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    uri="data:image/png;base64,"+base64.b64encode(dest.read_bytes()).decode()
                else:
                    uri="data:image/svg+xml;base64,"+base64.b64encode(data).decode()
                for bg in backgrounds:
                    imgs.append(f'<div class="tile" style="background:{bg}"><img src="{uri}" width="{size}" height="{size}" alt=""><small style="color:{"#fff" if sum(int(bg[i:i+2],16) for i in (1,3,5))<300 else "#111"}">{size}px</small></div>' if len(bg)==7 else f'<div class="tile" style="background:{bg}"><img src="{uri}" width="{size}" height="{size}" alt=""><small>{size}px</small></div>')
            rows.append("<section><h2>"+html.escape(rel)+"</h2><div class='samples'>"+"".join(imgs)+"</div></section>")
    doc='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Iconizer preview</title><style>body{font:15px system-ui;margin:32px;background:#f3f4f6;color:#19202a}h1{font-size:28px}h2{font-size:14px;margin:8px}.samples{display:flex;gap:8px;flex-wrap:wrap}.tile{width:120px;min-height:100px;display:grid;place-items:center;border:1px solid #ccc;border-radius:10px;padding:8px}.tile img{object-fit:contain}section{margin:16px 0}small{font-size:11px}</style><h1>'+html.escape(p["name"])+' · '+p["version"]+'</h1><p>Technical SVG checks passed. Visual approval is separate.</p>'+"".join(rows)+"</html>"
    write_new(out,doc.encode())
    return {"preview":str(out),"rendered_png":raster,"visual_review":"not performed by this command","icons":len(files)}

def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__);sp=a.add_subparsers(dest="cmd",required=True)
    c=sp.add_parser("init");c.add_argument("directory");c.add_argument("--id",required=True);c.add_argument("--name",required=True);c.add_argument("--brief",required=True)
    for key in ("verify","lock","manifest","publish-plan"):
        c=sp.add_parser(key);c.add_argument("directory")
        if key=="manifest":c.add_argument("--summary",action="store_true",help="Return only icon count and manifest path.")
        if key=="lock":c.add_argument("--approve",action="store_true",help="Use only after the user approves the DNA.")
    c=sp.add_parser("context");c.add_argument("directory");c.add_argument("--anchor",action="append",default=[],help="Locked reference path; repeat up to four times.")
    c=sp.add_parser("find");c.add_argument("directory");c.add_argument("names",nargs="+",help="Exact icon IDs or quoted names.")
    c=sp.add_parser("revise");c.add_argument("directory");c.add_argument("destination");c.add_argument("--version",required=True);c.add_argument("--kind",required=True,choices=["patch","minor","major"])
    for key in ("validate-svg","optimize"):
        c=sp.add_parser(key);c.add_argument("svg");c.add_argument("--dna")
        if key=="optimize":c.add_argument("destination")
    c=sp.add_parser("preview");c.add_argument("directory");c.add_argument("destination");c.add_argument("--sizes",nargs="+",type=int,default=[16,24,48]);c.add_argument("--backgrounds",nargs="+",default=["#ffffff","#202631"]);c.add_argument("--raster",action="store_true")
    c=sp.add_parser("pack");c.add_argument("directory");c.add_argument("destination")
    c=sp.add_parser("import");c.add_argument("archive");c.add_argument("destination")
    args=a.parse_args(argv)
    try:
        cmd=args.cmd
        if cmd=="init": r=init(args.directory,args.id,args.name,args.brief)
        elif cmd=="verify":r=dna.validate(args.directory)
        elif cmd=="lock":r=dna.approve(args.directory,args.approve)
        elif cmd=="revise":r=dna.revision(args.directory,args.destination,args.version,args.kind)
        elif cmd=="manifest":
            m=dna.build_manifest(args.directory)
            r={"manifest":str(Path(args.directory)/"manifest.json"),"dna":m["dna_id"],"version":m["dna_version"],"icons":len(m["icons"]),"technical":"passed","visual":"review required"} if args.summary else m
        elif cmd=="context":r=context(args.directory,args.anchor)
        elif cmd=="find":r=find(args.directory,args.names)
        elif cmd=="preview":r=preview(args.directory,args.destination,args.sizes,args.backgrounds,args.raster)
        elif cmd=="pack":r={"files":dna.pack(args.directory,args.destination),"publication":"not published"}
        elif cmd=="import":r=dna.unpack(args.archive,args.destination)
        elif cmd=="publish-plan":
            p=dna.validate(args.directory,True)
            r={"status":"approval required; no network action","dna":p["id"],"version":p["version"],"license":p.get("license","not specified"),"assets":["preset.json",p["grammar"],*p["assets"]],"notes":"Review complete archive manifest, licensing and destination before authorized publication."}
        else:
            p=dna.validate(args.dna) if args.dna else None
            data=read_svg(args.svg);r=checks(data,p)
            if cmd=="optimize":
                out=normalize(data,p);write_new(args.destination,out);r.update(bytes_before=len(data),bytes_after=len(out),note="Conservative markup normalization; visual comparison still required")
        emit(r);return 0
    except (ValidationError,ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as err: print("Iconizer: "+str(err),file=sys.stderr);return 1
if __name__=="__main__": sys.exit(main())
