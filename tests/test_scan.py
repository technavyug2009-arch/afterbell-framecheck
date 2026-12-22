import unittest
from afterbell_framecheck.scan import analyze_frames

class ScanTests(unittest.TestCase):
    def setUp(self):
        self.n=120
        self.stamps=[i/24 for i in range(self.n)]
        self.end=5.0
    def frame(self,i):
        x=bytearray([105]*128)
        a=i % 100
        x[a:a+8]=bytes([190]*8)
        return bytes(x)
    def scan(self,x):
        return analyze_frames(x,self.stamps,end_time=self.end)
    def test_short_dark_flash(self):
        x=[self.frame(i) for i in range(self.n)]
        x[24]=bytes(128)
        result=self.scan(x)
        item=next(r for r in result if r["kind"]=="possible_dark_flash")
        self.assertEqual(item["first_frame"],24)
        self.assertEqual(item["frames"],1)
        self.assertEqual(item["start_seconds"],1.0)
    def test_freeze(self):
        x=[self.frame(i) for i in range(self.n)]
        x[48:84]=[x[48]]*36
        result=self.scan(x)
        item=next(r for r in result if r["kind"]=="possible_freeze")
        self.assertEqual(item["first_frame"],48)
        self.assertGreaterEqual(item["end_seconds"]-item["start_seconds"],1.25)
    def test_black_intro_not_flash(self):
        x=[bytes(128)]*24+[self.frame(i) for i in range(24,self.n)]
        self.assertNotIn("possible_dark_flash",[r["kind"] for r in self.scan(x)])
        self.assertIn("dark_span",[r["kind"] for r in self.scan(x)])
    def test_vfr_timing(self):
        x=[self.frame(i) for i in range(10)]
        x[4]=bytes(128)
        ts=[0,.04,.08,.12,.16,.24,.28,.33,.40,.44]
        item=next(r for r in analyze_frames(x,ts,end_time=.48) if r["kind"]=="possible_dark_flash")
        self.assertEqual(item["start_seconds"],.16)
        self.assertEqual(item["end_seconds"],.24)
    def test_no_false_flags_for_motion(self):
        self.assertEqual(self.scan([self.frame(i) for i in range(self.n)]),[])
    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            analyze_frames([b"\0"]*4,[0,.1,.1,.2])

if __name__ == "__main__":
    unittest.main()
