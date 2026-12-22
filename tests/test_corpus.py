import copy
import unittest
from scripts.validate import load, validate

class FrozenCorpusTests(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def test_baseline(self):
        self.assertEqual(validate(self.data)["undirected_pairs"], 202)

    def rejected(self, edit, frozen=False):
        data = copy.deepcopy(self.data)
        edit(data)
        with self.assertRaises(ValueError):
            validate(data, frozen=frozen)

    def test_duplicate_identity(self):
        self.rejected(lambda d: d["terms"][1].update(id="G001"))

    def test_dangling_relation(self):
        self.rejected(lambda d: d["terms"][0]["related_ids"].__setitem__(0, "G999"))

    def test_self_relation(self):
        self.rejected(lambda d: d["terms"][0]["related_ids"].__setitem__(0, "G001"))

    def test_asymmetric_relation(self):
        self.rejected(lambda d: d["terms"][0]["related_ids"].pop())

    def test_duplicate_relation(self):
        self.rejected(lambda d: d["terms"][0]["related_ids"].append("G002"))

    def test_dangling_reference(self):
        self.rejected(lambda d: d["terms"][0]["reference_ids"].__setitem__(0, "R999"))

    def test_missing_reference(self):
        self.rejected(lambda d: d["terms"][0]["reference_ids"].clear())

    def test_untracked_text_change(self):
        self.rejected(lambda d: d["terms"][0].update(definition="Changed definition"), frozen=True)
