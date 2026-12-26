import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from voynich import (  # noqa: E402
    clean_text, corpus_stats, gen_copy_modify, length_correlation,
    parse_ivtff, split_words,
)

ROOT = Path(__file__).resolve().parent.parent


class TestParse(unittest.TestCase):
    def test_clean_resolves_markup(self):
        self.assertEqual(clean_text("<%>fachys.ykal.[cth:oto]res<!@254;>"), "fachys.ykal.cthres")
        self.assertEqual(split_words("daiin,shos.chol"), ["daiin", "shos", "chol"])

    def test_parse_real_file(self):
        lines = parse_ivtff(ROOT / "data" / "raw" / "ZL3b-n.txt", "ZL3b")
        self.assertGreater(len(lines), 5000)
        first = lines[0]
        self.assertEqual(first.locus, "f1r.1")
        self.assertEqual(first.words[0], "fachys")
        self.assertEqual(first.page_meta.get("L"), "A")


class TestStats(unittest.TestCase):
    def test_stats_sane(self):
        s = corpus_stats(["daiin", "chol", "daiin", "shos"])
        self.assertEqual(s["tokens"], 4)
        self.assertEqual(s["types"], 3)

    def test_length_correlation(self):
        r = length_correlation([["a", "bb", "ccc"], ["dddd", "eeeee"]])
        self.assertGreater(r["inside_line_r"], 0.9)

    def test_copy_modify_length(self):
        rng = random.Random(1)
        out = gen_copy_modify(["daiin", "chol", "shody"], 50, rng)
        self.assertEqual(len(out), 50)
        self.assertTrue(all(out))


if __name__ == "__main__":
    unittest.main()
