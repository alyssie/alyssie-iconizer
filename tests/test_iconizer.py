import sys,tempfile,unittest,shutil,zipfile,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import dna
from svg_tools import SIGNATURE,checks,normalize,ValidationError
from iconizer import preview, context, find
def svg(content):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><!-- {SIGNATURE} --><metadata>{SIGNATURE}</metadata>{content}</svg>'.encode()
class SVGTests(unittest.TestCase):
    def test_geometry(self): self.assertEqual(checks(svg('<circle cx="12" cy="12" r="5" fill="#e78"/>'))["viewBox"],[0,0,24,24])
    def test_signature_required(self):
        with self.assertRaises(ValidationError):checks(svg('<circle r="1"/>').replace(SIGNATURE.encode(),b"other"))
    def test_unsafe(self):
        for content in ['<script>alert(1)</script>','<rect onclick="alert(1)"/>','<foreignObject/>','<image href="https://example.com/x"/>','<path style="fill:url(https://example.com/x)" d="M0 0L1 1"/>','<path fill="url(https://example.com/x)" d="M0 0L1 1"/>','<path fill="url(#missing)" d="M0 0L1 1"/>','<path d="M0 0L1"/>','<g xmlns="urn:other"/>','<circle r="-2"/>','<g id="a"/><g id="a"/>','<path d="M0 0" fill="url(#a)"/><g id="a"/>','<g mask="url(#m)"/><defs><mask id="m" mask="url(#m)"/></defs>']:
            with self.subTest(content=content),self.assertRaises(ValidationError):checks(svg(content))
    def test_xml(self):
        for x in (b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+svg("<g/>"),b'<?xml-stylesheet href="x"?>'+svg("<g/>"),svg("<g/>").replace(b'viewBox="0 0 24 24"',b''),svg("<g>")):
            with self.assertRaises(ValidationError):checks(x)
    def test_gradient(self):
        checks(svg('<defs><linearGradient id="paint"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient></defs><rect width="12" height="12" fill="url(#paint)"/>'))
    def test_normalize(self):
        data=svg('\n  <path fill="#efe" d="M0 0L1 1"/>\n');out=normalize(data)
        self.assertLess(len(out),len(data));self.assertEqual(checks(data),checks(out));self.assertEqual(out.count(SIGNATURE.encode()),2)
    def test_constraints(self):
        with self.assertRaises(ValidationError):checks(svg('<path d="M0 0L1 1" fill="#fff"/>'),{"constraints":{"palette":["#000"]}})
