"""Structural evidence/return validation. Never grants scientific or publication authority."""
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from scripts.validate import require

ROOT = Path(__file__).resolve().parents[1]
PARENT = "8d432b31990eb50a4273fab869d0a13a5a31b528"
REVIEW_BLOB = "6a9338b0fbd8c7c28065341a11e6d1bfce1b6994"
CORPUS_BLOB = "1e0f1df02a3d65cc04a606ba61ca5026c5ba3b7e"
PACKET = ROOT / "review/01c1/claim-evidence.json"
PRIOR = ROOT / "review/01c.json"
CORPUS = ROOT / "corpus/01a.json"
HOLD_IDS = {"G020","G058","G075","G076","G088","G096"}

def git_blob(path):
    raw = path.read_bytes()
    return hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def https(url):
    return isinstance(url, str) and urlsplit(url).scheme == "https" and bool(urlsplit(url).hostname)

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def classify(evidence):
    if any(e["access"]=="direct_html" and e["assessment"]=="supports_core" for e in evidence):
        return "direct_core"
    if any(e["access"]=="direct_html" for e in evidence):
        return "direct_partial"
    return "indexed_only" if evidence else "unlocated"

def check(packet, prior, corpus):
    require(set(packet)=={"receipt","supplemental_sources","claims","edge_reviews","authority_routes"},"Packet shape")
    r=packet["receipt"]
    require(r["parent_commit"]==PARENT and r["parent_review_blob"]==REVIEW_BLOB and r["original_corpus_blob"]==CORPUS_BLOB,"Unpinned input")
    require(r["review_mode"]=="author_assisted_evidence_preparation" and r["independent_review_status"]=="not_received" and r["publication_authorized"] is False and r["rights_status"]=="pending","False independent review or publication")
    require(r["milestone"]=="GLOSSARY-01C.1" and r["date"]=="2026-12-22","Receipt identity")
    terms={t["id"]:t for t in prior["terms"]}
    refs={s["id"] for s in corpus["references"]}
    supp=packet["supplemental_sources"]
    sids=[s["id"] for s in supp]
    require(len(sids)==len(set(sids))==6 and not (set(sids)&refs),"Supplemental source identity")
    for s in supp:
        require(re.fullmatch(r"S[0-9]{3,}",s["id"]) and https(s["url"]) and all(nonempty(s[k]) for k in ("title","version","kind","scope")),"Invalid supplemental source")
        require(s["canonical_reference_admitted"] is False and s["rights_status"]=="pending","Supplemental source admitted")
    claims=packet["claims"]
    require([c["term_id"] for c in claims]==list(terms) and len(claims)==100,"Claim coverage/order")
    for c in claims:
        t=terms[c["term_id"]]
        require(c["claim_id"]=="D-"+t["id"] and c["term"]==t["term"] and c["definition"]==t["candidate_definition"] and c["source_revision"]==PARENT,"Claim revision changed")
        require(c["prior_disposition"]==t["editorial_disposition"],"Prior disposition changed")
        require(c["scope"]=="definition_only" and c["example_review"]==c["alias_review"]==c["rights_status"]=="pending" and c["independent_review"]=="not_received" and c["publication_status"]=="draft_only","Unreviewed claim promotion")
        require(nonempty(c["next_action"]) and c["evidence_status"]==classify(c["evidence"]),"Invalid evidence classification")
        seen=set()
        for e in c["evidence"]:
            require(e["source_id"] in refs|set(sids) and https(e["url"]) and e["observed_on"]==r["date"],"Evidence source or date")
            require(all(nonempty(e[k]) for k in ("version","locator","observation","limitation")),"Missing evidence locator or limitation")
            require(e["access"] in {"direct_html","indexed_abstract","indexed_excerpt"} and e["assessment"] in {"supports_core","partially_supports","context_only","limits_scope"},"Evidence mode")
            require(e["access"]=="direct_html" or e["assessment"]!="supports_core","Indexed-only evidence overclaim")
            require(e["source_id"] not in {"R012","R036","R037","S003","S004"} or e["access"]!="direct_html","Inaccessible source promoted")
            k=(e["source_id"],e["url"],e["locator"])
            require(k not in seen,"Duplicate evidence")
            seen.add(k)
    require({c["term_id"] for c in claims if c["prior_disposition"]=="hold_for_evidence"}==HOLD_IDS,"Prior HOLD set changed")
    edges=packet["edge_reviews"]
    require([e["edge_id"] for e in edges]==[e["id"] for e in prior["edges"]],"Edge coverage")
    for e,p in zip(edges,prior["edges"]):
        require(all(e[k]==p[k] for k in ("subject","predicate","object","evidence")) and e["source_revision"]==PARENT,"Edge source changed")
        expected=["D-"+p["subject"]]+(["D-"+p["object"]] if p["object"].startswith("G") else [])
        require(e["claim_ids"]==expected and nonempty(e["note"]),"Edge claim binding")
        require(e["triage"] in {"evidence_pending","bounded_rationale","disambiguate_before_admission","revise_before_admission"} and e["independent_review"]=="not_received" and e["admitted"] is False,"Edge admission")
    require({e["edge_id"]:e["triage"] for e in edges if e["edge_id"] in {"P004","P013"}}=={"P004":"disambiguate_before_admission","P013":"revise_before_admission"},"Unresolved edge gates")
    routes=packet["authority_routes"]
    require([x["id"] for x in routes]==["A%03d"%i for i in range(1,7)],"Route coverage")
    require([(x["term_id"],x["route"]) for x in routes]==[(x["term_id"],x["route"]) for x in prior["canonical_routes"]],"Route identity changed")
    for a in routes:
        require(a["term_id"] in terms and https(a["route"]) and nonempty(a["owner_repository"]) and nonempty(a["owner_path"]) and bool(re.fullmatch(r"[a-f0-9]{40}",a["owner_blob"])) and nonempty(a["note"]),"Route owner evidence missing")
        require(a["owner_acknowledgement"]=="pending" and all(a[k] is False for k in ("hosted_canonical_verified","indexability_verified","canonical_admitted")),"Route overclaim")
        require(a["live_observation"]==("content_observed" if a["id"]=="A001" else "unavailable_in_review"),"Live route status")
        require(a["recommendation"] in {"preserve_existing_destination","hold_existing_knowledge_candidate","research_companion_only","hold_existing_portal_candidate"},"Route recommendation")
    require(routes[0]["recommendation"]=="preserve_existing_destination" and routes[4]["owner_repository"]=="italiarobotica/italiarobotica" and routes[4]["recommendation"]=="hold_existing_portal_candidate","Canonical boundary changed")
    summary={"terms":len(claims),"evidence_status":dict(Counter(c["evidence_status"] for c in claims)),"evidence_observations":sum(len(c["evidence"]) for c in claims),"supplemental_sources":len(supp),"edge_triage":dict(Counter(e["triage"] for e in edges)),"routes":len(routes),"owner_documented_routes":len(routes),"live_content_observed":sum(a["live_observation"]=="content_observed" for a in routes),"independent_reviews_received":0,"approved_terms":0,"admitted_edges":0,"admitted_routes":0}
    require(r["summary"]==summary,"Summary mismatch")
    return summary

