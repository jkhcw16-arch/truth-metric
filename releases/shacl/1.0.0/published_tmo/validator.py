"""Run the published TMO SHACL profile with its pinned class hierarchy."""

from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace, RDFS, URIRef

TMO = Namespace("https://w3id.org/truth-metric#")
ROOT = Path(__file__).resolve().parent


class PublishedTMOValidationError(ValueError):
    def __init__(self, report, message):
        super().__init__(message)
        self.report = report


def has_published_tmo(data):
    return any(
        isinstance(term, URIRef) and term.startswith(str(TMO))
        for triple in data for term in triple
    )


@lru_cache(maxsize=1)
def _profile():
    ontology = Graph().parse(ROOT / "Truth_Metric_Ontology.owl", format="xml")
    hierarchy = tuple(
        (child, RDFS.subClassOf, parent)
        for child, parent in ontology.subject_objects(RDFS.subClassOf)
        if isinstance(child, URIRef) and isinstance(parent, URIRef)
    )
    shapes = Graph().parse(ROOT / "Truth_Metric_SHACL.ttl", format="turtle")
    return shapes, hierarchy


def validate_published_tmo(data, *, meta_shacl=False):
    shapes, hierarchy = _profile()
    working = Graph()
    for triple in data:
        working.add(triple)
    for triple in hierarchy:
        working.add(triple)
    conforms, report, message = validate(
        working,
        shacl_graph=shapes,
        inference="none",
        do_owl_imports=False,
        meta_shacl=meta_shacl,
    )
    if not isinstance(report, Graph):
        raise RuntimeError(f"Published TMO SHACL could not run: {message}")
    return conforms, report, message


def require_published_tmo(data):
    if has_published_tmo(data):
        conforms, report, message = validate_published_tmo(data)
        if not conforms:
            raise PublishedTMOValidationError(report, message)


def mandatory_gate_blockers(data):
    """Find non-passing mandatory gates on rule sets used by assessments."""
    rule_sets = set(data.objects(None, TMO.usesRuleSet))
    gates = {gate for rules in rule_sets for gate in data.objects(rules, TMO.hasGate)}
    return sorted(
        str(gate) for gate in gates
        if any(flag.toPython() is True for flag in data.objects(gate, TMO.mandatory))
        and {str(state) for state in data.objects(gate, TMO.gateState)} != {"PASS"}
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--format", choices=("turtle", "nt", "xml"), default="turtle")
    parser.add_argument("--report", type=Path, help="Write the RDF validation report as Turtle")
    args = parser.parse_args()
    data = Graph().parse(args.data, format=args.format)
    conforms, report, message = validate_published_tmo(data, meta_shacl=True)
    if args.report:
        report.serialize(args.report, format="turtle")
    print(message)
    return 0 if conforms else 1


if __name__ == "__main__":
    raise SystemExit(main())
