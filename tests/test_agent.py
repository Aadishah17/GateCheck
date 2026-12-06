import shutil, unittest
from pathlib import Path
from agent import analyze, tesseract_binary

ROOT=Path(__file__).resolve().parents[1]
BASE=dict(po="GC-1042",line=3,item="HX-480A",quantity=12,location="B-04")
TEXT="PO: GC-1042\nITEM: HX-480A\nQTY: 12\nBAY: B-04"

class Compare(unittest.TestCase):
    def test_matches(self):
        r=analyze(BASE,transcription=TEXT)
        self.assertEqual(r["decision"],"MATCH")
        self.assertIn("before signing",r["next_action"])
        self.assertIsNone(r["decision_confidence"])
    def test_short(self):
        r=analyze(BASE,transcription=TEXT.replace("QTY: 12","QTY: 9"))
        self.assertEqual(r["decision"],"HOLD")
        self.assertIn("Recount",r["next_action"])
    def test_unknown_data(self):
        order=dict(po="NEW-12",line=19,item="QX-720",quantity=8,location="C-25")
        r=analyze(order,transcription="PO: NEW-12\nITEM: QX-720\nQTY: 8\nBAY: C-25")
        self.assertEqual(r["decision"],"MATCH")
        self.assertEqual(r["po_reference"],"NEW-12 / line 19")
    def test_missing(self):
        self.assertEqual(analyze(BASE,transcription=TEXT.rsplit("\n",1)[0])["decision"],"REVIEW")
    def test_conflicting(self):
        r=analyze(BASE,transcription=TEXT+"\nQTY: 99")
        q=next(x for x in r["checks"] if x["field"]=="quantity")
        self.assertEqual(r["decision"],"REVIEW")
        self.assertIsNone(q["observed"])
        self.assertEqual([c["value"] for c in q["evidence"]],[12,99])
    def test_invalid_inputs(self):
        for args in [{},{"photo":b"not an image"},{"transcription":TEXT,"photo":b"x"}]:
            with self.subTest(args=args),self.assertRaises(ValueError): analyze(BASE,**args)
        with self.assertRaises(ValueError): analyze(dict(BASE,quantity=True),transcription=TEXT)

    @unittest.skipUnless(shutil.which(tesseract_binary()),"requires Tesseract")
    def test_ocr_fixtures(self):
        for name,decision in [("match","MATCH"),("short","HOLD"),("wrong","HOLD"),("ambiguous","REVIEW")]:
            with self.subTest(name=name):
                r=analyze(BASE,photo=(ROOT/"fixtures"/f"{name}.png").read_bytes())
                self.assertEqual(r["decision"],decision)
                self.assertTrue(r["checks"][0]["evidence"][0]["photo_box_px"])
                self.assertEqual(r["external_model_cost_usd"],0)
