"""Offline structural checks; no scientific or publication authority."""
import json
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
from scripts.validate import load, validate, require

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def inputs():
    return load(), read("review/01c.json"), read("contracts/semantic-contract.v0.1.json")

def https(url):
    return isinstance(url, str) and urlsplit(url).scheme == "https" and bool(urlsplit(url).hostname)

def check_edges(edges, definitions, refs, contract):
    types = contract["relation_types"]
    require(set(types) == {"related_to", "narrower_than", "broader_than", "contrasts_with", "depends_on", "supported_by"}, "Unexpected relation vocabulary")
    seen, ids, hierarchy, associative = set(), set(), {}, []
    for edge in edges:
        p, a, b = edge["predicate"], edge["subject"], edge["object"]
        require(edge["id"] not in ids, "Duplicate edge ID")
        ids.add(edge["id"])
        require(p in types, "Unknown or reserved relation")
        require(a in definitions and a != b, "Invalid source endpoint or self edge")
        require(b in (refs if p == "supported_by" else definitions), "Invalid target endpoint")
        require(edge["status"] == "proposed" and edge["admitted"] is False, "Unreviewed edge admission")
        require(bool(edge["rationale"].strip()) and bool(edge["evidence"]), "Missing rationale/evidence")
        for ev in edge["evidence"]:
            require(ev["reference_id"] in refs and bool(ev["locator"].strip()) and ev["scope"] == "candidate_relation_rationale", "Invalid evidence")
        if p == "supported_by":
            require(any(ev["reference_id"] == b for ev in edge["evidence"]), "Evidence target mismatch")
        if p == "broader_than":
            a, b, p = b, a, "narrower_than"
        if types[p]["symmetric"]:
            a, b = sorted((a,b))
        key = (a,p,b)
        require(key not in seen, "Duplicate normalized edge")
        seen.add(key)
        if p == "narrower_than":
            hierarchy.setdefault(a,set()).add(b)
        if p == "related_to":
            associative.append((a,b))
    def reachable(a,b):
        visited, todo = set(), list(hierarchy.get(a,()))
        while todo:
            c = todo.pop()
            if c == b:
                return True
            if c not in visited:
                visited.add(c)
                todo.extend(hierarchy.get(c,()))
        return False
    for a in hierarchy:
        require(not reachable(a,a), "Hierarchy cycle")
    for a,b in associative:
        require(not reachable(a,b) and not reachable(b,a), "SKOS related/hierarchy conflict")
    return len(seen)

def check(base, review, contract):
    validate(base)
    require(set(review) == {"receipt","sources","terms","edges","canonical_routes"}, "Review shape")
    receipt = review["receipt"]
    require(receipt["base_commit"] == "f855eb0f4cdcc95892e2613be58a4896046118da" and receipt["milestone"] == "GLOSSARY-01C", "Unpinned baseline")
    require(receipt["status"] == "editorial_candidate" and receipt["publication_authorized"] is False, "Release not authorized")
    require(receipt["human_approved_terms"] == 0 and receipt["approved_edges"] == 0, "Review overclaim")
    require(contract["status"] == "proposed_not_admitted", "Contract admitted without review")
    expected = {t["id"]:t for t in base["terms"]}
    refs = {r["id"]:r for r in base["references"]}
    sources = review["sources"]
    require([s["id"] for s in sources] == list(refs), "Source audit coverage/order")
    access = {"direct","primary_index","secondary_index"}
    for s in sources:
        orig = refs[s["id"]]
        require(s["original_url"] == orig["url"] and s["original_label"] == orig["label"], "Historical reference changed")
        require(s["access_status"] in access and bool(s["observed_title"].strip()), "Invalid source record")
        require(s["scientific_status"] == "not_claim_verified" and s["rights_status"] == "pending" and s["publisher_peer_review_status"] == "not_independently_verified", "Unverified source admitted")
        require(s["evidence_urls"] and all(https(u) for u in s["evidence_urls"]) and s["original_url"] in s["evidence_urls"], "Missing evidence URL")
        require(s["inspection_scope"] == ("landing_metadata_or_documentation_excerpt" if s["access_status"] == "direct" else "indexed_metadata_or_excerpt_only"), "Inconsistent inspection scope")
    require(Counter(s["access_status"] for s in sources) == receipt["source_access_counts"], "Access summary mismatch")
    require({s["id"]:s["access_status"] for s in sources if s["access_status"] != "direct"} == {"R012":"primary_index","R036":"secondary_index","R037":"primary_index"}, "Direct access claims changed")
    terms = review["terms"]
    require([t["id"] for t in terms] == list(expected), "Term review coverage/order")
    for t in terms:
        orig = expected[t["id"]]
        require(t["term"] == orig["term"] and t["reference_ids"] == orig["reference_ids"], "Historical identity/reference changed")
        require(t["editorial_disposition"] in {"retain_candidate","refine_candidate","hold_for_evidence"}, "Unknown disposition")
        require(t["review_scope"] == "AI_assisted_editorial_triage" and t["claim_verification"] == "pending_section_level_evidence" and t["human_review"] == "pending" and t["publication_status"] == "draft_only", "Scientific/publication overclaim")
        require(bool(t["candidate_definition"].strip()) and bool(t["review_note"].strip()), "Empty candidate")
        changed = t["candidate_definition"] != orig["definition"]
        require(t["definition_changed"] is changed, "Candidate revision mismatch")
        require(changed == (t["editorial_disposition"] != "retain_candidate"), "Incorrect disposition")
    require(Counter(t["editorial_disposition"] for t in terms) == receipt["term_disposition_counts"], "Term summary mismatch")
    require(check_edges(review["edges"], expected, refs, contract) == receipt["candidate_edges"], "Edge summary mismatch")
    seen_routes = set()
    for r in review["canonical_routes"]:
        require(r["term_id"] in expected and https(r["route"]) and bool(r["decision"].strip()), "Invalid route decision")
        k = (r["term_id"],r["route"])
        require(k not in seen_routes,"Duplicate route")
        seen_routes.add(k)
        require(r["status"] in {"observed_live","repository_policy_observed_live_unverified","repository_scope_observed_live_unverified","unverified"}, "Invalid route status")
        if r["status"] == "observed_live":
            require(k == ("G072","https://openrgd.org/vla"), "Unverified live route claim")
        elif r["status"].startswith("repository_"):
            require(https(r["evidence"]) and len(r["source_blob"]) == 40, "Missing source provenance")
    return {"sources":len(sources),"source_access":dict(Counter(s["access_status"] for s in sources)),"terms":len(terms),"dispositions":dict(Counter(t["editorial_disposition"] for t in terms)),"candidate_edges":len(review["edges"]),"approved_edges":0,"human_approved_terms":0,"routes":len(review["canonical_routes"]),"publication_authorized":False}

if __name__ == "__main__":
    print(json.dumps(check(*inputs()), sort_keys=True))
