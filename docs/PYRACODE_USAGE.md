# PyraCode Ontology Usage Guide

**Speed · Agility · Brilliance | Classification Made Simple**

DD7 International GmbH | Patent: PCT/EP2025/080977

---

## Quick Start

```python
from lib.pradepth.ontology import (
    CodeCategory,
    ComplexityTier,
    PyraCodeClassifier,
    initialize_pyraclaw_ontology
)

# Initialize the pre-configured PyraClaw ontology
registry = initialize_pyraclaw_ontology()

# See what's registered
print(f"Total modules: {len(registry.registry)}")
print(f"PhD-level modules: {len(registry.get_phd_modules())}")
print(f"QDP-sealed modules: {len(registry.get_sealed_modules())}")
```

---

## Classifying Your Code

### 1. ioCode (Input/Output Boundary)

Use for API gateways, protocol adapters, data serialization:

```python
# Classify a simple API gateway
sig = PyraCodeClassifier.classify_iocode(
    module_name="user-api",
    has_api=True
)

print(sig.category)  # CodeCategory.IO_CODE
print(sig.research_domains)  # ["Distributed Systems", "Security"]
print(sig.principles_applied)  # [3, 4, 5, 7]
```

### 2. aCode (Algorithm/Computation)

Use for data processing, ML inference, mathematical operations:

```python
# Classify a standard algorithm
sig = PyraCodeClassifier.classify_acode(
    algorithm_complexity="moderate",
    uses_ml=False
)

# Classify a PhD-level ML algorithm
sig_ml = PyraCodeClassifier.classify_acode(
    algorithm_complexity="phd_level",
    uses_ml=True
)

print(sig_ml.complexity)  # ComplexityTier.PHD_LEVEL
print(sig_ml.research_domains)  # ["AI/ML"]
```

### 3. cCode (Control/Orchestration)

Use for workflow engines, state machines, service coordinators:

```python
# Classify a service orchestrator
sig = PyraCodeClassifier.classify_ccode(
    orchestrates_services=True
)

print(sig.category)  # CodeCategory.C_CODE
print(sig.complexity)  # ComplexityTier.ADVANCED
```

### 4. caCode (Consciousness-Aware)

Use for self-monitoring, adaptive systems, feedback loops:

```python
# Classify RSFS-like recursive feedback system
sig = PyraCodeClassifier.classify_cacode(
    consciousness_layer="recursive-feedback",
    has_feedback=True
)

# Classify neural-inspired system
sig_neural = PyraCodeClassifier.classify_cacode(
    consciousness_layer="neo-cortex",
    has_feedback=True
)

print(sig_neural.complexity)  # ComplexityTier.PHD_LEVEL
print(sig_neural.consciousness_layer)  # "neo-cortex"
```

### 5. pyra_code (Sovereign Sealed)

Use for QDP-sealed, EU AI Act compliant, patent-protected modules:

```python
# Classify a sovereign module
sig = PyraCodeClassifier.classify_pyracode(
    domains=["Cryptography", "Security", "Compliance"],
    principles=[1, 4, 5, 7],
    eu_compliant=True
)

print(sig.category)  # CodeCategory.PYRA_CODE
print(sig.complexity)  # ComplexityTier.DOCTORATE_77
print(sig.qdp_sealed)  # True
```

---

## Working with the Registry

### Register Your Modules

```python
from lib.pradepth.ontology import OntologicalRegistry, PyraCodeClassifier

registry = OntologicalRegistry()

# Register different module types
registry.register(
    "services/my-api/",
    PyraCodeClassifier.classify_iocode("my-api", has_api=True)
)

registry.register(
    "lib/my-algo/",
    PyraCodeClassifier.classify_acode(algorithm_complexity="phd_level", uses_ml=True)
)

registry.register(
    "services/my-orchestrator/",
    PyraCodeClassifier.classify_ccode(orchestrates_services=True)
)
```

### Query the Registry

```python
# Get all modules by category
io_modules = registry.get_by_category(CodeCategory.IO_CODE)
print(f"ioCode modules: {io_modules}")

# Get all PhD-level modules
phd_modules = registry.get_phd_modules()
print(f"PhD-level modules: {phd_modules}")

# Get all QDP-sealed modules
sealed_modules = registry.get_sealed_modules()
print(f"Sealed modules: {sealed_modules}")

# Export full ontology map
ontology = registry.export_ontology()
print(f"Full ontology: {ontology}")
```

---

## Code Signatures

Every module gets a signature that can be sealed:

```python
from lib.pradepth.ontology import CodeSignature, CodeCategory, ComplexityTier

# Create a custom signature
sig = CodeSignature(
    category=CodeCategory.A_CODE,
    complexity=ComplexityTier.PHD_LEVEL,
    research_domains=["AI/ML", "Neuroscience"],
    principles_applied=[1, 11, 23, 77],
    qdp_sealed=False,
    consciousness_layer=None
)

# Export to dict
sig_dict = sig.to_dict()

# Compute cryptographic seal
seal = sig.compute_seal()
print(f"SHA3-256 seal: {seal}")
```

---

## Practical Examples

### Example 1: New Service Classification

You're building a new RAG service. How to classify?

```python
# It's an API gateway (ioCode) with ML backend (aCode)
# Classify the API layer:
api_sig = PyraCodeClassifier.classify_iocode("rag-api", has_api=True)

# Classify the embedding/search algorithm:
algo_sig = PyraCodeClassifier.classify_acode(
    algorithm_complexity="phd_level",  # Vector search is research-grade
    uses_ml=True
)

# Register both
registry.register("services/rag-api/", api_sig)
registry.register("services/rag-api/embeddings.py", algo_sig)
```

### Example 2: Swarm Intelligence

