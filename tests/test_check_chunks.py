import process_guard  # noqa: F401  first, so it guards every process the tests below start
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_chunks  # noqa: E402

SOURCE = "# Chapter 1\n\nTai ran.\n\n![](images/a.jpg)\n\nShe smiled.\n"
GOOD = "# บทที่ 1\n\nไทวิ่ง\n\n![](images/a.jpg)\n\nเธอยิ้ม\n"
META = '{"schema_version": 1}'


def term(term_id, source, target, aliases=()):
    return {"id": term_id, "source": source, "target": target, "category": "person",
            "aliases": list(aliases), "gender": "unknown", "confidence": "high",
            "frequency": 0, "evidence_refs": [], "notes": ""}


class CheckChunksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.dir / name).write_text(text, encoding="utf-8")

    def chunk(self, n, output=GOOD, meta=True, source=SOURCE):
        self.write(f"chunk{n:04d}.md", source)
        if output is not None:
            self.write(f"output_chunk{n:04d}.md", output)
        if meta:
            self.write(f"output_chunk{n:04d}.meta.json", META)

    def test_a_faithful_translation_passes_without_warnings(self):
        self.chunk(1)
        report = check_chunks.check_chunks(str(self.dir), ["chunk0001"])
        self.assertEqual((report["passed"], report["failed"], report["warnings"]), (["chunk0001"], {}, {}))

    def test_dropped_merged_missing_and_unfinished_chunks_fail(self):
        self.chunk(1, output="# บทที่ 1\n\nไทวิ่ง\n\n![](images/a.jpg)\n")      # last paragraph dropped
        self.chunk(2, output="# บทที่ 1 ไทวิ่ง\n\n![](images/a.jpg)\n\nเธอยิ้ม\n")  # heading merged
        self.chunk(3, output=None, meta=False)
        self.chunk(4, meta=False)
        self.chunk(5, output="  \n")
        report = check_chunks.check_chunks(str(self.dir), [f"chunk{n:04d}" for n in range(1, 6)])
        self.assertEqual(report["passed"], [])
        self.assertIn("source 4, translation 3; text was dropped or merged", report["failed"]["chunk0001"][0])
        self.assertIn("translation 3", report["failed"]["chunk0002"][0])
        self.assertEqual(report["failed"]["chunk0003"], ["no translation yet"])
        self.assertIn("no meta file", report["failed"]["chunk0004"][0])
        self.assertEqual(report["failed"]["chunk0005"], ["translation is empty"])

    def test_leftovers_and_missing_terms_warn_but_pass(self):
        self.chunk(1, output="# บทที่ 1\n\n「ไท」はwalked away from the old gate and did not look back\n\n"
                             "![](images/a.jpg)\n\nเธอยิ้ม。\n")
        self.write("glossary.json", json.dumps({"version": 2, "terms": [
            term("tai", "Tai", "ไท"), term("saika", "Saika", "ไซกะ"), term("ren", "Ren", "เร็น", ["She"])]}))
        report = check_chunks.check_chunks(str(self.dir), ["chunk0001"])
        self.assertEqual(report["passed"], ["chunk0001"])
        warnings = report["warnings"]["chunk0001"]
        self.assertIn("kana on line 3", warnings)
        self.assertIn("English sentence on line 3", warnings)
        self.assertIn("Japanese punctuation on line 3, 7", warnings)
        self.assertIn("term 'Ren': 'เร็น' is not in the translation", warnings)
        self.assertFalse(any("Saika" in w or "'Tai'" in w for w in warnings))

    def test_image_lines_and_short_latin_do_not_warn(self):
        self.chunk(1, output="# บทที่ 1\n\nไทมี HP 20 MP 5\n\n![](images/a.jpg)\n\nเธอยิ้ม\n")
        self.assertEqual(check_chunks.check_chunks(str(self.dir), ["chunk0001"])["warnings"], {})

    def run_main(self, *args, stdin=""):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["check_chunks.py", str(self.dir), *args]), \
                mock.patch.object(sys, "stdin", io.StringIO(stdin)), redirect_stdout(out):
            check_chunks.main()
        return json.loads(out.getvalue())

    def test_main_writes_the_passing_ids_for_record(self):
        self.chunk(1)
        self.chunk(2, output=None, meta=False)
        self.chunk(3)
        report = self.run_main(stdin="chunk0001\nchunk0002\n")
        self.assertEqual(report["record_ids_written"], 1)
        self.assertEqual((self.dir / "record_ids.txt").read_text(encoding="utf-8"), "chunk0001\n")
        report = self.run_main("--all")
        self.assertEqual(report["checked"], 3)
        self.assertEqual((self.dir / "record_ids.txt").read_text(encoding="utf-8"), "chunk0001\nchunk0003\n")

    def test_main_refuses_a_bad_id(self):
        with self.assertRaises(SystemExit), mock.patch("sys.stderr", io.StringIO()):
            self.run_main(stdin="chunk0001; rm -rf ~\n")
        self.assertFalse((self.dir / "record_ids.txt").exists())


if __name__ == "__main__":
    unittest.main()
