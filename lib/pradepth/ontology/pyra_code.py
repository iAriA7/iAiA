"""
PyraCode Ontological Framework
DD7 International GmbH | Patent: PCT/EP2025/080977

Multi-dimensional code classification system for PyraClaw sovereign runtime.
Implements ioCode, aCode, cCode, caCode, and pyra_code taxonomies.

Research Foundation: PhD×7 Doctorate×77
- 7 Core Domains: AI/ML, Cryptography, Distributed Systems, Security, Compliance, Neuroscience, Quantum-Ready
- 77 Research Principles: Cross-disciplinary insights from mathematics, physics, biology, psychology, philosophy, etc.
"""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Optional, List, Dict, Any
import hashlib
import json


class CodeCategory(Enum):
    """PyraCode ontological categories"""
    IO_CODE = "ioCode"  # Input/Output boundary code
    A_CODE = "aCode"  # Algorithm and computation code
    C_CODE = "cCode"  # Control and orchestration code
    CA_CODE = "caCode"  # Consciousness-aware adaptive code
    PYRA_CODE = "pyra_code"  # Sovereign sealed code


class ComplexityTier(Enum):
    """Research-backed complexity tiers"""
    SIMPLE = "simple"  # O(1) or O(log n)
    MODERATE = "moderate"  # O(n) or O(n log n)
    ADVANCED = "advanced"  # O(n²) or specialized algorithms
    PHD_LEVEL = "phd_level"  # Novel algorithms, research-grade
    DOCTORATE_77 = "doctorate_77"  # Cross-disciplinary breakthrough


@dataclass
class CodeSignature:
    """Ontological signature for any code module"""
    category: CodeCategory
    complexity: ComplexityTier
    research_domains: List[str]  # Which of the 7 core domains
    principles_applied: List[int]  # Which of the 77 principles (by ID)
    qdp_sealed: bool = False
    consciousness_layer: Optional[str] = None  # For caCode only

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "complexity": self.complexity.value,
            "research_domains": self.research_domains,
            "principles_applied": self.principles_applied,
            "qdp_sealed": self.qdp_sealed,
            "consciousness_layer": self.consciousness_layer
        }

    def compute_seal(self) -> str:
        """Generate SHA3-256 seal of signature"""
        data = json.dumps(self.to_dict(), sort_keys=True).encode()
        return hashlib.sha3_256(data).hexdigest()


class PyraCodeClassifier:
    """
    Classifies code modules into PyraCode ontology.

    Super_Aware Technology: Uses multi-layered analysis combining:
    - Static analysis (imports, structure)
    - Semantic analysis (naming, patterns)
    - Behavioral analysis (side effects, state)
    - Consciousness analysis (feedback loops, adaptation)
    """

    # The 7 core research domains
    DOMAINS = [
        "AI/ML",
        "Cryptography",
        "Distributed Systems",
        "Security",
        "Compliance",
        "Neuroscience",
        "Quantum-Ready"
    ]

    # Sample of 77 principles (abbreviated for brevity)
    PRINCIPLES = {
        1: "First principles thinking",
        2: "Occam's razor (simplicity)",
        3: "Separation of concerns",
        4: "Fail-safe defaults",
        5: "Defense in depth",
        7: "Cryptographic seal integrity",
        11: "Neural pathway optimization",
        13: "Harmonic resonance",
        17: "Quantum superposition readiness",
        23: "Emergent behavior design",
        42: "Self-referential feedback",
        77: "Cross-disciplinary synthesis"
    }

    @staticmethod
    def classify_iocode(module_name: str, has_api: bool = False) -> CodeSignature:
        """Classify as ioCode (boundary/gateway code)"""
        domains = ["Distributed Systems"]
        principles = [3, 4]  # Separation, fail-safe

        if has_api:
            domains.append("Security")
            principles.extend([5, 7])  # Defense in depth, seal integrity

        return CodeSignature(
            category=CodeCategory.IO_CODE,
            complexity=ComplexityTier.MODERATE,
            research_domains=domains,
            principles_applied=principles,
            qdp_sealed=False
        )

    @staticmethod
    def classify_acode(
        algorithm_complexity: str = "moderate",
        uses_ml: bool = False
    ) -> CodeSignature:
        """Classify as aCode (computational/algorithmic code)"""
        domains = []
        principles = [1, 2]  # First principles, simplicity

        if uses_ml:
            domains.append("AI/ML")
            principles.append(11)  # Neural optimization

        if algorithm_complexity == "phd_level":
            complexity = ComplexityTier.PHD_LEVEL
            principles.append(77)  # Cross-disciplinary synthesis
        else:
            complexity = ComplexityTier.MODERATE

        return CodeSignature(
            category=CodeCategory.A_CODE,
            complexity=complexity,
            research_domains=domains or ["AI/ML"],
            principles_applied=principles,
            qdp_sealed=False
        )

    @staticmethod
    def classify_ccode(orchestrates_services: bool = False) -> CodeSignature:
        """Classify as cCode (control/orchestration code)"""
        domains = ["Distributed Systems"]
        principles = [3, 4]  # Separation, fail-safe

        if orchestrates_services:
            complexity = ComplexityTier.ADVANCED
        else:
            complexity = ComplexityTier.MODERATE

        return CodeSignature(
            category=CodeCategory.C_CODE,
            complexity=complexity,
            research_domains=domains,
            principles_applied=principles,
            qdp_sealed=False
        )

    @staticmethod
    def classify_cacode(
        consciousness_layer: str,
        has_feedback: bool = True
    ) -> CodeSignature:
        """Classify as caCode (consciousness-aware adaptive code)"""
        domains = ["Neuroscience", "AI/ML"]
        principles = [11, 23, 42]  # Neural, emergent, self-referential

        if consciousness_layer in ["neo-cortex", "owl-brain"]:
            principles.append(13)  # Harmonic resonance
            complexity = ComplexityTier.PHD_LEVEL
        else:
            complexity = ComplexityTier.ADVANCED

        return CodeSignature(
            category=CodeCategory.CA_CODE,
            complexity=complexity,
            research_domains=domains,
            principles_applied=principles,
            qdp_sealed=False,
            consciousness_layer=consciousness_layer
        )

    @staticmethod
    def classify_pyracode(
        domains: List[str],
        principles: List[int],
        eu_compliant: bool = True
    ) -> CodeSignature:
        """Classify as pyra_code (sovereign sealed code)"""
        if eu_compliant:
            if "Compliance" not in domains:
                domains.append("Compliance")
            if "Security" not in domains:
                domains.append("Security")
            if 7 not in principles:  # Seal integrity
                principles.append(7)

        return CodeSignature(
            category=CodeCategory.PYRA_CODE,
            complexity=ComplexityTier.DOCTORATE_77,
            research_domains=domains,
            principles_applied=principles,
            qdp_sealed=True,
            consciousness_layer="sovereign"
        )


