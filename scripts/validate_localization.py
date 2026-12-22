"""Offline candidate-only locale review checks; never authorizes delivery."""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FIELDS={"concept_id","source_revision_sha256","locale","preferred_label","aliases","definition","example","limitations","reference_ids","translator","translation_revision_sha256","status","reviews","rights_status","owner_admission","publication_authorized"}
PAYLOAD=("concept_id","source_revision_sha256","locale","preferred_label","aliases","definition","example","limitations","reference_ids","translator")
TAGS={"en","it","es","fr","de","pt-BR","zh-Hans","ja","ko","ar","hi","id","zh-Hant"}
PILOT={"en","it","es"}
DECISIONS={"accept_candidate","revise","hold","reject"}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def nonempty(x):return isinstance(x,str) and bool(x.strip())
def sha(x):return isinstance(x,str) and bool(re.fullmatch(r"[a-f0-9]{64}",x))
def digest(record):
    data={k:record[k] for k in PAYLOAD}
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest()
def load_registry():
    return json.loads((ROOT/"localization/locales.json").read_text(encoding="utf-8"))
def validate_registry(reg):
    require(reg["source_language"]=="en" and reg["status"]=="candidate" and reg["publication_authorized"] is False,"Registry boundary")
    require(reg["concept_identity"]=="language_independent" and reg["url_policy_status"]=="owner_review_required","Identity or route authority")
    rows=reg["locales"]; tags=[r["tag"] for r in rows]
    require(len(tags)==len(set(tags)) and set(tags)==TAGS,"Duplicate or unsupported locale")
    require({r["tag"] for r in rows if r["wave"]==1}==PILOT,"Pilot scope")
    for r in rows:
        require(r["direction"]==("rtl" if r["tag"]=="ar" else "ltr") and r["wave"] in {1,2,3} and nonempty(r["label"]),"Locale configuration")
        require(r["role"]==("source" if r["tag"]=="en" else "translation") and r["status"]=="planned" and r["indexing_authorized"] is False,"Unadmitted locale")
    return set(tags)
def assess(record,source,registry):
    """source is a caller-provided fixture/projection, not authenticated owner authority."""
    tags=validate_registry(registry)
    require(set(record)==FIELDS,"Localized record shape")
    require(re.fullmatch(r"G[0-9]{3,}",record["concept_id"]) and record["concept_id"]==source["concept_id"],"Concept mismatch")
    require(record["locale"] in tags-{"en"},"Unsupported translation locale")
    require(sha(record["source_revision_sha256"]) and sha(source["revision_sha256"]) and record["translation_revision_sha256"]==digest(record),"Revision digest mismatch")
    require(all(nonempty(record[k]) for k in ("preferred_label","definition","example","limitations","translator")),"Empty localized field")
    aliases=record["aliases"];require(isinstance(aliases,list) and all(nonempty(a) for a in aliases),"Invalid aliases")
    labels=[record["preferred_label"].strip().casefold(),*(a.strip().casefold() for a in aliases)]
    require(len(labels)==len(set(labels)),"Duplicate preferred label or alias")
    refs=record["reference_ids"]
    require(isinstance(refs,list) and bool(refs) and all(isinstance(r,str) and re.fullmatch(r"R[0-9]{3,}",r) for r in refs) and len(refs)==len(set(refs)),"Invalid references")
    require(record["status"] in {"draft","under_review","reviewed","stale","withdrawn"} and record["rights_status"] in {"pending","cleared_candidate"},"Review status")
    require(record["owner_admission"] is False and record["publication_authorized"] is False,"Admission not supported")
    current=record["source_revision_sha256"]==source["revision_sha256"]
    if current:require(refs==source["reference_ids"],"Source reference identity changed")
    reviews=record["reviews"];require(isinstance(reviews,list),"Review collection")
    seen=set();roles=set();disputed=False
    for rv in reviews:
        require(set(rv)=={"reviewer","role","translation_revision_sha256","source_revision_sha256","disposition","evidence_note"},"Review shape")
        require(nonempty(rv["reviewer"]) and nonempty(rv["evidence_note"]) and rv["role"] in {"linguistic","scientific"} and rv["disposition"] in DECISIONS,"Review fields")
        who=rv["reviewer"].strip().casefold()
        require(who!=record["translator"].strip().casefold() and who not in seen,"Reviewer must be distinct from translator and other reviewers")
        seen.add(who)
        require(rv["translation_revision_sha256"]==record["translation_revision_sha256"] and rv["source_revision_sha256"]==record["source_revision_sha256"],"Stale review revision")
        if rv["disposition"]=="accept_candidate":roles.add(rv["role"])
        else:disputed=True
    if record["status"]=="withdrawn":state="withdrawn"
    elif not current or record["status"]=="stale":state="stale"
    elif source["status"]!="approved":state="source_not_approved"
    elif disputed:state="review_disputed_or_held"
    elif roles!={"linguistic","scientific"}:state="review_pending"
    elif record["status"]!="reviewed":state="workflow_pending"
    elif record["rights_status"]!="cleared_candidate":state="rights_pending"
    else:state="owner_adjudication_required"
    return {"state":state,"delivery_authorized":False,"indexing_authorized":False}
def check():
    r=load_registry();tags=validate_registry(r)
    schema=json.loads((ROOT/"schemas/localized-term.v0.1.schema.json").read_text(encoding="utf-8"))
    require(set(schema["required"])==FIELDS and set(schema["properties"])==FIELDS,"Schema fields differ")
    require(set(schema["properties"]["locale"]["enum"])==tags-{"en"},"Schema locale mismatch")
    require(schema["properties"]["publication_authorized"]["const"] is False and schema["properties"]["owner_admission"]["const"] is False,"Schema admission")
    return {"planned_locales":len(tags),"pilot_locales":len(PILOT),"actual_translations":0,"publication_authorized":False}
if __name__=="__main__":print(json.dumps(check(),sort_keys=True))
