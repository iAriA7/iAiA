"""
Test suite for PyraCode Ontology Classifier
DD7 International GmbH | Patent: PCT/EP2025/080977

Tests the multi-dimensional code classification system.
"""

import pytest
from lib.pradepth.ontology.pyra_code import (
    CodeCategory,
    ComplexityTier,
    CodeSignature,
    PyraCodeClassifier,
    OntologicalRegistry,
    initialize_pyraclaw_ontology
)


class TestCodeSignature:
    """Test CodeSignature data structure"""

    def test_signature_creation(self):
        sig = CodeSignature(
            category=CodeCategory.IO_CODE,
            complexity=ComplexityTier.MODERATE,
            research_domains=["Distributed Systems"],
            principles_applied=[3, 4],
            qdp_sealed=False
        )
        assert sig.category == CodeCategory.IO_CODE
        assert sig.complexity == ComplexityTier.MODERATE
        assert len(sig.research_domains) == 1
        assert len(sig.principles_applied) == 2

    def test_signature_to_dict(self):
        sig = CodeSignature(
            category=CodeCategory.A_CODE,
            complexity=ComplexityTier.PHD_LEVEL,
            research_domains=["AI/ML"],
            principles_applied=[1, 2, 77],
            qdp_sealed=False
        )
        d = sig.to_dict()
        assert d["category"] == "aCode"
        assert d["complexity"] == "phd_level"
        assert "AI/ML" in d["research_domains"]
        assert 77 in d["principles_applied"]

    def test_signature_seal(self):
        sig = CodeSignature(
            category=CodeCategory.PYRA_CODE,
            complexity=ComplexityTier.DOCTORATE_77,
            research_domains=["Cryptography", "Security"],
            principles_applied=[7],
            qdp_sealed=True
        )
        seal = sig.compute_seal()
        assert isinstance(seal, str)
        assert len(seal) == 64  # SHA3-256 hex length

    def test_signature_seal_deterministic(self):
        """Same signature should produce same seal"""
        sig1 = CodeSignature(
            category=CodeCategory.C_CODE,
            complexity=ComplexityTier.MODERATE,
            research_domains=["Distributed Systems"],
            principles_applied=[3],
            qdp_sealed=False
        )
        sig2 = CodeSignature(
            category=CodeCategory.C_CODE,
            complexity=ComplexityTier.MODERATE,
            research_domains=["Distributed Systems"],
            principles_applied=[3],
            qdp_sealed=False
        )
        assert sig1.compute_seal() == sig2.compute_seal()


class TestPyraCodeClassifier:
    """Test classification methods"""

    def test_classify_iocode_basic(self):
        sig = PyraCodeClassifier.classify_iocode("test-gateway", has_api=False)
        assert sig.category == CodeCategory.IO_CODE
        assert sig.complexity == ComplexityTier.MODERATE
        assert "Distributed Systems" in sig.research_domains
        assert 3 in sig.principles_applied  # Separation of concerns

    def test_classify_iocode_with_api(self):
        sig = PyraCodeClassifier.classify_iocode("test-api", has_api=True)
        assert sig.category == CodeCategory.IO_CODE
        assert "Security" in sig.research_domains
        assert 5 in sig.principles_applied  # Defense in depth
        assert 7 in sig.principles_applied  # Seal integrity

    def test_classify_acode_moderate(self):
        sig = PyraCodeClassifier.classify_acode(
            algorithm_complexity="moderate",
            uses_ml=False
        )
        assert sig.category == CodeCategory.A_CODE
        assert sig.complexity == ComplexityTier.MODERATE
        assert 1 in sig.principles_applied  # First principles
        assert 2 in sig.principles_applied  # Simplicity

    def test_classify_acode_phd_level(self):
        sig = PyraCodeClassifier.classify_acode(
            algorithm_complexity="phd_level",
            uses_ml=True
        )
        assert sig.category == CodeCategory.A_CODE
        assert sig.complexity == ComplexityTier.PHD_LEVEL
        assert "AI/ML" in sig.research_domains
        assert 11 in sig.principles_applied  # Neural optimization
        assert 77 in sig.principles_applied  # Cross-disciplinary

    def test_classify_ccode_basic(self):
        sig = PyraCodeClassifier.classify_ccode(orchestrates_services=False)
        assert sig.category == CodeCategory.C_CODE
        assert sig.complexity == ComplexityTier.MODERATE
        assert "Distributed Systems" in sig.research_domains

    def test_classify_ccode_orchestrator(self):
        sig = PyraCodeClassifier.classify_ccode(orchestrates_services=True)
        assert sig.category == CodeCategory.C_CODE
        assert sig.complexity == ComplexityTier.ADVANCED

    def test_classify_cacode_basic(self):
        sig = PyraCodeClassifier.classify_cacode(
            consciousness_layer="basic-feedback",
            has_feedback=True
        )
        assert sig.category == CodeCategory.CA_CODE
        assert sig.complexity == ComplexityTier.ADVANCED
        assert "Neuroscience" in sig.research_domains
        assert "AI/ML" in sig.research_domains
        assert 23 in sig.principles_applied  # Emergent behavior
        assert 42 in sig.principles_applied  # Self-referential

    def test_classify_cacode_advanced(self):
        sig = PyraCodeClassifier.classify_cacode(
            consciousness_layer="neo-cortex",
            has_feedback=True
        )
        assert sig.category == CodeCategory.CA_CODE
        assert sig.complexity == ComplexityTier.PHD_LEVEL
        assert 13 in sig.principles_applied  # Harmonic resonance
        assert sig.consciousness_layer == "neo-cortex"

    def test_classify_pyracode_compliant(self):
        sig = PyraCodeClassifier.classify_pyracode(
            domains=["Cryptography"],
            principles=[1, 2],
            eu_compliant=True
        )
        assert sig.category == CodeCategory.PYRA_CODE
        assert sig.complexity == ComplexityTier.DOCTORATE_77
        assert sig.qdf_sealed is True
        assert "Compliance" in sig.research_domains
        assert "Security" in sig.research_domains
        assert 7 in sig.principles_applied  # Seal integrity

    def test_classify_pyracode_non_compliant(self):
        sig = PyraCodeClassifier.classify_pyracode(
            domains=["AI/ML"],
            principles=[1],
            eu_compliant=False
        )
        assert sig.category == CodeCategory.PYRA_CODE
        assert "Compliance" not in sig.research_domains


