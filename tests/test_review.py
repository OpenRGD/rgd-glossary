import copy
import unittest
from scripts.validate_review import inputs, check, check_edges

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.base, self.review, self.contract = inputs()
    def reject(self, mutate):
        r = copy.deepcopy(self.review)
        mutate(r)
        with self.assertRaises(ValueError):
            check(self.base, r, self.contract)
    def edge(self, subject, predicate, object, id="P999"):
        e = copy.deepcopy(self.review["edges"][0])
        e.update(id=id, subject=subject, predicate=predicate, object=object)
        return e
    def test_candidate(self):
        result = check(self.base, self.review, self.contract)
        self.assertEqual(result["terms"],100)
        self.assertEqual(result["sources"],50)
        self.assertFalse(result["publication_authorized"])
    def test_missing_term(self):
        self.reject(lambda r:r["terms"].pop())
    def test_missing_source(self):
        self.reject(lambda r:r["sources"].pop())
    def test_reference_overclaim(self):
        self.reject(lambda r:r["sources"][35].update(access_status="direct"))
    def test_unreviewed_claim(self):
        self.reject(lambda r:r["terms"][0].update(human_review="approved"))
    def test_unreviewed_publication(self):
        self.reject(lambda r:r["receipt"].update(publication_authorized=True))
    def test_original_source_changed(self):
        self.reject(lambda r:r["sources"][0].update(original_url="https://example.org/"))
    def test_identity_change(self):
        self.reject(lambda r:r["terms"][0].update(term="New label"))
    def test_untracked_edit(self):
        self.reject(lambda r:r["terms"][0].update(candidate_definition="Edited"))
    def test_edge_admission(self):
        self.reject(lambda r:r["edges"][0].update(admitted=True))
    def test_endpoint_type(self):
        self.reject(lambda r:r["edges"][0].update(object="R001"))
    def test_self_relation(self):
        self.reject(lambda r:r["edges"][0].update(object="G016"))
    def test_reserved_relation(self):
        self.reject(lambda r:r["edges"][0].update(predicate="implemented_by"))
    def test_support_target(self):
        self.reject(lambda r:r["edges"][-1].update(object="R001"))
    def test_missing_locator(self):
        self.reject(lambda r:r["edges"][0]["evidence"][0].update(locator=""))
    def check_extra(self, *edges):
        definitions={t["id"] for t in self.base["terms"]}
        refs={r["id"] for r in self.base["references"]}
        with self.assertRaises(ValueError):
            check_edges(self.review["edges"]+list(edges), definitions, refs, self.contract)
    def test_inverse_duplicate(self):
        self.check_extra(self.edge("G014","broader_than","G016"))
    def test_symmetric_duplicate(self):
        self.check_extra(self.edge("G009","contrasts_with","G008"))
    def test_cycle(self):
        self.check_extra(self.edge("G014","narrower_than","G016"))
    def test_skos_transitive_conflict(self):
        self.check_extra(self.edge("G014","narrower_than","G019"),self.edge("G016","related_to","G019","P998"))
    def test_unverified_route(self):
        self.reject(lambda r:r["canonical_routes"][1].update(status="observed_live"))
