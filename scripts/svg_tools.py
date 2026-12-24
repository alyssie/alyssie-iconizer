"""Conservative SVG inspection and normalization; no network or active content."""
from __future__ import annotations
import math, re, xml.etree.ElementTree as ET
from xml.parsers import expat
from pathlib import Path

SIGNATURE = "Generated using the Alyssie Iconizer — alyssie.com"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
MAX_BYTES, MAX_ELEMENTS, MAX_DEPTH = 512_000, 2000, 32
NUM = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
ID = r"[A-Za-z_][A-Za-z0-9_.-]{0,127}"
COMMON = set("id fill stroke fill-opacity stroke-opacity opacity stroke-width stroke-linecap stroke-linejoin stroke-miterlimit stroke-dasharray stroke-dashoffset fill-rule clip-rule transform clip-path mask vector-effect".split())
TAGS = {
 "svg": set("viewBox width height preserveAspectRatio".split()),
 "g": set(), "defs": set(), "title": set(), "desc": set(), "metadata": set(),
 "path": {"d","pathLength"}, "circle": {"cx","cy","r"}, "ellipse":{"cx","cy","rx","ry"},
 "rect":{"x","y","width","height","rx","ry"}, "line":{"x1","y1","x2","y2"},
 "polyline":{"points"}, "polygon":{"points"},
 "linearGradient":set("x1 y1 x2 y2 gradientUnits gradientTransform spreadMethod".split()),
 "radialGradient":set("cx cy r fx fy fr gradientUnits gradientTransform spreadMethod".split()),
 "stop":{"offset","stop-color","stop-opacity"}, "clipPath":{"clipPathUnits"},
 "mask":set("x y width height maskUnits maskContentUnits".split()),
}
PAINT = {"fill","stroke","stop-color"}
ENUMS = {
 "stroke-linecap":{"butt","round","square"}, "stroke-linejoin":{"miter","round","bevel"},
 "fill-rule":{"nonzero","evenodd"}, "clip-rule":{"nonzero","evenodd"},
 "gradientUnits":{"userSpaceOnUse","objectBoundingBox"}, "clipPathUnits":{"userSpaceOnUse","objectBoundingBox"},
 "maskUnits":{"userSpaceOnUse","objectBoundingBox"}, "maskContentUnits":{"userSpaceOnUse","objectBoundingBox"},
 "spreadMethod":{"pad","reflect","repeat"}, "vector-effect":{"none","non-scaling-stroke"},
}
TEXT_TAGS={"title","desc","metadata"}
class ValidationError(ValueError): pass

def fail(message): raise ValidationError(message)

def numbers(s):
    parts=re.split(r"[\s,]+",s.strip())
    if not parts or any(not re.fullmatch(NUM,x) for x in parts): fail("Invalid numeric list: "+s[:80])
    vals=[float(x) for x in parts]
    if any(not math.isfinite(x) or abs(x)>1e6 for x in vals): fail("Numeric value exceeds supported range")
    return vals

def scalar(s,percent=True):
    suffix=s.endswith("%")
    if suffix and not percent: fail("Percentage not allowed here")
    vals=numbers(s[:-1] if suffix else s)
    if len(vals)!=1: fail("Expected one number")
    return vals[0]/100 if suffix else vals[0]

def preflight(data):
    if len(data)>MAX_BYTES: fail("SVG exceeds byte limit")
    parser=expat.ParserCreate(namespace_separator=" ")
    depth=count=0
    def start(name, attrs):
        nonlocal depth,count
        depth+=1; count+=1
        if depth>MAX_DEPTH or count>MAX_ELEMENTS: fail("SVG exceeds complexity limit")
    def end(name):
        nonlocal depth
        depth-=1
    def blocked(*args): fail("DTD, entities and processing instructions are forbidden")
    parser.StartElementHandler=start; parser.EndElementHandler=end
    parser.StartDoctypeDeclHandler=blocked; parser.EntityDeclHandler=blocked
    parser.ExternalEntityRefHandler=blocked; parser.ProcessingInstructionHandler=blocked
    try:
        parser.Parse(data,True)
    except expat.ExpatError as e: fail("Invalid XML: "+str(e))

def path_data(s):
    # Tokenize all path commands/numbers, verify arity and finite bounds.
    tokens=re.findall(r"[AaCcHhLlMmQqSsTtVvZz]|"+NUM,s)
    if re.sub(r"[\s,]+","",s)!="".join(tokens): fail("Unsupported path syntax")
    if not tokens or tokens[0] not in ("M","m"): fail("Path must begin with moveto")
    arity=dict(M=2,L=2,H=1,V=1,C=6,S=4,Q=4,T=2,A=7,Z=0)
    pos=0
    while pos<len(tokens):
        cmd=tokens[pos]; pos+=1
        if cmd.upper() not in arity or len(cmd)!=1: fail("Expected SVG path command")
        values=[]
        while pos<len(tokens) and re.fullmatch(NUM,tokens[pos]):
            values.append(tokens[pos]); pos+=1
        n=arity[cmd.upper()]
        if n==0:
            if values: fail("Closepath cannot have parameters")
        elif not values or len(values)%n: fail("Path command parameter count")
        for v in values: scalar(v,False)
        if cmd.upper()=="A":
            for i in range(0,len(values),7):
                if values[i+3] not in ("0","1") or values[i+4] not in ("0","1"): fail("Invalid arc flag")
                if float(values[i])<0 or float(values[i+1])<0: fail("Negative arc radius")

