"""Offline structural validation of the frozen, unpublished 01A corpus."""
import hashlib
import json
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_HASH = "bdbe2d5c6b959662b3c39a7f5135ed4cb000ad13d74708cc47115d3ae43f52c1"
TERM_KEYS = {"id", "discipline", "term", "alias_text", "definition", "example", "related_ids", "reference_ids"}
REF_KEYS = {"id", "label", "url"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def load():
    return json.loads((ROOT / "corpus" / "01a.json").read_text(encoding="utf-8"))

def validate(data, frozen=True):
    require(isinstance(data, dict) and set(data) == {"terms", "references"}, "Corpus shape")
    terms, refs = data["terms"], data["references"]
    require(isinstance(terms, list) and isinstance(refs, list), "Collections must be arrays")
    require(len(terms) == 100 and len(refs) == 50, "Baseline counts")
    for t in terms:
        require(isinstance(t, dict) and set(t) == TERM_KEYS, "Term shape")
        for key in ("id", "discipline", "term", "definition", "example"):
            require(isinstance(t[key], str) and bool(t[key].strip()), "Missing " + key)
        require(isinstance(t["alias_text"], str), "Alias text")
        for key in ("related_ids", "reference_ids"):
            v = t[key]
            require(isinstance(v, list) and all(isinstance(x, str) for x in v), "Invalid " + key)
            require(len(v) == len(set(v)), "Duplicate " + key)
        require(bool(t["reference_ids"]), "Missing suggested reading")
    for r in refs:
        require(isinstance(r, dict) and set(r) == REF_KEYS, "Reference shape")
        require(all(isinstance(r[k], str) and bool(r[k].strip()) for k in REF_KEYS), "Missing reference fields")
        u = urlsplit(r["url"])
        require(u.scheme == "https" and bool(u.hostname), "Reference URL syntax")
    require([t["id"] for t in terms] == [f"G{i:03}" for i in range(1, 101)], "Term IDs/order")
    require([r["id"] for r in refs] == [f"R{i:03}" for i in range(1, 51)], "Reference IDs/order")
    require(len({t["term"].casefold() for t in terms}) == 100, "Duplicate term")
    require(len({r["url"] for r in refs}) == 50, "Duplicate reference URL")
    require(sorted(Counter(t["discipline"] for t in terms).values()) == [10] * 10, "Discipline distribution")
    nodes = {t["id"]: t for t in terms}
    ref_ids = {r["id"] for r in refs}
    seen_refs, edges = set(), set()
    for t in terms:
        for target in t["related_ids"]:
            require(target in nodes and target != t["id"], "Dangling or self relation")
            require(t["id"] in nodes[target]["related_ids"], "Asymmetric relation")
            edges.add((t["id"], target))
        require(set(t["reference_ids"]) <= ref_ids, "Dangling reference")
        seen_refs.update(t["reference_ids"])
    require(seen_refs == ref_ids, "Unreferenced bibliography entry")
    require(len(edges) == 404 and len({tuple(sorted(e)) for e in edges}) == 202, "Graph counts")
    if frozen:
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        require(hashlib.sha256(payload).hexdigest() == EXPECTED_HASH, "Frozen corpus digest changed")
    return {"terms": len(terms), "disciplines": 10, "references": len(refs), "directed_adjacencies": len(edges), "undirected_pairs": len(edges)//2}

if __name__ == "__main__":
    print(json.dumps(validate(load()), sort_keys=True))
