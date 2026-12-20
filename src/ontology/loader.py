"""OWL ontology loader using Owlready2 (Student 1 - Knowledge Layer)."""

from functools import lru_cache

from owlready2 import get_ontology

from src.utils.config import ONTOLOGY_IRI, ONTOLOGY_PATH


@lru_cache(maxsize=1)
def load_ontology():
    """Load and cache the Moroccan cuisine OWL ontology from disk."""
    if not ONTOLOGY_PATH.exists():
        raise FileNotFoundError(f"Ontology file not found: {ONTOLOGY_PATH}")

    with ONTOLOGY_PATH.open("rb") as ontology_file:
        ontology = get_ontology(ONTOLOGY_IRI).load(
            fileobj=ontology_file,
            format="owl",
        )
    return ontology
