"""Ontology extraction, SPARQL execution, and knowledge-graph export (Student 1)."""

from __future__ import annotations

from typing import Any

from src.ontology.loader import load_ontology


# Approximate GPS hubs for OWL region individuals so the UI map plots real dishes accurately
REGION_COORDINATES: dict[str, tuple[float, float]] = {
    "Morocco": (31.6295, -7.9811),
    "Marrakech": (31.6295, -7.9811),
    "Fes": (34.0331, -5.0003),
    "Souss": (30.4278, -9.5981),
    "AtlanticCoast": (31.5085, -9.7595),
}


def _first_value(value: Any) -> Any:
    if isinstance(value, list):
        return value[0] if value else None
    return value


def get_dishes() -> list[dict[str, Any]]:
    """Extract all Dish individuals and semantic properties from the OWL ontology."""
    ontology = load_ontology()
    dishes: list[dict[str, Any]] = []

    description_property = ontology.search_one(iri="*description")

    for dish in ontology.Dish.instances():
        description = description_property[dish] if description_property else []
        description = _first_value(description)
        prep_time = _first_value(getattr(dish, "prepTimeMinutes", None))
        heat_level = _first_value(getattr(dish, "heatLevel", None))
        is_spicy = _first_value(getattr(dish, "isSpicy", None))

        classes = [
            cls.name for cls in getattr(dish, "is_a", []) if hasattr(cls, "name") and cls.name != "Thing"
        ]
        regions = [item.name for item in getattr(dish, "hasRegion", [])]
        primary_region = regions[0] if regions else "Morocco"
        lat, lon = REGION_COORDINATES.get(primary_region, REGION_COORDINATES["Morocco"])

        dishes.append(
            {
                "name": dish.name,
                "type": "Dish",
                "category": classes[0] if classes else "Dish",
                "classes": classes,
                "description": str(description) if description is not None else None,
                "prep_time": int(prep_time) if prep_time is not None else None,
                "heat_level": int(heat_level) if heat_level is not None else None,
                "is_spicy": bool(is_spicy) if is_spicy is not None else False,
                "ingredients": [item.name for item in getattr(dish, "hasIngredient", [])],
                "regions": regions,
                "techniques": [item.name for item in getattr(dish, "usesTechnique", [])],
                "occasions": [item.name for item in getattr(dish, "servedDuring", [])],
                "diet_tags": [item.name for item in getattr(dish, "suitableFor", [])],
                "courses": [item.name for item in getattr(dish, "course", [])],
                "flavors": [item.name for item in getattr(dish, "hasFlavor", [])],
                "influences": [item.name for item in getattr(dish, "hasInfluence", [])],
                "lat": lat,
                "lon": lon,
            }
        )

    dishes.sort(key=lambda d: d["name"])
    return dishes


def get_ontology_facets() -> dict[str, list[str]]:
    """Return sorted distinct facet values present in the OWL ontology."""
    dishes = get_dishes()
    return {
        "dish_classes": sorted({c for d in dishes for c in d.get("classes", [])}),
        "regions": sorted({r for d in dishes for r in d.get("regions", [])}),
        "ingredients": sorted({i for d in dishes for i in d.get("ingredients", [])}),
        "techniques": sorted({t for d in dishes for t in d.get("techniques", [])}),
        "occasions": sorted({o for d in dishes for o in d.get("occasions", [])}),
        "diet_tags": sorted({t for d in dishes for t in d.get("diet_tags", [])}),
        "flavors": sorted({f for d in dishes for f in d.get("flavors", [])}),
    }


def execute_sparql(world, sparql_query: str) -> list[Any]:
    """Execute a SPARQL query on the Owlready2 world."""
    results = world.sparql(sparql_query)
    return list(results)


def get_ontology_graph(max_dishes: int = 24) -> dict[str, list[dict[str, str]]]:
    """Build a {nodes, edges} representation from the live OWL ontology for visualization."""
    ontology = load_ontology()
    nodes: dict[str, dict[str, str]] = {}
    edges: list[dict[str, str]] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def add_node(node_id: str, label: str, node_type: str, desc: str) -> None:
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "label": label,
                "type": node_type,
                "desc": desc,
            }

    def add_edge(src: str, dst: str, label: str) -> None:
        key = (src, dst, label)
        if src in nodes and dst in nodes and key not in seen_edges:
            seen_edges.add(key)
            edges.append({"source": src, "target": dst, "label": label})

    # Core classes & subClassOf hierarchy
    core_roots = {"Dish", "Ingredient", "Region", "Technique", "Occasion", "DietTag", "FlavorProfile"}
    for cls in ontology.classes():
        cname = cls.name
        if cname in core_roots:
            ntype = "RootClass" if cname == "Dish" else "Class"
        else:
            ntype = "Subclass"
        add_node(cname, cname, ntype, f"OWL Class: {cname}")

    for cls in ontology.classes():
        for parent in getattr(cls, "is_a", []):
            if hasattr(parent, "name") and parent.name != "Thing":
                add_node(parent.name, parent.name, "Class", f"OWL Class: {parent.name}")
                add_edge(cls.name, parent.name, "subClassOf")

    # Dish individuals & semantic relations
    dishes = get_dishes()[:max_dishes]
    for d in dishes:
        dname = d["name"]
        add_node(dname, dname, "Dish", d.get("description") or f"Moroccan dish: {dname}")

        for cls_name in d.get("classes", [])[:1]:
            add_node(cls_name, cls_name, "Subclass", f"Dish category: {cls_name}")
            add_edge(dname, cls_name, "rdf:type")

        for reg in d.get("regions", []):
            add_node(reg, reg, "City", f"Moroccan culinary region: {reg}")
            add_edge(dname, reg, "hasRegion")

        for tech in d.get("techniques", []):
            add_node(tech, tech, "Technique", f"Cooking technique: {tech}")
            add_edge(dname, tech, "usesTechnique")

        for occ in d.get("occasions", [])[:2]:
            add_node(occ, occ, "Occasion", f"Culinary occasion: {occ}")
            add_edge(dname, occ, "servedDuring")

        for tag in d.get("diet_tags", [])[:3]:
            add_node(tag, tag, "Diet", f"Dietary classification: {tag}")
            add_edge(dname, tag, "suitableFor")

        for ing in d.get("ingredients", [])[:4]:
            add_node(ing, ing, "Ingredient", f"Ingredient: {ing}")
            add_edge(dname, ing, "hasIngredient")

    return {"nodes": list(nodes.values()), "edges": edges}
