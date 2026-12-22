import copy
import unittest
from scripts.validate_claim_evidence import inputs,check,check_return,universe,PARENT

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.packet,self.prior,self.corpus=inputs()
    def reject(self,fn):
        p=copy.deepcopy(self.packet);fn(p)
        with self.assertRaises(ValueError):
            check(p,self.prior,self.corpus)
    def test_inventory(self):
        s=check(self.packet,self.prior,self.corpus)
        self.assertEqual(s["terms"],100)
        self.assertEqual(s["approved_terms"],0)
        self.assertEqual(s["routes"],6)
    def test_missing_claim(self):self.reject(lambda p:p["claims"].pop())
    def test_changed_definition(self):self.reject(lambda p:p["claims"][0].update(definition="Changed"))
    def test_changed_hold(self):self.reject(lambda p:p["claims"][19].update(prior_disposition="retain_candidate"))
    def test_fake_independent(self):self.reject(lambda p:p["receipt"].update(independent_review_status="received"))
    def test_publish(self):self.reject(lambda p:p["receipt"].update(publication_authorized=True))
    def test_supplemental_admission(self):self.reject(lambda p:p["supplemental_sources"][0].update(canonical_reference_admitted=True))
    def test_indexed_as_direct(self):self.reject(lambda p:p["claims"][74]["evidence"][0].update(access="direct_html"))
    def test_unlocated_as_direct(self):self.reject(lambda p:next(x for x in p["claims"] if not x["evidence"]).update(evidence_status="direct_core"))
    def test_missing_locator(self):self.reject(lambda p:p["claims"][0]["evidence"][0].update(locator=""))
    def test_example_promotion(self):self.reject(lambda p:p["claims"][0].update(example_review="approved"))
    def test_edge_admission(self):self.reject(lambda p:p["edge_reviews"][0].update(admitted=True))
    def test_edge_binding(self):self.reject(lambda p:p["edge_reviews"][-1].update(claim_ids=["D-G073"]))
    def test_canonical_admission(self):self.reject(lambda p:p["authority_routes"][0].update(canonical_admitted=True))
    def test_canonical_metadata_overclaim(self):self.reject(lambda p:p["authority_routes"][0].update(hosted_canonical_verified=True))
    def test_unverified_live(self):self.reject(lambda p:p["authority_routes"][4].update(live_observation="content_observed"))
    def test_route_changed(self):self.reject(lambda p:p["authority_routes"][0].update(route="https://openrgd.org/glossary/vla"))
    def fixture(self):
        # Synthetic return exercises syntax only. Never persist as real review.
        claim="D-G020"
        return {"schema_version":"0.1","parent_commit":PARENT,"packet_commit":"1"*40,"packet_blob":"2"*40,"reviewer":{"type":"model","identity":"synthetic fixture","version":"fixture","independence_disclosure":"test only"},"review_date":"2026-12-22","reviewed":[{"id":claim,"disposition":"hold","finding":"Synthetic hold","rationale":"Fixture","scope":"definition","evidence":[],"proposed_revision":None}],"unreviewed_ids":sorted(universe(self.packet)-{claim}),"publication_authorized":False}
    def retreject(self,fn):
        p=self.fixture();fn(p)
        with self.assertRaises(ValueError):check_return(p,self.packet,"1"*40,"2"*40)
    def test_return_is_not_admission(self):
        self.assertTrue(check_return(self.fixture(),self.packet,"1"*40,"2"*40)["adjudication_required"])
    def test_return_revision(self):self.retreject(lambda p:p.update(packet_commit="3"*40))
    def test_return_overlap(self):self.retreject(lambda p:p["unreviewed_ids"].append("D-G020"))
    def test_return_gap(self):self.retreject(lambda p:p["unreviewed_ids"].pop())
    def test_return_no_reviewer(self):self.retreject(lambda p:p["reviewer"].update(identity=""))
    def test_return_no_revision(self):self.retreject(lambda p:p["reviewed"][0].update(disposition="revise"))
    def test_return_index_only(self):
        self.retreject(lambda p:p["reviewed"][0].update(disposition="accept_candidate",evidence=[{"url":"https://example.org","version":"v1","locator":"Abstract","access":"indexed_abstract","assessment":"Fixture"}]))
    def test_return_no_publication(self):self.retreject(lambda p:p.update(publication_authorized=True))
