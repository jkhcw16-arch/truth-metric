# Truth Metric SHACL v1.0.0

This profile targets the [published Truth Metric Ontology v1.0.0](https://jkhcw16-arch.github.io/truth-metric/Truth_Metric_Ontology.owl). The bundled RDF/XML is the exact GitHub Pages source at Git commit `41a57430ee52f92b81ea0f02ec06fad377e43931`, SHA-256 `447d92629872575d1dcabd2d8e23a02b16713588ac48f27f7ce2d1452b5f6d36`.

## Run the validator

From the parent directory of `published_tmo`, using Python 3.12:

```sh
python -m pip install -r published_tmo/requirements.txt
python -m published_tmo.validator published_tmo/fixtures/conforming.ttl
python -m published_tmo.validator graph.ttl --report report.ttl
python -m published_tmo.test_profile
```

The CLI accepts Turtle, N-Triples, and RDF/XML using `--format`. It returns 0 for conformance and 1 for SHACL violations. The Turtle report includes the focus node, source shape, path where applicable, and constraint component.

Use `Truth_Metric_SHACL.ttl` in a SHACL Core and SHACL-SPARQL processor. Supply the published named `rdfs:subClassOf` statements with the input data so that terms such as `FactClaim` count as propositions. The supplied validator copies those axioms into a temporary graph and checks it with inference and imports disabled. Explicit types and links are required, with declared subclasses accepted. Unrelated vocabularies may coexist in the same graph.

## Rule coverage

| Rule | Enforcement |
| --- | --- |
| Assessment inputs | Exactly one explicit `usesRuleSet` and `usesEvidenceBundle` per `TruthAssessment`, with the declared target classes. |
| Proposition and finding links | Each proposition has at least one `normalizedFrom` assertion. Each finding has at least one `usesAssessment` truth assessment. |
| Published property declarations | All 20 object properties and 18 datatype properties have SHACL checks. Any declared domain must match the subject. Object values must be RDF resources and meet any declared range. Literal values must use the declared OWL datatype. |
| Disjoint classes | Enforces the three disjoint pairs covering assertions/propositions, truth/normative assessments, and original/derivative artifacts. |
| Score bounds | Decimal `truthScore` in [−1, 1]. Decimal `semanticMatch`, `evidenceQuality`, and `contradictionScore` in [0, 1]. Boundaries are inclusive. |
| State vocabulary | When supplied, `epistemicState`, `gateState`, and `omissionState` each accept one string whose value is a published state identifier's local name. For example, the string `"PASS"` is valid for `gateState`. The published predicates have string ranges. `mandatory` accepts one Boolean when supplied. |
| Evidence basis | A positive score or a `SUPPORTED`, `PARTIALLY_SUPPORTED`, or `CORROBORATED` state requires an assessed proposition and a supporting member of its own evidence bundle for every linked proposition. Repeated assertions and unbundled evidence cannot satisfy it. |
| Corroboration | Two supporting members must have distinct declared origins and no shared ancestor reachable through the submitted `derivedFrom` and `independentOrigin` edges. |
| Finding trace | A finding must link back to every assessment that declares it as an output. The finding must repeat the limitation values explicitly recorded on its linked assessments. Unresolved states remain visible through the linked assessment and its proposition. |
| Temporal representation | Validates the declared date-time fields. The profile leaves chronology, transitive closure, and symmetry to the relevant reasoner or application policy. |

The profile treats evidence, provenance, limitations, and state values as submitted claims. Its checks cannot authenticate external sources, discover undisclosed common lineage or limitations, verify factual truth, or validate the method that produced a truth score. The published ontology has no completion marker for findings or dedicated relation enumerating every unresolved fact.

The engine integration is a separate TMO-LE RC5.1 update. Its eligibility policy requires explicit `PASS` on mandatory gates in rule sets used by published truth assessments. Missing status, `UNKNOWN`, `FAIL`, and `NOT_APPLICABLE` block eligibility. These states can still be recorded in a structurally valid graph.
