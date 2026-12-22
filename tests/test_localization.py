import copy
import unittest
from scripts.validate_localization import load_registry,validate_registry,assess,digest,check
class LocalizationTests(unittest.TestCase):
    def setUp(self):
        self.reg=load_registry()
        # Synthetic fixtures only, not actual glossary definitions, reviewer returns or owner decisions.
        self.source={"concept_id":"G999","revision_sha256":"a"*64,"status":"approved","reference_ids":["R999"]}
        self.r={"concept_id":"G999","source_revision_sha256":"a"*64,"locale":"it","preferred_label":"Esempio","aliases":["Voce campione"],"definition":"Test","example":"Test","limitations":"Test","reference_ids":["R999"],"translator":"synthetic translator","translation_revision_sha256":"","status":"reviewed","reviews":[],"rights_status":"cleared_candidate","owner_admission":False,"publication_authorized":False}
        self.r["translation_revision_sha256"]=digest(self.r)
        for role in ("linguistic","scientific"):
            self.r["reviews"].append({"reviewer":"synthetic "+role,"role":role,"translation_revision_sha256":self.r["translation_revision_sha256"],"source_revision_sha256":self.r["source_revision_sha256"],"disposition":"accept_candidate","evidence_note":"synthetic only"})
    def assess(self):return assess(self.r,self.source,self.reg)
    def reject(self):
        with self.assertRaises(ValueError):self.assess()
    def test_inventory(self):self.assertEqual(check()["planned_locales"],13)
    def test_consensus_not_publication(self):
        x=self.assess();self.assertEqual(x["state"],"owner_adjudication_required");self.assertFalse(x["delivery_authorized"])
    def test_source_revision_changed(self):
        self.source["revision_sha256"]="b"*64;self.assertEqual(self.assess()["state"],"stale")
    def test_unapproved_source(self):
        self.source["status"]="draft";self.assertEqual(self.assess()["state"],"source_not_approved")
    def test_edited_translation(self):
        self.r["definition"]="Changed";self.reject()
    def test_review_stale_after_rehash(self):
        self.r["definition"]="Changed";self.r["translation_revision_sha256"]=digest(self.r);self.reject()
    def test_reference_identity(self):
        self.r["reference_ids"]=["R998"];self.r["translation_revision_sha256"]=digest(self.r);self.reject()
    def test_same_reviewer(self):
        self.r["reviews"][1]["reviewer"]=self.r["reviews"][0]["reviewer"];self.reject()
    def test_self_review(self):
        self.r["reviews"][0]["reviewer"]=self.r["translator"];self.reject()
    def test_disagreement(self):
        self.r["reviews"][0]["disposition"]="hold";self.assertEqual(self.assess()["state"],"review_disputed_or_held")
    def test_missing_role(self):
        self.r["reviews"].pop();self.assertEqual(self.assess()["state"],"review_pending")
    def test_rights_pending(self):
        self.r["rights_status"]="pending";self.assertEqual(self.assess()["state"],"rights_pending")
    def test_owner_admission_not_supported(self):
        self.r["owner_admission"]=True;self.reject()
    def test_publish_not_supported(self):
        self.r["publication_authorized"]=True;self.reject()
    def test_english_not_translation(self):
        self.r["locale"]="en";self.r["translation_revision_sha256"]=digest(self.r);self.reject()
    def test_duplicate_alias(self):
        self.r["aliases"].append("ESEMPIO");self.r["translation_revision_sha256"]=digest(self.r);self.reject()
    def test_rtl(self):
        next(x for x in self.reg["locales"] if x["tag"]=="ar")["direction"]="ltr";self.reject()
    def test_indexing_not_supported(self):
        self.reg["locales"][0]["indexing_authorized"]=True;self.reject()
    def test_withdrawn(self):
        self.r["status"]="withdrawn";self.assertEqual(self.assess()["state"],"withdrawn")