class TestOntologicalRegistry:
    """Test registry operations"""

    def test_registry_creation(self):
        registry = OntologicalRegistry()
        assert len(registry.registry) == 0

    def test_register_module(self):
        registry = OntologicalRegistry()
        sig = PyraCodeClassifier.classify_iocode("test", has_api=False)
        registry.register("services/test-service/", sig)
        assert len(registry.registry) == 1
        assert "services/test-service/" in registry.registry

    def test_get_by_category(self):
        registry = OntologicalRegistry()

        # Register different categories
        io_sig = PyraCodeClassifier.classify_iocode("io", has_api=False)
        a_sig = PyraCodeClassifier.classify_acode()
        c_sig = PyraCodeClassifier.classify_ccode()

        registry.register("services/io/", io_sig)
        registry.register("services/algo/", a_sig)
        registry.register("services/control/", c_sig)

        io_modules = registry.get_by_category(CodeCategory.IO_CODE)
        assert len(io_modules) == 1
        assert "services/io/" in io_modules

        a_modules = registry.get_by_category(CodeCategory.A_CODE)
        assert len(a_modules) == 1

    def test_get_phd_modules(self):
        registry = OntologicalRegistry()

        # Register PhD-level module
        phd_sig = PyraCodeClassifier.classify_acode(
            algorithm_complexity="phd_level",
            uses_ml=True
        )
        moderate_sig = PyraCodeClassifier.classify_acode(
            algorithm_complexity="moderate",
            uses_ml=False
        )

        registry.register("lib/phd-algo/", phd_sig)
        registry.register("lib/simple-algo/", moderate_sig)

        phd_modules = registry.get_phd_modules()
        assert len(phd_modules) == 1
        assert "lib/phd-algo/" in phd_modules

    def test_get_sealed_modules(self):
        registry = OntologicalRegistry()

        # Register sealed module
        sealed_sig = PyraCodeClassifier.classify_pyracode(
            domains=["Cryptography"],
            principles=[7],
            eu_compliant=True
        )
        unsealed_sig = PyraCodeClassifier.classify_iocode("test", has_api=False)

        registry.register("services/evidence/", sealed_sig)
        registry.register("services/api/", unsealed_sig)

        sealed = registry.get_sealed_modules()
        assert len(sealed) == 1
        assert "services/evidence/" in sealed

    def test_export_ontology(self):
        registry = OntologicalRegistry()
        sig = PyraCodeClassifier.classify_iocode("test", has_api=False)
        registry.register("services/test/", sig)

        exported = registry.export_ontology()
        assert "services/test/" in exported
        assert exported["services/test/"]["category"] == "ioCode"


