import copy
import itertools
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from audit import audit, load, LIMIT

ROOT = pathlib.Path(__file__).parent

def fixture(name):
    return json.loads((ROOT / ("example-" + name)).read_text())

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.i = fixture("index.json")
        self.q = fixture("query-match.json")

    def test_distinct_document_query_recipes_are_intended(self):
        self.assertNotEqual(self.i["document"], self.i["expected_query"])
        self.assertEqual(audit(self.i,self.q)["status"], "RECORDED_MATCH")

    def test_fixture_mismatch_and_unknown(self):
        self.assertEqual(audit(self.i,fixture("query-other-bundle.json"))["mismatch"], ["query.bundle_sha256"])
        self.assertEqual(audit(self.i,fixture("query-unknown.json"))["unknown"], ["query.recipe_sha256"])

    def test_field_matrix(self):
        # 3^6 combinations independently generated: matching, changed, unknown.
        labels = ["space_id","metric","width","bundle_sha256","recipe_sha256","normalized"]
        values = ["other-space","dot",5,"d"*64,"e"*64,False]
        for states in itertools.product(range(3), repeat=6):
            q = copy.deepcopy(self.q)
            changed, unknown = [], []
            for k,v,s in zip(labels,values,states):
                where = q if k in labels[:3] else q["query"]
                label = k if k in labels[:3] else "query."+k
                if s == 1: where[k] = v; changed.append(label)
                elif s == 2: where[k] = None; unknown.append(label)
            got = audit(self.i,q)
            expected = "MISMATCH" if changed else "UNVERIFIED" if unknown else "RECORDED_MATCH"
            self.assertEqual((got["status"],got["mismatch"],got["unknown"]),(expected,changed,unknown))

    def test_index_unknown(self):
        self.i["document"]["recipe_sha256"] = None
        self.assertEqual(audit(self.i,self.q)["unknown"], ["index.document.recipe_sha256"])
        self.i["expected_query"]["recipe_sha256"] = None
        self.assertEqual(audit(self.i,self.q)["status"], "UNVERIFIED")

    def test_invalid_fields(self):
        cases = [("width",True),("width",0),("width",65537),("width",4.0),("metric",[]),("metric","Cosine"),
                 ("space_id",""),("space_id","a b"),("schema",True),("schema",2)]
        for key,value in cases:
            q = copy.deepcopy(self.q); q[key]=value
            self.assertEqual(audit(self.i,q)["status"],"INVALID")
        for key,value in [("bundle_sha256","a"*63),("bundle_sha256","A"*64),("recipe_sha256",[]),("normalized",1)]:
            q=copy.deepcopy(self.q);q["query"][key]=value
            self.assertEqual(audit(self.i,q)["status"],"INVALID")

    def test_missing_extra_and_wrong_objects(self):
        for q in [[], None, {"schema":1}, dict(self.q, extra=1), dict(self.q,query=[])]:
            self.assertEqual(audit(self.i,q)["status"],"INVALID")

    def test_strict_load(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"a.json"
            for data in [b'{"x":0,"x":1}',b'{"x":0,"\\u0078":1}',b'{"x":NaN}',b'\xff',b'[]'+b' ' * LIMIT]:
                p.write_bytes(data)
                with self.assertRaises((UnicodeError,ValueError)):
                    load(p)

    def test_cli(self):
        for name, code, status in [("query-match.json",0,"RECORDED_MATCH"),("query-other-bundle.json",1,"MISMATCH"),("query-unknown.json",2,"UNVERIFIED"),("missing.json",3,"INVALID")]:
            cmd=[sys.executable,str(ROOT/"audit.py"),str(ROOT/"example-index.json"),str(ROOT/("example-"+name))]
            got=subprocess.run(cmd,capture_output=True,text=True,check=False)
            self.assertEqual(got.returncode,code)
            self.assertEqual(json.loads(got.stdout)["status"],status)
            self.assertEqual(got.stderr,"")

if __name__ == "__main__":
    unittest.main()