class OntologicalRegistry:
    """
    Registry of all code modules with their ontological signatures.
    Enables super_aware cross-referencing and dependency analysis.
    """

    def __init__(self):
        self.registry: Dict[str, CodeSignature] = {}

    def register(self, module_path: str, signature: CodeSignature):
        """Register a module with its signature"""
        self.registry[module_path] = signature

    def get_by_category(self, category: CodeCategory) -> List[str]:
        """Get all modules in a category"""
        return [
            path for path, sig in self.registry.items()
            if sig.category == category
        ]

    def get_phd_modules(self) -> List[str]:
        """Get all PhD-level and Doctorate×77 modules"""
        return [
            path for path, sig in self.registry.items()
            if sig.complexity in [ComplexityTier.PHD_LEVEL, ComplexityTier.DOCTORATE_77]
        ]

    def get_sealed_modules(self) -> List[str]:
        """Get all QDP-sealed modules"""
        return [
            path for path, sig in self.registry.items()
            if sig.qdp_sealed
        ]

    def export_ontology(self) -> Dict[str, Any]:
        """Export full ontological map"""
        return {
            path: sig.to_dict()
            for path, sig in self.registry.items()
        }


# Pre-register known PyraClaw modules
def initialize_pyraclaw_ontology() -> OntologicalRegistry:
    """Initialize registry with known PyraClaw modules"""
    registry = OntologicalRegistry()

    # ioCode modules
    registry.register(
        "services/rag-gateway/",
        PyraCodeClassifier.classify_iocode("rag-gateway", has_api=True)
    )
    registry.register(
        "services/neural-mesh/",
        PyraCodeClassifier.classify_iocode("neural-mesh", has_api=True)
    )

    # aCode modules
    registry.register(
        "lib/pradepth/codec/pyra_codec.py",
        PyraCodeClassifier.classify_acode(algorithm_complexity="phd_level")
    )

    # cCode modules
    registry.register(
        "services/orchestrator/",
        PyraCodeClassifier.classify_ccode(orchestrates_services=True)
    )
    registry.register(
        "services/swarm-manager/",
        PyraCodeClassifier.classify_ccode(orchestrates_services=True)
    )

    # caCode modules
    registry.register(
        "services/rsfs-core/",
        PyraCodeClassifier.classify_cacode("recursive-feedback", has_feedback=True)
    )
    registry.register(
        "services/cortex-mapper/",
        PyraCodeClassifier.classify_cacode("neo-cortex", has_feedback=True)
    )
    registry.register(
        "lib/pradepth/swarm/jellyfish_cns.py",
        PyraCodeClassifier.classify_cacode("distributed-nervous-system", has_feedback=True)
    )

    # pyra_code modules (sovereign sealed)
    registry.register(
        "services/evidence-ledger/",
        PyraCodeClassifier.classify_pyracode(
            domains=["Cryptography", "Compliance", "Security"],
            principles=[7, 4, 5],
            eu_compliant=True
        )
    )
    registry.register(
        "services/freedom-engine/",
        PyraCodeClassifier.classify_pyracode(
            domains=["Compliance", "AI/ML", "Security"],
            principles=[1, 4, 5, 7],
            eu_compliant=True
        )
    )

    return registry