class TestInitializeOntology:
    """Test pre-initialized PyraClaw ontology"""

    def test_initialization(self):
        registry = initialize_pyraclaw_ontology()
        assert len(registry.registry) > 0

    def test_known_modules_registered(self):
        registry = initialize_pyraclaw_ontology()

        # Check ioCode modules
        assert "services/rag-gateway/" in registry.registry
        assert "services/neural-mesh/" in registry.registry

        # Check aCode modules
        assert "lib/pradepth/codec/pyra_codec.py" in registry.registry

        # Check cCode modules
        assert "services/orchestrator/" in registry.registry
        assert "services/swarm-manager/" in registry.registry

        # Check caCode modules
        assert "services/rsfs-core/" in registry.registry
        assert "services/cortex-mapper/" in registry.registry

        # Check pyra_code modules
        assert "services/evidence-ledger/" in registry.registry
        assert "services/freedom-engine/" in registry.registry

    def test_rsfs_is_cacode(self):
        registry = initialize_pyraclaw_ontology()
        rsfs_sig = registry.registry["services/rsfs-core/"]
        assert rsfs_sig.category == CodeCategory.CA_CODE
        assert rsfs_sig.consciousness_layer == "recursive-feedback"

    def test_evidence_is_pyracode(self):
        registry = initialize_pyraclaw_ontology()
        evidence_sig = registry.registry["services/evidence-ledger/"]
        assert evidence_sig.category == CodeCategory.PYRA_CODE
        assert evidence_sig.qdf_sealed is True
        assert "Cryptography" in evidence_sig.research_domains

    def test_pyra_codec_is_phd_level(self):
        registry = initialize_pyraclaw_ontology()
        codec_sig = registry.registry["lib/pradepth/codec/pyra_codec.py"]
        assert codec_sig.category == CodeCategory.A_CODE
        assert codec_sig.complexity == ComplexityTier.PHD_LEVEL


class TestComplexityTiers:
    """Test complexity tier logic"""

    def test_simple_tier(self):
        assert ComplexityTier.SIMPLE.value == "simple"

    def test_phd_level_tier(self):
        assert ComplexityTier.PHD_LEVEL.value == "phd_level"

    def test_doctorate_77_tier(self):
        assert ComplexityTier.DOCTORATE_77.value == "doctorate_77"


class TestResearchDomains:
    """Test research domains"""

    def test_seven_core_domains(self):
        domains = PyraCodeClassifier.DOMAINS
        assert len(domains) == 7
        assert "AI/ML" in domains
        assert "Cryptography" in domains
        assert "Distributed Systems" in domains
        assert "Security" in domains
        assert "Compliance" in domains
        assert "Neuroscience" in domains
        assert "Quantum-Ready" in domains


class TestResearchPrinciples:
    """Test 77 research principles"""

    def test_principle_1_first_principles(self):
        assert PyraCodeClassifier.PRINCIPLES[1] == "First principles thinking"

    def test_principle_77_cross_disciplinary(self):
        assert PyraCodeClassifier.PRINCIPLES[77] == "Cross-disciplinary synthesis"

    def test_principle_42_self_referential(self):
        assert PyraCodeClassifier.PRINCIPLES[42] == "Self-referential feedback"

    def test_principle_7_seal_integrity(self):
        assert PyraCodeClassifier.PRINCIPLES[7] == "Cryptographic seal integrity"


class TestEdgeCases:
    """Test edge cases and error conditions"""

    def test_empty_domains(self):
        sig = CodeSignature(
            category=CodeCategory.IO_CODE,
            complexity=ComplexityTier.SIMPLE,
            research_domains=[],
            principles_applied=[],
            qdf_sealed=False
        )
        assert len(sig.research_domains) == 0

    def test_many_principles(self):
        all_principles = list(PyraCodeClassifier.PRINCIPLES.keys())
        sig = CodeSignature(
            category=CodeCategory.PYRA_CODE,
            complexity=ComplexityTier.DOCTORATE_77,
            research_domains=PyraCodeClassifier.DOMAINS,
            principles_applied=all_principles,
            qdp_sealed=True
        )
        assert len(sig.principles_applied) > 5

    def test_consciousness_layer_optional(self):
        sig = CodeSignature(
            category=CodeCategory.IO_CODE,
            complexity=ComplexityTier.MODERATE,
            research_domains=["Distributed Systems"],
            principles_applied=[3],
            qdp_sealed=False,
            consciousness_layer=None
        )
        assert sig.consciousness_layer is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