def transform(s):
    pattern=r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^()]*)\)"
    matches=list(re.finditer(pattern,s))
    if not matches or re.sub(r"[\s,]+","",re.sub(pattern,"",s)): fail("Invalid transform")
    for m in matches:
        ar={"matrix":{6},"translate":{1,2},"scale":{1,2},"rotate":{1,3},"skewX":{1},"skewY":{1}}
        if len(numbers(m[2])) not in ar[m[1]]: fail("Invalid transform arity")

def inspect(data: bytes, require_signature=True):
    preflight(data)
    try: root=ET.fromstring(data,parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    except ET.ParseError as e: fail(str(e))
    if root.tag!=f"{{{NS}}}svg": fail("Root must be an SVG with the SVG namespace")
    vb=numbers(root.get("viewBox",""))
    if len(vb)!=4 or vb[2]<=0 or vb[3]<=0: fail("Positive four-number viewBox required")
    ids={}; refs=[]; actual_paint=[]; strokes=[]
    for e in root.iter():
        if e.tag is ET.Comment: continue
        if not isinstance(e.tag,str) or not e.tag.startswith(f"{{{NS}}}"): fail("Foreign element forbidden")
        tag=e.tag.split("}",1)[1]
        if tag not in TAGS or (tag=="svg" and e is not root): fail("Unsupported SVG element: "+tag)
        if tag in TEXT_TAGS and list(e): fail("Text metadata must not contain markup")
        if tag not in TEXT_TAGS and e.text and e.text.strip(): fail("Unexpected text")
        if e.tail and e.tail.strip(): fail("Unexpected tail text")
        for key,val in e.attrib.items():
            if key not in (TAGS[tag]|COMMON): fail("Unsupported attribute: "+key)
            if key=="id":
                if not re.fullmatch(ID,val) or val in ids: fail("Invalid or duplicate ID")
                ids[val]=tag
            elif key in PAINT:
                ref=re.fullmatch(r"url\(#("+ID+r")\)",val)
                if ref: refs.append((ref[1],{"linearGradient","radialGradient"}))
                elif re.fullmatch(r"#[0-9A-Fa-f]{3}(?:[0-9A-Fa-f]{1}|[0-9A-Fa-f]{3}|[0-9A-Fa-f]{5})?",val) or val in {"none","currentColor","transparent","black","white"}:
                    if val not in {"none","currentColor","transparent"}: actual_paint.append(val.lower())
                else: fail("Paint must be a hex color, supported keyword or local gradient")
            elif key in {"mask","clip-path"}:
                if val!="none":
                    ref=re.fullmatch(r"url\(#("+ID+r")\)",val)
                    if not ref: fail("Only local clip/mask references allowed")
                    refs.append((ref[1],{"mask" if key=="mask" else "clipPath"}))
            elif key in ENUMS:
                if val not in ENUMS[key]: fail("Invalid "+key)
            elif key in {"transform","gradientTransform"}: transform(val)
            elif key=="d": path_data(val)
            elif key=="points":
                if len(numbers(val))%2: fail("Points must form coordinate pairs")
            elif key=="viewBox":
                if e is not root: fail("Nested viewBox unsupported")
            elif key=="preserveAspectRatio":
                if not re.fullmatch(r"none|x(?:Min|Mid|Max)Y(?:Min|Mid|Max)(?: (?:meet|slice))?",val): fail("Invalid aspect ratio")
            elif key=="stroke-dasharray":
                if val!="none" and any(x<0 for x in numbers(val)): fail("Negative dash length")
            else:
                v=scalar(val)
                if key.endswith("opacity") or key=="offset":
                    if not 0<=v<=1: fail("Opacity/offset out of range")
                if key in {"width","height","r","rx","ry","fr","stroke-width","stroke-miterlimit","pathLength"} and v<0: fail("Negative dimension")
                if key=="stroke-width": strokes.append(v)
        if tag=="path" and "d" not in e.attrib: fail("Path missing d")
    for name,types in refs:
        if ids.get(name) not in types: fail("Missing or incorrect local reference: "+name)
    # Prohibit references inside definitions: avoids recursive mask/clip graphs.
    for tag in ("defs","clipPath","mask"):
        for e in root.iter(f"{{{NS}}}{tag}"):
            for child in e.iter():
                if any(k in child.attrib for k in ("mask","clip-path")): fail("Nested mask/clip references unsupported")
    if require_signature:
        if not any(e.tag is ET.Comment and (e.text or "").strip()==SIGNATURE for e in root): fail("Missing Iconizer comment")
        if not any(e.tag==f"{{{NS}}}metadata" and e.text==SIGNATURE for e in root): fail("Missing Iconizer metadata")
    return root,{"viewBox":vb,"colors":sorted(set(actual_paint)),"stroke_widths":sorted(set(strokes))}

def checks(data,profile=None):
    _,stats=inspect(data)
    if profile:
        constraints=profile.get("constraints",{})
        if "viewBox" in constraints and stats["viewBox"]!=constraints["viewBox"]: fail("DNA viewBox mismatch")
        if "palette" in constraints and not set(stats["colors"])<=set(x.lower() for x in constraints["palette"]): fail("DNA palette mismatch")
        if "stroke_widths" in constraints and not set(stats["stroke_widths"])<=set(constraints["stroke_widths"]): fail("DNA stroke width mismatch")
    return stats

def normalize(data,profile=None):
    checks(data,profile)
    root,_=inspect(data)
    for node in root.iter():
        if node.tag is not ET.Comment and node.tag.split("}",1)[-1] not in TEXT_TAGS and node.text and not node.text.strip(): node.text=None
        if node.tail and not node.tail.strip(): node.tail=None
    out=ET.tostring(root,encoding="utf-8",short_empty_elements=True)
    checks(out,profile)
    return out

def read_svg(path):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES: fail("SVG exceeds byte limit")
    return path.read_bytes()
