import copy
import unittest
from scripts.validate_scoped_review import inputs,check,check_scoped_return,entry_sha,reconcile,PARENT

class ScopedTests(unittest.TestCase):
    def setUp(self):
        self.data,self.old,self.corpus,self.index=inputs()
    def reject(self,fn):
        p=copy.deepcopy(self.data);fn(p)
        with self.assertRaises(ValueError):check(p,self.old,self.corpus,self.index)
    def test_inventory(self):
        s=check(self.data,self.old,self.corpus,self.index)
        self.assertEqual(s["newly_located"],16)
        self.assertEqual(s["first_batch_terms"],10)
        self.assertEqual(s["definitions_approved"],0)
    def test_overlay_definition(self):self.reject(lambda p:p["evidence_overlay"][0].update(definition="Changed"))
    def test_missing_locator(self):self.reject(lambda p:p["evidence_overlay"][0]["evidence"][0].update(locator=""))
    def test_coverage_overclaim(self):self.reject(lambda p:next(x for x in p["evidence_overlay"] if x["combined_status"]=="direct_partial").update(combined_status="direct_core"))
    def test_fake_review(self):self.reject(lambda p:p["receipt"].update(independent_return_status="received"))
    def test_publication(self):self.reject(lambda p:p["receipt"].update(publication_authorized=True))
    def test_example_flag(self):self.reject(lambda p:p["first_batch"]["entries"][0].update(candidate_example="Changed example"))
    def test_owner_admission(self):self.reject(lambda p:p["first_batch"]["entries"][0].update(owner_decision="approved"))
    def test_rights(self):self.reject(lambda p:p["first_batch"]["entries"][0].update(rights_status="approved"))
    def test_actual_return_requires_new_change(self):
        i=copy.deepcopy(self.index);i["scoped_returns"].append({"fixture":True})
        with self.assertRaises(ValueError):check(self.data,self.old,self.corpus,i)
    def test_entry_digest_changes(self):
        e=copy.deepcopy(self.data["first_batch"]["entries"][0]);old=entry_sha(e);e["candidate_example"]="different"
        self.assertNotEqual(entry_sha(e),old)
    def fixture(self,name="synthetic A",decision="accept_candidate"):
        # Synthetic tests exercise structural logic only, never actual review.
        es=self.data["first_batch"]["entries"];e=es[0]
        return {"schema_version":"0.1","parent_commit":PARENT,"packet_commit":"1"*40,"packet_blob":"2"*40,"batch_id":"MECH-KIN-001","reviewer":{"type":"model","identity":name,"version":"test fixture","independence_disclosure":"synthetic"},"review_date":"2026-12-22","reviewed":[{"entry_id":e["entry_id"],"entry_sha256":entry_sha(e),"disposition":decision,"alias_disposition":decision,"example_disposition":decision,"rationale":"Synthetic only","evidence":[{"url":"https://example.org","version":"fixture","locator":"fixture","access":"direct_html","assessment":"synthetic"}],"proposed_revision":"Synthetic correction" if decision=="revise" else None}],"unreviewed_ids":[x["entry_id"] for x in es[1:]],"publication_authorized":False}
    def retreject(self,fn):
        r=self.fixture();fn(r)
        with self.assertRaises(ValueError):check_scoped_return(r,self.data,"1"*40,"2"*40)
    def test_stale_packet(self):self.retreject(lambda r:r.update(packet_commit="3"*40))
    def test_stale_entry(self):self.retreject(lambda r:r["reviewed"][0].update(entry_sha256="0"*64))
    def test_overlap(self):self.retreject(lambda r:r["unreviewed_ids"].append("D-G001"))
    def test_missing_review(self):self.retreject(lambda r:r["unreviewed_ids"].pop())
    def test_no_direct_evidence(self):self.retreject(lambda r:r["reviewed"][0]["evidence"][0].update(access="indexed_abstract"))
    def test_alias_or_example_revision(self):self.retreject(lambda r:r["reviewed"][0].update(alias_disposition="revise"))
    def test_unauthorized_publish(self):self.retreject(lambda r:r.update(publication_authorized=True))
    def test_empty_returns(self):
        self.assertEqual({x["state"] for x in reconcile([],self.data,"1"*40,"2"*40)},{"unreviewed"})
    def test_unanimity_is_not_admission(self):
        r=reconcile([self.fixture(),self.fixture("synthetic B")],self.data,"1"*40,"2"*40)[0]
        self.assertEqual(r["state"],"adjudication_required");self.assertFalse(r["owner_admission"]);self.assertFalse(r["publication_authorized"])
    def test_dissent(self):
        self.assertEqual(reconcile([self.fixture(),self.fixture("synthetic B","hold")],self.data,"1"*40,"2"*40)[0]["state"],"disputed")
    def test_revision(self):
        self.assertEqual(reconcile([self.fixture(decision="revise")],self.data,"1"*40,"2"*40)[0]["state"],"revision_required")
    def test_conflicting_revisions(self):
        a=self.fixture(decision="revise");b=self.fixture("synthetic B","revise");b["reviewed"][0]["proposed_revision"]="Other correction"
        self.assertEqual(reconcile([a,b],self.data,"1"*40,"2"*40)[0]["state"],"disputed")
    def test_duplicate_reviewer(self):
        with self.assertRaises(ValueError):reconcile([self.fixture(),self.fixture()],self.data,"1"*40,"2"*40)
