"""
PraDepth Ontology Module
DD7 International GmbH | Patent: PCT/EP2025/080977

Ontological framework for PyraClaw sovereign runtime.
"""

from .pyra_code import (
    CodeCategory,
    ComplexityTier,
    CodeSignature,
    PyraCodeClassifier,
    OntologicalRegistry,
    initialize_pyraclaw_ontology
)

__all__ = [
    "CodeCategory",
    "ComplexityTier",
    "CodeSignature",
    "PyraCodeClassifier",
    "OntologicalRegistry",
    "initialize_pyraclaw_ontology"
]
