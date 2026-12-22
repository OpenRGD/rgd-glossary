# GLOSSARY-I18N-01A — multilingual knowledge model (candidate)

## Rollout
- Pilot: en, it, es. First test translation/review flow on the ten mechanics and kinematics entries once their English revisions receive accountable approval. Italian and Spanish are selected for a manageable initial language scope.
- Expansion: fr, de, pt-BR, zh-Hans, ja, ko. Broad accessibility plus robotics/research relevance. No ordering guarantee within the wave.
- Further access: ar, hi, id, zh-Hant, then contributor-supported languages. Arabic needs right-to-left layout tests. Simplified and traditional Chinese need separate script-specific review; Brazilian Portuguese is a distinct initial locale. Add other variants when justified.
All entries in the locale registry are planned, not live or indexable. No translation or linguistic review is claimed.

## Identity and revision
Use one G-ID, one semantic graph and shared bibliography across languages. English is the source editorial revision. Use BCP 47 tags with correct script/region where meaningful. At most one preferred label per concept and exact language tag in the active SKOS projection; aliases are language-scoped and not automatic equivalence assertions. A localized text carries the exact immutable source revision digest, its own digest, original evidence references, translator attribution and separate linguistic/scientific reviews. Do not change the scientific meaning through localization.

The pilot schema is a local interchange proposal, not an adopted CMS contract. The source digest must refer to the owner-admitted source content revision; the precise CMS digest field and binding are to be reconciled in 01D. Translation hash is defined by the prototype validator over its explicit canonical payload. A change to source content invalidates current translation eligibility; retain historical revisions but do not silently serve stale versions as current. A change to the translation invalidates previous reviews. Two independent role-specific assessments and accountable owner/rights gates are needed. A validated review remains a recommendation, not an admission. If a translation needs new claims or different references, route those to source revision review. No claims are approved in this candidate.

## Proposed public delivery
Preserve the English URL `/glossary/{stable-slug}` (or an existing owner-approved specialist URL). Candidate translated routes: `/glossary/{locale}/{localized-slug}`, with collision review against the existing discipline and term routes. Stable concept ID is not a slug. Use distinct locale URLs, self-canonicals for genuinely localized pages, reciprocal hreflang among only published eligible versions, optional x-default when an appropriate default destination exists, localized metadata and sitemap, and HTML lang/dir. A missing locale must not be a new indexed duplicate of English; offer an explicit source-language link instead. No forced locale redirects. Resolve specialist VLA/WAM/BodySchema authority before allocating URLs. This is a proposal, not a live route allocation.
 
Export labels and definitions using language-tagged literals and keep evidence IDs shared. Search should handle acronyms, local synonyms, accents, CJK tokenization, RTL and accessible language selection. Validate language parity, examples, formulae, SI units, negations, uncertainty, source pinning and terminology—not simply fluency.

## References
- W3C Language tags: https://www.w3.org/International/articles/language-tags/
- IETF BCP 47: https://www.rfc-editor.org/rfc/rfc5646
- W3C SKOS Reference, lexical labels: https://www.w3.org/TR/2009/REC-skos-reference-20090818/
- Google localized versions: https://developers.google.com/search/docs/specialty/international/localized-versions
- Google multilingual site guidance: https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites

## Roadmap
I18N-01A: policy, locale registry and draft interchange validation.
I18N-01B: reconcile existing CMS/owner contracts and accepted English cohort; prepare it/es translations.
I18N-01C: independent technical and linguistic review, stale/revision handling and attribution.
I18N-01D: frontend preview, accessible language switcher, language URLs, canonical/hreflang and export acceptance; release reviewed locales only with owner approval.
I18N-02: progressive expansion, driven by reviewer capacity.

No database, API, website, CMS migration, automatic translation job or production publication is introduced.