def universe(packet):
    return {c["claim_id"] for c in packet["claims"]}|{e["edge_id"] for e in packet["edge_reviews"]}|{a["id"] for a in packet["authority_routes"]}

def check_return(data, packet, expected_commit, expected_blob):
    """Syntactic intake only. Caller must independently supply actual pinned packet identifiers."""
    keys={"schema_version","parent_commit","packet_commit","packet_blob","reviewer","review_date","reviewed","unreviewed_ids","publication_authorized"}
    require(set(data)==keys and data["schema_version"]=="0.1" and data["parent_commit"]==PARENT,"Invalid review return")
    require(bool(re.fullmatch(r"[a-f0-9]{40}",expected_commit)) and bool(re.fullmatch(r"[a-f0-9]{40}",expected_blob)) and data["packet_commit"]==expected_commit and data["packet_blob"]==expected_blob,"Review revision mismatch")
    require(data["publication_authorized"] is False,"Return cannot publish")
    reviewer=data["reviewer"]
    require(set(reviewer)=={"type","identity","version","independence_disclosure"} and reviewer["type"] in {"human","AI_assisted","model"} and all(nonempty(reviewer[k]) for k in ("identity","version","independence_disclosure")),"Reviewer provenance missing")
    require(nonempty(data["review_date"]),"Review date missing")
    try:
        require(date.fromisoformat(data["review_date"]).isoformat()==data["review_date"],"Invalid review date")
    except (ValueError,TypeError):
        raise ValueError("Invalid review date")
    reviewed=data["reviewed"]; unreviewed=data["unreviewed_ids"]
    require(isinstance(reviewed,list) and isinstance(unreviewed,list) and bool(reviewed),"Empty return")
    require(all(isinstance(x,str) for x in unreviewed),"Invalid unreviewed IDs")
    ids=[x["id"] for x in reviewed]
    require(len(set(ids))==len(ids) and len(set(unreviewed))==len(unreviewed) and not (set(ids)&set(unreviewed)) and set(ids)|set(unreviewed)==universe(packet),"Coverage overlap or gap")
    for x in reviewed:
        require(set(x)=={"id","disposition","finding","rationale","scope","evidence","proposed_revision"},"Review item shape")
        require(x["disposition"] in {"accept_candidate","revise","hold","reject"} and all(nonempty(x[k]) for k in ("finding","rationale","scope")),"Invalid review item")
        require(x["proposed_revision"] is None or nonempty(x["proposed_revision"]),"Invalid revision")
        require(x["disposition"]!="revise" or nonempty(x["proposed_revision"]),"Missing proposed revision")
        require(isinstance(x["evidence"],list),"Invalid evidence collection")
        for e in x["evidence"]:
            require(set(e)=={"url","version","locator","access","assessment"} and https(e["url"]) and all(nonempty(e[k]) for k in ("version","locator","assessment")) and e["access"] in {"direct_html","direct_full_text","indexed_abstract","indexed_excerpt","unavailable"},"Invalid return evidence")
        require(x["disposition"]!="accept_candidate" or any(e["access"] in {"direct_html","direct_full_text"} for e in x["evidence"]),"Acceptance recommendation without direct evidence")
    return {"reviewed":len(reviewed),"unreviewed":len(unreviewed),"publication_authorized":False,"adjudication_required":True}

def inputs():
    require(git_blob(PRIOR)==REVIEW_BLOB and git_blob(CORPUS)==CORPUS_BLOB,"Historical blob changed")
    return load(PACKET),load(PRIOR),load(CORPUS)

if __name__=="__main__":
    print(json.dumps(check(*inputs()),sort_keys=True))
