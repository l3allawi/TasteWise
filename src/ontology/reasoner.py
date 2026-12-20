"""HermiT reasoner runner for OWL inference (Student 1)."""

from __future__ import annotations

from typing import Any

from owlready2 import sync_reasoner_hermit

from src.ontology.loader import load_ontology


def run_reasoner(infer_property_values: bool = True) -> dict[str, Any]:
    """Run HermiT reasoner on the loaded ontology with safe Java error handling."""
    ontology = load_ontology()
    try:
        with ontology:
            sync_reasoner_hermit(infer_property_values=infer_property_values)
        return {
            "success": True,
            "reasoner": "HermiT",
            "message": "Ontology consistency and inferences verified.",
        }
    except Exception as exc:  # Java JRE may not be installed in all environments
        return {
            "success": False,
            "reasoner": "HermiT",
            "message": f"Reasoner skipped or unavailable: {exc}",
        }
