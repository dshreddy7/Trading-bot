import json
import tempfile
import unittest
from pathlib import Path
from quantlab.cli import main, read_bars


class CLITests(unittest.TestCase):
    def test_demo_writes_audit(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "result"
            self.assertEqual(main(["--data","examples/synthetic_bars.csv","--out",str(out)]),0)
            summary = json.loads((out/"summary.json").read_text())
            events = [json.loads(x) for x in (out/"audit.jsonl").read_text().splitlines()]
            self.assertEqual(summary["mode"],"simulation_only")
            self.assertEqual(summary["paper_fills"],len([e for e in events if e["type"]=="paper_fill"]))
            self.assertEqual([e["seq"] for e in events],list(range(1,len(events)+1)))

    def test_bad_csv_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"bad.csv"
            p.write_text("timestamp,open,close\n2020-01-01,0,2\n")
            with self.assertRaisesRegex(ValueError,"line 2"):
                read_bars(p)

if __name__ == "__main__":
    unittest.main()
