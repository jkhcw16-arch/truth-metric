import unittest

from rdflib import Graph, Literal, Namespace, RDF
from rdflib.namespace import OWL, SH, XSD

from published_tmo.validator import ROOT, TMO, validate_published_tmo

EX = Namespace("https://example.invalid/tmo/")
SHAPES = Namespace("https://w3id.org/truth-metric/shacl/1.0.0#")
FIXTURE = ROOT / "fixtures/conforming.ttl"


class ProfileTests(unittest.TestCase):
    def graph(self):
        return Graph().parse(FIXTURE, format="turtle")

    def test_meta_shacl_and_published_subclasses(self):
        graph = self.graph()
        before = set(graph)
        conforms, _, message = validate_published_tmo(graph, meta_shacl=True)
        self.assertTrue(conforms, message)
        self.assertEqual(set(graph), before)

    def test_every_published_property_has_a_profile_shape(self):
        ontology = Graph().parse(ROOT / "Truth_Metric_Ontology.owl", format="xml")
        shapes = Graph().parse(ROOT / "Truth_Metric_SHACL.ttl", format="turtle")
        for kind in (OWL.ObjectProperty, OWL.DatatypeProperty):
            for predicate in ontology.subjects(RDF.type, kind):
                with self.subTest(predicate=predicate):
                    self.assertIn(predicate, shapes.objects(None, SH.targetSubjectsOf))
                    self.assertIn(predicate, shapes.objects(None, SH.path))

    def test_rejections_report_expected_shape(self):
        cases = [
            ("no rule set", [(EX.assessment, TMO.usesRuleSet, None)], [],
             "usesRuleSetValue"),
            ("extra rule set", [], [(EX.assessment, TMO.usesRuleSet, EX.other),
                                    (EX.other, RDF.type, TMO.RuleSet)], "usesRuleSetValue"),
            ("no bundle", [(EX.assessment, TMO.usesEvidenceBundle, None)], [],
             "usesEvidenceBundleValue"),
            ("extra bundle", [], [(EX.assessment, TMO.usesEvidenceBundle, EX.other),
                                  (EX.other, RDF.type, TMO.EvidenceBundle)], "usesEvidenceBundleValue"),
            ("no normalization", [(EX.claim, TMO.normalizedFrom, None)], [],
             "normalizedFromValue"),
            ("no finding assessment", [(EX.finding, TMO.usesAssessment, None)], [],
             "usesAssessmentValue"),
            ("wrong link subject", [], [(EX.other, TMO.supports, EX.claim)], "supportsShape"),
            ("wrong link target", [], [(EX.evidence1, TMO.supports, EX.statement)], "supportsValue"),
            ("literal object", [], [(EX.evidence1, TMO.contextualizes, Literal("claim"))],
             "contextualizesValue"),
            ("truth score high", [(EX.assessment, TMO.truthScore, None)],
             [(EX.assessment, TMO.truthScore, Literal("1.01", datatype=XSD.decimal))], "truthScoreValue"),
            ("truth score low", [(EX.assessment, TMO.truthScore, None)],
             [(EX.assessment, TMO.truthScore, Literal("-1.01", datatype=XSD.decimal))], "truthScoreValue"),
            ("quality out of range", [(EX.assessment, TMO.evidenceQuality, None)],
             [(EX.assessment, TMO.evidenceQuality, Literal("-0.1", datatype=XSD.decimal))], "evidenceQualityValue"),
            ("semantic match out of range", [(EX.assessment, TMO.semanticMatch, None)],
             [(EX.assessment, TMO.semanticMatch, Literal("1.1", datatype=XSD.decimal))], "semanticMatchValue"),
            ("contradiction out of range", [(EX.assessment, TMO.contradictionScore, None)],
             [(EX.assessment, TMO.contradictionScore, Literal("1.1", datatype=XSD.decimal))], "contradictionScoreValue"),
            ("score wrong datatype", [(EX.assessment, TMO.truthScore, None)],
             [(EX.assessment, TMO.truthScore, Literal(1))], "truthScoreValue"),
            ("date wrong datatype", [], [(EX.claim, TMO.eventTime, Literal("2026-01-01"))],
             "eventTimeValue"),
            ("mixed assessments", [], [(EX.assessment, RDF.type, TMO.NormativeAssessment)],
             "TruthAssessmentDisjointShape"),
            ("assertion is proposition", [], [(EX.claim, RDF.type, TMO.Assertion)],
             "AssertionDisjointShape"),
            ("original is derivative", [], [(EX.artifact1, RDF.type, TMO.DerivativeArtifact)],
             "OriginalArtifactDisjointShape"),
            ("numeric positive without evidence", [(None, TMO.supports, None),
                (EX.assessment, TMO.epistemicState, None)], [], "EvidenceBasisShape"),
            ("assertion repetition", [(None, TMO.supports, None)], [
                (EX.second_statement, RDF.type, TMO.Assertion),
                (EX.second_statement, TMO.asserts, EX.claim)], "EvidenceBasisShape"),
            ("detached supportive assessment", [(EX.claim, TMO.evaluatedBy, EX.assessment)],
             [], "EvidenceBasisShape"),
            ("unrelated bundle evidence", [(EX.bundle, TMO.hasEvidenceMember, None)],
             [], "EvidenceBasisShape"),
            ("one origin", [(EX.evidence2, TMO.independentOrigin, None)],
             [(EX.evidence2, TMO.independentOrigin, EX.artifact1)], "CorroborationShape"),
            ("shared derivation", [], [(EX.artifact2, TMO.derivedFrom, EX.artifact1)],
             "CorroborationShape"),
            ("missing limitation", [(EX.finding, TMO.limitation, None)], [], "FindingTraceShape"),
            ("producing assessment omitted", [], [
                (EX.other, RDF.type, TMO.TruthAssessment),
                (EX.other, TMO.usesRuleSet, EX.rules),
                (EX.other, TMO.usesEvidenceBundle, EX.bundle),
                (EX.other, TMO.producesFinding, EX.finding)], "FindingTraceShape"),
            ("bad gate code", [(EX.gate, TMO.gateState, None)],
             [(EX.gate, TMO.gateState, Literal("Pass"))], "gateStateValue"),
            ("state IRI in string property", [(EX.assessment, TMO.epistemicState, None)],
             [(EX.assessment, TMO.epistemicState, TMO.CORROBORATED)], "epistemicStateValue"),
            ("bad omission code", [(EX.assessment, TMO.omissionState, None)],
             [(EX.assessment, TMO.omissionState, Literal("UNKNOWN"))], "omissionStateValue"),
            ("contradictory gate flags", [], [(EX.gate, TMO.mandatory, Literal(False))],
             "mandatoryValue"),
        ]
        for label, removes, adds, shape in cases:
            with self.subTest(label=label):
                graph = self.graph()
                for triple in removes:
                    graph.remove(triple)
                for triple in adds:
                    graph.add(triple)
                conforms, report, message = validate_published_tmo(graph)
                self.assertFalse(conforms)
                self.assertIn(SHAPES[shape], report.objects(None, SH.sourceShape), message)

    def test_unresolved_and_negative_boundary_can_conform(self):
        graph = self.graph()
        graph.set((EX.assessment, TMO.epistemicState, Literal("UNRESOLVED")))
        graph.set((EX.assessment, TMO.truthScore, Literal("-1.0", datatype=XSD.decimal)))
        graph.remove((None, TMO.supports, None))
        graph.set((EX.gate, TMO.gateState, Literal("UNKNOWN")))
        conforms, _, message = validate_published_tmo(graph)
        self.assertTrue(conforms, message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
