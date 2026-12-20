"""Ontology loading, SPARQL, and graph extraction tests (Student 1)."""

from src.ontology.loader import load_ontology
from src.ontology.queries import execute_sparql, get_dishes, get_ontology_facets, get_ontology_graph


def test_ontology_loading():
    ontology = load_ontology()
    classes = list(ontology.classes())
    individuals = list(ontology.individuals())
    assert len(classes) >= 20
    assert len(individuals) >= 50


def test_extract_dishes():
    dishes = get_dishes()
    assert len(dishes) == 51
    names = {d["name"] for d in dishes}
    assert "MoroccanMintTea" in names
    assert "ChickenTagineWithPreservedLemonAndOlives" in names
    assert "Tanjia" in names
    assert "VegetableTagine" in names


def test_meat_dishes_in_ontology():
    ontology = load_ontology()
    meat_dishes = [d.name for d in ontology.MeatDish.instances()]
    assert len(meat_dishes) >= 1


def test_sparql_execution():
    ontology = load_ontology()
    results = execute_sparql(
        ontology.world,
        """
        PREFIX m: <https://example.org/moroccan-cuisine#>
        SELECT ?dish WHERE { ?dish a m:Tagine . }
        """,
    )
    assert len(results) >= 1


def test_ontology_graph_and_facets():
    graph = get_ontology_graph(max_dishes=20)
    assert len(graph["nodes"]) > 20
    assert len(graph["edges"]) > 20
    facets = get_ontology_facets()
    assert "Morocco" in facets["regions"]
    assert "TagineCooking" in facets["techniques"]
    assert "Halal" in facets["diet_tags"]
