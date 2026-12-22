# Integration boundaries — proposal only

- OpenRGD/rgd-glossary: concept IDs, vocabulary, graph and evidence contract.
- OpenRGD/database: shared database governance and change admission. No SQL in this bootstrap.
- Italia Robotica CMS: canonical live editorial workflow, revision and publication state.
- OpenRGD/openrgd.org: English public frontend and canonical URLs. Reconcile existing VLA page and specialist sites first.

No integration code or credentials in 01B. Do not introduce an independent datastore, CMS, deployment, identity layer, crawler or publishing automation. For a future CMS handoff pin exact contract revision, ownership, stable concept IDs, source and rights fields, review gates, visibility, rollback, and negative tests; do not assume production grants.
