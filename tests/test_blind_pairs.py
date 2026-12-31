import json
import runpy
import tempfile
import unittest
from pathlib import Path

api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "evals" / "blind_pairs.py"))


class AnonymousReading(unittest.TestCase):
    def setUp(self):
        self.rows = [{"id": "secret-%d" % i, "a": "甲%d，\n下一行" % i, "b": "乙%d。" % i,
                      "notes": "private"} for i in range(7)]
        self.rows[2]["b"] = self.rows[2]["a"]

    def test_balanced_and_reversible(self):
        orders = api["prepare"](self.rows, 73)
        self.assertEqual(orders, api["prepare"](self.rows, 73))
        first_reads = []
        for first, second, key in orders:
            self.assertEqual(len(first), len(self.rows))
            self.assertNotIn("secret", json.dumps([first, second]))
            self.assertNotIn("private", json.dumps([first, second]))
            at_left = {}
            for x, y in zip(first, second):
                self.assertEqual(x["id"], y["id"])
                ref = key[x["id"]]
                at_left[ref["id"]] = ref["first"]
                row = next(r for r in self.rows if r["id"] == ref["id"])
                self.assertEqual(x["text"], row[ref["first"]])
                other = row["b" if ref["first"] == "a" else "a"]
                self.assertEqual(y["text"], None if x["text"] == other else other)
            self.assertIn(list(at_left.values()).count("b"), (3, 4))
            first_reads.append(at_left)
        self.assertEqual(list(first_reads[0]), list(reversed(first_reads[1])))
        self.assertTrue(all(first_reads[0][k] != v for k, v in first_reads[1].items()))

    def test_distinct_layout_and_punctuation(self):
        for difference in ["好。\n来", "好。 来", "好，来"]:
            orders = api["prepare"]([{"id": "x", "a": "好。来", "b": difference}], 91)
            self.assertIsNotNone(orders[0][1][0]["text"])

    def test_bad_inputs(self):
        for invalid in [[], {}, ["oops"], self.rows * 2, [{"id": "x", "a": " ", "b": "b"}]]:
            with self.assertRaises(ValueError):
                api["prepare"](invalid, 42)

    def test_file_isolation_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "委托.json"
            src.write_text(json.dumps(self.rows), encoding="utf8")
            out = Path(tmp) / "独立 文件"
            api["build"](src, out, 87)
            with self.assertRaises(FileExistsError):
                api["build"](src, out)
            for folder in ("reader1", "reader2"):
                self.assertEqual({p.name for p in (out / folder).iterdir()}, {"first.json", "second.json"})
            self.assertEqual(json.loads((out / "private.json").read_text(encoding="utf8"))["seed"], 87)
