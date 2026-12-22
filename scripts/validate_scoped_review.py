"""Offline structural checks and recommendation reconciliation; never grants authority."""
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from scripts.validate import require
from scripts.validate_claim_evidence import check_return as check_prior_return

ROOT=Path(__file__).resolve().parents[1]
PARENT="7ae122ada8d6b72efbcf1276897ea2d097cda637"
PACKET_BLOB="fe6b0ea46998c2ff7100749ff847f8a548ce5a5d"
PRIOR_BLOB="6a9338b0fbd8c7c28065341a11e6d1bfce1b6994"
CORPUS_BLOB="1e0f1df02a3d65cc04a606ba61ca5026c5ba3b7e"
PACKET=ROOT/"review/01c2/scoped-evidence.json"
OLD=ROOT/"review/01c1/claim-evidence.json"
PRIOR=ROOT/"review/01c.json"
CORPUS=ROOT/"corpus/01a.json"
INDEX=ROOT/"review/01c2/returns/index.json"
RANK={"unlocated":0,"indexed_only":1,"direct_partial":2,"direct_core":3}
DISPOSITIONS={"accept_candidate","revise","hold","reject"}

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def git_blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def https(x):
    return isinstance(x,str) and urlsplit(x).scheme=="https" and bool(urlsplit(x).hostname)