You're building a multi-agent swarm. It has emergent behavior and self-adaptation:

```python
# This is clearly caCode (consciousness-aware)
swarm_sig = PyraCodeClassifier.classify_cacode(
    consciousness_layer="distributed-swarm",
    has_feedback=True
)

registry.register("services/swarm-manager/", swarm_sig)
```

### Example 3: Evidence System

You're building an audit trail with QDP sealing:

```python
# This is pyra_code (sovereign sealed)
evidence_sig = PyraCodeClassifier.classify_pyracode(
    domains=["Cryptography", "Security", "Compliance"],
    principles=[4, 5, 7],  # Fail-safe, defense-in-depth, seal integrity
    eu_compliant=True
)

registry.register("services/evidence-ledger/", evidence_sig)
```

---

## Integration with Documentation

### Auto-Generate Service Badges

```python
def generate_badge(module_path: str, registry: OntologicalRegistry) -> str:
    sig = registry.registry.get(module_path)
    if not sig:
        return "[![Unclassified](badge-gray.svg)]"

    category_colors = {
        CodeCategory.IO_CODE: "blue",
        CodeCategory.A_CODE: "green",
        CodeCategory.C_CODE: "orange",
        CodeCategory.CA_CODE: "purple",
        CodeCategory.PYRA_CODE: "gold"
    }

    color = category_colors[sig.category]
    return f"[![{sig.category.value}](badge-{color}.svg)]"

# Use in README generation
badge = generate_badge("services/rsfs-core/", registry)
print(badge)  # [![caCode](badge-purple.svg)]
```

### Auto-Generate Architecture Docs

```python
def generate_architecture_doc(registry: OntologicalRegistry) -> str:
    doc = "# PyraClaw Architecture by Category\n\n"

    for category in CodeCategory:
        modules = registry.get_by_category(category)
        if modules:
            doc += f"## {category.value}\n\n"
            for module in modules:
                sig = registry.registry[module]
                doc += f"- `{module}` - {sig.complexity.value}\n"
            doc += "\n"

    return doc

# Generate and save
doc = generate_architecture_doc(registry)
with open("docs/ARCHITECTURE_BY_CATEGORY.md", "w") as f:
    f.write(doc)
```

---

## The 77 Principles (Abbreviated)

```python
# Access principles
from lib.pradepth.ontology import PyraCodeClassifier

principles = PyraCodeClassifier.PRINCIPLES

print(principles[1])   # First principles thinking
print(principles[2])   # Occam's razor
print(principles[7])   # Cryptographic seal integrity
print(principles[42])  # Self-referential feedback
print(principles[77])  # Cross-disciplinary synthesis
```

Full list includes principles from:
- Mathematics (topology, category theory, recursion)
- Physics (thermodynamics, quantum mechanics)
- Biology (neural networks, evolutionary algorithms)
- Psychology (cognitive load, attention)
- Philosophy (logic, epistemology)
- And 72 more disciplines...

---

## The 7 Core Domains

```python
from lib.pradepth.ontology import PyraCodeClassifier

domains = PyraCodeClassifier.DOMAINS

# ['AI/ML', 'Cryptography', 'Distributed Systems',
#  'Security', 'Compliance', 'Neuroscience', 'Quantum-Ready']
```

Every pyra_code module spans multiple domains. PhD×7 means PhD-level depth in all seven.

---

## Testing Your Classifications

See `tests/test_ontology.py` for comprehensive test suite:

```bash
python3 -m pytest tests/test_ontology.py -v
```

Tests cover:
- Signature creation and sealing
- All five classification methods
- Registry operations
- Pre-initialized PyraClaw ontology
- Edge cases

---

## Best Practices

### 1. Classify Early

Add classification to module docstrings:

```python
"""
RAG Gateway Service
Classification: ioCode
Complexity: MODERATE
Domains: Distributed Systems, AI/ML
Principles: 3, 4, 7

DD7 International GmbH | Patent: PCT/EP2025/080977
"""
```

### 2. Update on Major Changes

If module evolves from `moderate` to `phd_level`, update classification:

```python
# Before: simple algorithm
old_sig = PyraCodeClassifier.classify_acode("moderate", uses_ml=False)

# After: novel PhD-level approach
new_sig = PyraCodeClassifier.classify_acode("phd_level", uses_ml=True)

registry.register("lib/my-algo/", new_sig)  # Update registry
```

### 3. Use for Architecture Reviews

Filter by complexity tier to identify risk areas:

```python
# Find all PhD-level modules (need extra scrutiny)
phd_modules = registry.get_phd_modules()

# Find all QDP-sealed modules (security-critical)
sealed_modules = registry.get_sealed_modules()
```

### 4. Generate Compliance Reports

For EU AI Act audits:

```python
def generate_compliance_report(registry: OntologicalRegistry):
    sealed = registry.get_sealed_modules()
    report = f"QDP-Sealed Modules: {len(sealed)}\n\n"

    for module in sealed:
        sig = registry.registry[module]
        report += f"- {module}\n"
        report += f"  Domains: {', '.join(sig.research_domains)}\n"
        report += f"  Principles: {sig.principles_applied}\n\n"

    return report
```

---

## Learn More

- [Brand Identity](../brand/PYRACLAW_IDENTITY.md) - Full PyraCode ontology explanation
- [Super_Aware Technology](../SUPER_AWARE_TECHNOLOGY.md) - PhD×7 Doctorate×77 foundation
- [Test Suite](../../tests/test_ontology.py) - Comprehensive examples

---

**PyraCode Ontology**: Every line classified. Every module justified. Zero bloat.

*DD7 International GmbH | Byron Callaghan (Lord B) + Malcolm Carter (Star Seed) + Jan Esderts*
