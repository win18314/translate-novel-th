import process_guard  # noqa: F401  first, so it guards every process the tests below start
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import prepare_tasks  # noqa: E402
from test_check_chunks import term  # noqa: E402

SETTINGS = {"source_lang": "ja", "novel_type": "ln", "honorifics": "keep",
            "translator_mode": "standard", "review": "off"}


class PrepareTasksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.write("translation_settings.json", json.dumps(SETTINGS))
        self.write("chunk0001.md", "ไทกับ{TERM_TABLE}\n\nTai ran.\n")
        self.write("chunk0002.md", "Saika smiled.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.dir / name).write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.dir / name).read_text(encoding="utf-8")

    def test_task_file_holds_the_filled_prompt_and_nothing_left_to_fill(self):
        self.write("glossary.json", json.dumps({"version": 2, "terms": [term("tai", "Tai", "ไท")]}))
        self.write("characters.md", "ไท: ผม, ครับ")
        result = prepare_tasks.prepare(str(self.dir), ["chunk0001"])
        task = result["tasks"][0]
        self.assertEqual((task["tier"], task["effort"], task["claude_model"]), ("mid", "medium", "sonnet"))
        base = os.path.abspath(self.dir)
        self.assertEqual(task["task_file"], os.path.join(base, "task_chunk0001.md"))
        text = Path(task["task_file"]).read_text(encoding="utf-8")
        self.assertIn("from Japanese into Thai", text)
        self.assertIn("| Tai |  | ไท |", text)
        self.assertIn("ไท: ผม, ครับ", text)
        self.assertIn("Next chunk excerpt (chunk0002.md", text)
        self.assertIn("Honorifics (keep)", text)
        self.assertIn("at most 200 characters", text)
        self.assertNotIn("[[", text)
        self.assertNotIn("16. The user's instructions", text)
        self.assertNotIn("Series context", text)
        for placeholder in ("{SOURCE_LANGUAGE}", "{NOVEL_TYPE}", "{CHARACTER_SHEET}", "{SERIES_CONTEXT}", "{CHUNK_FILE}"):
            self.assertNotIn(placeholder, text)
        self.assertTrue(text.startswith(f"Translate the file `{os.path.join(base, 'chunk0001.md')}`"))
        self.assertIn("<task_file>", result["spawn_prompt"])

    def test_optional_parts_and_quality_mode(self):
        self.write("translation_settings.json", json.dumps(dict(SETTINGS, translator_mode="quality",
                                                                 source_lang="en", novel_type="wn")))
        self.write("custom_instructions.md", "Keep the {NEIGHBOR_CONTEXT} joke.")
        self.write("context.md", "เล่ม 1: ไทช่วยเมืองหลวงไว้และคง {TERM_TABLE} ไว้เหมือนเดิม")
        task = prepare_tasks.prepare(str(self.dir), ["chunk0002"])["tasks"][0]
        self.assertEqual((task["tier"], task["effort"], task["claude_model"]), ("top", "medium", "opus"))
        text = self.read("task_chunk0002.md")
        self.assertIn("part of a web novel from English", text)
        self.assertIn("Keep the {NEIGHBOR_CONTEXT} joke.", text)
        self.assertIn("Series context (read-only:", text)
        self.assertIn("เล่ม 1: ไทช่วยเมืองหลวงไว้และคง {TERM_TABLE} ไว้เหมือนเดิม", text)
        self.assertNotIn("17. Terms", text)
        self.assertIn("(none yet)", text)
        self.assertIn("Previous chunk excerpt", text)

    def test_book_text_with_brace_patterns_is_not_filled_again(self):
        self.write("chunk0002.md", "x\n")
        prepare_tasks.prepare(str(self.dir), ["chunk0002"])
        self.assertIn("ไทกับ{TERM_TABLE}", self.read("task_chunk0002.md"))

    def test_review_tasks_carry_the_problems_found(self):
        self.write("output_chunk0001.md", "ไทวิ่ง\n")
        self.write("context.md", "เล่ม 1: ไทเป็นอัศวินฝึกหัด")
        task = prepare_tasks.prepare(str(self.dir), ["chunk0001"], review=True)["tasks"][0]
        self.assertEqual((task["tier"], task["effort"], task["claude_model"]), ("top", "high", "opus"))
        text = self.read("review_chunk0001.md")
        self.assertIn("- no meta file", text)
        self.assertIn("- paragraphs: source 2, translation 1", text)
        self.assertIn("review_chunk0001.txt", text)
        self.assertIn("Series context (read-only):", text)
        self.assertIn("เล่ม 1: ไทเป็นอัศวินฝึกหัด", text)
        self.assertNotIn("[[", text)

    def test_bad_or_missing_settings_are_refused(self):
        (self.dir / "translation_settings.json").unlink()
        with self.assertRaisesRegex(ValueError, "translation_settings.json not found"):
            prepare_tasks.prepare(str(self.dir), ["chunk0001"])
        self.write("translation_settings.json", json.dumps(dict(SETTINGS, translator_mode="haiku")))
        with self.assertRaisesRegex(ValueError, "translator_mode must be one of"):
            prepare_tasks.prepare(str(self.dir), ["chunk0001"])
        self.assertFalse((self.dir / "task_chunk0001.md").exists())


if __name__ == "__main__":
    unittest.main()