def entry_sha(entry):
    # Exact UTF-8 canonical representation of the revision under review.
    content={k:entry[k] for k in ("entry_id","term_id","term","definition","alias_text","candidate_example","limitations")}
    return hashlib.sha256(json.dumps(content,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def manifest(data):
    return {"packet_blob":git_blob(PACKET),"parent_commit":PARENT,"batch_id":data["first_batch"]["id"],"entries":[{"entry_id":e["entry_id"],"entry_sha256":entry_sha(e)} for e in data["first_batch"]["entries"]]}

def inputs():
    require(git_blob(OLD)==PACKET_BLOB and git_blob(PRIOR)==PRIOR_BLOB and git_blob(CORPUS)==CORPUS_BLOB,"Historical blob changed")
    return load(PACKET),load(OLD),load(CORPUS),load(INDEX)

def check(data,old,corpus,index):
    require(set(data)=={"receipt","evidence_overlay","first_batch","relation_notes","canonical_authority"},"Packet shape")
    r=data["receipt"]
    require(r["milestone"]=="GLOSSARY-01C.2" and r["parent_commit"]==PARENT and r["parent_packet_blob"]==PACKET_BLOB and r["prior_review_blob"]==PRIOR_BLOB and r["corpus_blob"]==CORPUS_BLOB,"Parent pin mismatch")
    require(r["review_mode"]=="first_party_evidence_and_scoped_adjudication_preparation" and r["independent_return_status"]=="not_received" and r["publication_authorized"] is False,"Review overclaim")
    orig={x["term_id"]:x for x in old["claims"]}
    historical={x["id"]:x for x in corpus["terms"]}
    refs={s["id"] for s in corpus["references"]}
    rows=data["evidence_overlay"]; seen=set(); status={k:v["evidence_status"] for k,v in orig.items()}
    for x in rows:
        k=x["term_id"]; require(k in orig and k not in seen,"Duplicate or invalid overlay ID"); seen.add(k)
        require(x["claim_id"]==orig[k]["claim_id"] and x["definition"]==orig[k]["definition"] and x["baseline_status"]==orig[k]["evidence_status"],"Overlay revision changed")
        require(x["review_scope"]=="first_party_bounded_evidence" and x["scientific_acceptance"]=="not_approved" and bool(x["evidence"]),"Unapproved evidence")
        pairs=set()
        for e in x["evidence"]:
            require(e["source_id"] in refs and https(e["url"]) and e["observed_on"]==r["date"],"Evidence source")
            require(e["access"] in {"direct_html_transcript","direct_html_course_notes"} and e["assessment"] in {"core","partial"},"Evidence mode")
            require(all(nonempty(e[f]) for f in ("edition","locator","observation","limitation")),"Missing locator or limitation")
            pair=(e["url"],e["locator"]);require(pair not in pairs,"Duplicate evidence");pairs.add(pair)
        level="direct_core" if any(e["assessment"]=="core" for e in x["evidence"]) else "direct_partial"
        expected=max((x["baseline_status"],level),key=RANK.get)
        require(x["combined_status"]==expected,"Coverage overclaim");status[k]=expected
    b=data["first_batch"]; require(b["id"]=="MECH-KIN-001" and b["scope"]=="definition_alias_example","Batch scope")
    entries=b["entries"];require([e["term_id"] for e in entries]==["G%03d"%i for i in range(1,11)],"Cohort coverage")
    for e in entries:
        t=historical[e["term_id"]]; o=orig[e["term_id"]]
        require(e["entry_id"]==o["claim_id"] and e["term"]==t["term"] and e["definition"]==o["definition"] and e["alias_text"]==t["alias_text"] and e["historical_example"]==t["example"],"Entry source changed")
        require(e["definition_changed"] is False and e["example_changed"] is (e["candidate_example"]!=e["historical_example"]),"Revision flags")
        require(all(nonempty(e[f]) for f in ("candidate_example","alias_review","example_review","limitations")),"Incomplete review")
        require(e["review_state"]=="candidate_only" and e["independent_review"]=="not_received" and e["owner_decision"]=="pending" and e["rights_status"]=="pending" and e["publication_status"]=="draft_only","Entry promoted")
        require(status[e["term_id"]] in {"direct_core","direct_partial"},"Missing direct cohort evidence")
    require([x["edge_id"] for x in data["relation_notes"]]==["P001","P008"],"Unexpected relation coverage")
    for edge in data["relation_notes"]:
        require(edge["state"]=="additional_core_evidence_candidate" and edge["evidence_claim_id"] in {x["claim_id"] for x in rows} and nonempty(edge["note"]),"Edge admission")
    require(data["canonical_authority"]["state"]=="pending" and data["canonical_authority"]["admitted_routes"]==0,"Route admission")
    require(index=={"parent_packet_commit":PARENT,"parent_packet_blob":PACKET_BLOB,"prior_returns":[],"scoped_returns":[],"owner_adjudications":[],"publication_authorized":False},"Unreviewed actual return or owner admission; require a new adjudication change")
    expected={"claims_total":len(orig),"baseline_coverage":old["receipt"]["summary"]["evidence_status"],"combined_coverage":dict(Counter(status.values())),"newly_located":sum(x["baseline_status"]=="unlocated" for x in rows),"additional_observations":sum(len(x["evidence"]) for x in rows),"supplemented_terms":len(rows),"first_batch_terms":len(entries),"first_batch_example_refinements":sum(e["example_changed"] for e in entries),"independent_returns_received":0,"definitions_approved":0,"edges_admitted":0,"routes_admitted":0}
    require(r["summary"]==expected,"Coverage summary mismatch")
    return expected

def validate_prior_return(data,old):
    return check_prior_return(data,old,PARENT,PACKET_BLOB)

def check_scoped_return(ret,data,expected_commit,expected_blob):
    """Syntactic intake only; expected identifiers must be externally resolved, not supplied by reviewer."""
    require(set(ret)=={"schema_version","parent_commit","packet_commit","packet_blob","batch_id","reviewer","review_date","reviewed","unreviewed_ids","publication_authorized"},"Return shape")
    require(ret["schema_version"]=="0.1" and ret["parent_commit"]==PARENT and ret["batch_id"]==data["first_batch"]["id"],"Wrong batch/parent")
    require(bool(re.fullmatch(r"[a-f0-9]{40}",expected_commit)) and bool(re.fullmatch(r"[a-f0-9]{40}",expected_blob)) and ret["packet_commit"]==expected_commit and ret["packet_blob"]==expected_blob,"Wrong packet revision")
    require(ret["publication_authorized"] is False,"Return cannot authorize publication")
    reviewer=ret["reviewer"]
    require(set(reviewer)=={"type","identity","version","independence_disclosure"} and reviewer["type"] in {"human","AI_assisted","model"} and all(nonempty(reviewer[x]) for x in ("identity","version","independence_disclosure")),"Reviewer identity/disclosure missing")
    try:
        require(date.fromisoformat(ret["review_date"]).isoformat()==ret["review_date"],"Invalid date")
    except (ValueError,TypeError):
        raise ValueError("Invalid date")
    entries={e["entry_id"]:e for e in data["first_batch"]["entries"]}
    reviewed=ret["reviewed"];unreviewed=ret["unreviewed_ids"]
    require(isinstance(reviewed,list) and isinstance(unreviewed,list) and bool(reviewed),"Empty return")
    ids=[x["entry_id"] for x in reviewed]
    require(len(ids)==len(set(ids)) and len(unreviewed)==len(set(unreviewed)) and not(set(ids)&set(unreviewed)) and set(ids)|set(unreviewed)==set(entries),"Coverage overlap or gap")
    for x in reviewed:
        require(set(x)=={"entry_id","entry_sha256","disposition","alias_disposition","example_disposition","rationale","evidence","proposed_revision"},"Review item shape")
        require(x["entry_sha256"]==entry_sha(entries[x["entry_id"]]),"Entry revision mismatch")
        decisions=[x[k] for k in ("disposition","alias_disposition","example_disposition")]
        require(all(v in DISPOSITIONS for v in decisions) and nonempty(x["rationale"]),"Invalid review decision")
        require(x["proposed_revision"] is None or nonempty(x["proposed_revision"]),"Invalid revision")
        require("revise" not in decisions or nonempty(x["proposed_revision"]),"Revision text missing")
        require(isinstance(x["evidence"],list),"Invalid evidence collection")
        for e in x["evidence"]:
            require(set(e)=={"url","version","locator","access","assessment"} and https(e["url"]) and all(nonempty(e[k]) for k in ("version","locator","assessment")) and e["access"] in {"direct_html","direct_full_text","indexed_abstract","indexed_excerpt","unavailable"},"Invalid evidence")
        require("accept_candidate" not in decisions or any(e["access"] in {"direct_html","direct_full_text"} for e in x["evidence"]),"Recommendation lacks direct evidence")
    return {"reviewed":len(reviewed),"unreviewed":len(unreviewed),"authorization":False}

def reconcile(returns,data,expected_commit,expected_blob):
    """Preserve disagreement; identity assertions are not authenticated by this function.
    No voting or automatic admission, even for unanimous accept recommendations.
    """
    entries=data["first_batch"]["entries"]; items={e["entry_id"]:[] for e in entries}
    reviewer_ids=set()
    for ret in returns:
        check_scoped_return(ret,data,expected_commit,expected_blob)
        identity=ret["reviewer"]["identity"].strip().casefold()
        require(identity not in reviewer_ids,"Duplicate reviewer return; resolve supersession explicitly")
        reviewer_ids.add(identity)
        for x in ret["reviewed"]:
            decisions=tuple(x[k] for k in ("disposition","alias_disposition","example_disposition"))
            items[x["entry_id"]].append({"reviewer":ret["reviewer"]["identity"],"decisions":decisions,"revision":x["proposed_revision"],"rationale":x["rationale"]})
    out=[]
    for e in entries:
        recs=items[e["entry_id"]]; patterns={r["decisions"] for r in recs}
        if not recs: state="unreviewed"
        elif len(patterns)>1 or len({r["revision"] for r in recs if "revise" in r["decisions"]})>1: state="disputed"
        elif patterns=={("accept_candidate",)*3}: state="adjudication_required"
        else:
            decisions=next(iter(patterns))
            state="rejected" if "reject" in decisions else "revision_required" if "revise" in decisions else "held"
        out.append({"entry_id":e["entry_id"],"entry_sha256":entry_sha(e),"state":state,"recommendations":recs,"owner_admission":False,"rights_cleared":False,"publication_authorized":False})
    return out

if __name__=="__main__":
    data,old,corpus,index=inputs()
    s=check(data,old,corpus,index)
    print(json.dumps(manifest(data) if "--manifest" in sys.argv else s,sort_keys=True))