class DNATests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/"dna"
        shutil.copytree(ROOT/"assets/examples/neko-pop-demo",self.root)
    def tearDown(self): self.temp.cleanup()
    def lock(self): return dna.approve(self.root,True)
    def test_drafts_both_styles(self):
        for name in ("neko-pop-demo","facet-demo"):self.assertEqual(dna.validate(ROOT/"assets/examples"/name)["status"],"draft")
    def test_no_unauthorized_lock(self):
        with self.assertRaises(ValidationError):dna.approve(self.root,False)
    def test_lock_and_tamper(self):
        p=self.lock();self.assertEqual(dna.validate(self.root,True),p)
        f=self.root/"visual-grammar.md";f.write_text(f.read_text()+"Changed")
        with self.assertRaises(ValidationError):dna.validate(self.root,True)
    def test_anchor_tamper(self):
        self.lock();f=self.root/"references/home.svg";f.write_bytes(f.read_bytes()+b" ")
        with self.assertRaises(ValidationError):dna.validate(self.root,True)
    def test_palette_tamper(self):
        p=self.lock();p["constraints"]["palette"].append("#000");dna.write_json(self.root/"preset.json",p)
        with self.assertRaises(ValidationError):dna.validate(self.root,True)
    def test_revision(self):
        p=self.lock();dest=self.root.parent/"v2";r=dna.revision(self.root,dest,"1.1.0","minor")
        self.assertEqual(r["status"],"draft");self.assertEqual(r["parent"]["lock"],p["lock"]);self.assertEqual(dna.validate(self.root,True),p)
        with self.assertRaises(ValidationError):dna.revision(self.root,self.root.parent/"bad","2.0.0","patch")
    def test_export_reimport_and_extend(self):
        p=self.lock();(self.root/"icons").mkdir()
        source=(self.root/"references/home.svg").read_bytes()
        (self.root/"icons/calendar.svg").write_bytes(source.replace(b'M11 23L24 11L37 23V37H11Z M18 37V28H29V37 M13 19V10Q13 7 15 9L20 15 M28 15L33 9Q35 7 35 10V19',b'M12 15H36V36H12Z M12 21H36 M16 15V10 M32 15V10 M21 28H27'))
        z=self.root.parent/"p.zip";dna.pack(self.root,z)
        target=self.root.parent/"imported";dna.unpack(z,target)
        self.assertEqual(dna.validate(target,True),p)
        self.assertEqual((target/"references/home.svg").read_bytes(),source)
        self.assertTrue((target/"icons/calendar.svg").exists())
    def test_pack_excludes_private(self):
        self.lock();(self.root/"secret.txt").write_text("private")
        z=self.root.parent/"p.zip";dna.pack(self.root,z)
        with zipfile.ZipFile(z) as f:self.assertNotIn("secret.txt",f.namelist())
    def test_archive_path(self):
        z=self.root.parent/"bad.zip"
        with zipfile.ZipFile(z,"w") as f:f.writestr("../escape","bad")
        with self.assertRaises(ValidationError):dna.unpack(z,self.root.parent/"imported")
        self.assertFalse((self.root.parent/"escape").exists())
    def test_preview(self):
        out=self.root.parent/"preview.html";r=preview(self.root,out,[24,48],["#ffffff","#202631"],False)
        self.assertEqual(r["icons"],3);self.assertIn("data:image/svg+xml;base64,",out.read_text())
    def test_publish_plan_no_mutation(self):
        self.lock()
        before=(self.root/"preset.json").read_bytes()
        r=subprocess.run([sys.executable,str(ROOT/"scripts/iconizer.py"),"publish-plan",str(self.root)],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout)["status"],"approval required; no network action")
        self.assertEqual((self.root/"preset.json").read_bytes(),before)
    def test_context_compact_and_verified(self):
        p=self.lock()
        a=context(self.root)
        self.assertEqual(a["version"],p["version"])
        self.assertTrue(a["lock_verified"])
        self.assertEqual(len(a["anchors"]),2)
        self.assertNotIn("brief",a)
        self.assertEqual(context(self.root,["references/search.svg"])["anchors"],["references/search.svg"])
        with self.assertRaises(ValidationError):context(self.root,["references/absent.svg"])
        f=self.root/"references/mail.svg";f.write_bytes(f.read_bytes()+b" ")
        with self.assertRaises(ValidationError):context(self.root)
    def test_find_batch_read_only(self):
        self.lock()
        (self.root/"icons").mkdir()
        f=self.root/"icons"/"user-profile.svg"
        f.write_bytes((self.root/"references/home.svg").read_bytes())
        a=find(self.root,["User Profile","home","missing"])
        self.assertEqual([x["kind"] for x in a["results"]],["output","locked reference","not found"])
        self.assertEqual(a["results"][0]["path"],"icons/user-profile.svg")
        self.assertFalse((self.root/"manifest.json").exists())
        with self.assertRaises(ValidationError):find(self.root,["../home"])
        f.write_text("<svg/>")
        with self.assertRaises(ValidationError):find(self.root,["user-profile"])
    def test_find_and_context_require_lock(self):
        with self.assertRaises(ValidationError):find(self.root,["home"])
        with self.assertRaises(ValidationError):context(self.root)
    def test_manifest_summary(self):
        self.lock()
        (self.root/"icons").mkdir()
        (self.root/"icons"/"home.svg").write_bytes((self.root/"references/home.svg").read_bytes())
        r=subprocess.run([sys.executable,str(ROOT/"scripts/iconizer.py"),"manifest",str(self.root),"--summary"],capture_output=True,text=True,check=True)
        result=json.loads(r.stdout)
        self.assertEqual(result["icons"],1)
        self.assertEqual(result["technical"],"passed")
        self.assertEqual(len(json.loads((self.root/"manifest.json").read_text())["icons"]),1)
    def test_unsafe_asset(self):
        with self.assertRaises(ValidationError):dna.safe_file(self.root,"references/../../secret.svg")
if __name__=="__main__":unittest.main()
