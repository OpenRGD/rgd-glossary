# OpenRGD Robotics Glossary & Knowledge Graph

An English-language, open-access-oriented robotics terminology initiative. Current state: private research/editorial candidate, not an approved scientific reference or production publication.

The frozen [01A corpus](corpus/01a.json) preserves 100 concepts, 10 disciplines, 202 symmetric related-concept pairs (404 ordered adjacencies) and 50 suggested references. Examples are illustrative, not laboratory findings. See [source receipt](corpus/01a.manifest.json), [charter](governance/CHARTER.md) and [roadmap](ROADMAP.md).

This repository proposes semantic custody of concept IDs, relationships and scientific evidence contracts. Italia Robotica's existing centralized CMS owns editorial workflow/publication, OpenRGD/database owns shared database change admission, and OpenRGD/openrgd.org owns the public presentation. No new CMS, database, IAM, deployment project or automatic publishing. No public licensing grant yet.

## Scientific review candidate (01C)

See [review inventory and scope](review/README.md), [semantic contract](contracts/semantic-contract.v0.1.json) and [acceptance gates](governance/01C-REVIEW-GATE.md). Source identity and per-entry editorial review do not confer scientific or publication approval.

## Claim evidence and authority packet (01C.1)

See [review packet](review/01c1/README.md) and [independent reviewer brief](review/01c1/REVIEWER-BRIEF.md). No independent return, scientific approval, canonical admission or publication is claimed.

## Scoped evidence and reconciliation (01C.2)

See [first cohort packet](review/01c2/README.md) and [review request](review/01c2/REVIEW-REQUEST.md). No independent return, scientific admission, rights clearance or publication authorization has been received.

## Offline validation

```sh
python3 scripts/validate.py
python3 -m scripts.validate_review
python3 -m scripts.validate_claim_evidence
python3 -m scripts.validate_scoped_review
python3 -m unittest discover -s tests -v
```

These checks establish structural fidelity only. Source verification, scientific review, canonical routing and rights approval remain separate gates.
