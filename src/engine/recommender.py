"""Dish recommendation pipeline (Student 2 - Engine Layer)."""

from __future__ import annotations

from typing import Any

from src.engine.scoring import calculate_score


def recommend(profile: Any, items: list[dict[str, Any]], top_n: int = 5) -> list[dict[str, Any]]:
    """Score, filter, and rank candidate dishes for a UserProfile."""
    if isinstance(top_n, bool) or not isinstance(top_n, int):
        raise TypeError("top_n must be an integer")
    if top_n <= 0:
        raise ValueError("top_n must be greater than zero")

    # Optional dish_type / category pre-filter if explicitly supplied
    req_dish_type = (getattr(profile, "dish_type", None) or "").strip().lower()

    recommendations: list[dict[str, Any]] = []
    for item in items:
        if req_dish_type:
            classes = {c.lower() for c in (item.get("classes") or [])}
            cat = str(item.get("category") or "").lower()
            if req_dish_type != cat and req_dish_type not in classes:
                continue

        result = calculate_score(profile, item)
        if result["score"] <= 0:
            continue

        recommendations.append(
            {
                "name": item.get("name"),
                "type": item.get("type", "Dish"),
                "category": item.get("category", "Dish"),
                "classes": item.get("classes", []),
                "description": item.get("description"),
                "prep_time": item.get("prep_time"),
                "heat_level": item.get("heat_level"),
                "is_spicy": item.get("is_spicy", False),
                "ingredients": item.get("ingredients", []),
                "regions": item.get("regions", []),
                "techniques": item.get("techniques", []),
                "occasions": item.get("occasions", []),
                "diet_tags": item.get("diet_tags", []),
                "courses": item.get("courses", []),
                "flavors": item.get("flavors", []),
                "lat": item.get("lat"),
                "lon": item.get("lon"),
                "score": result["score"],
                "coverage": result["coverage"],
                "ranking_score": result["ranking_score"],
                "reasons": result["reasons"],
                "breakdown": result["breakdown"],
            }
        )

    recommendations.sort(
        key=lambda x: (x["ranking_score"], x["coverage"], x["score"]),
        reverse=True,
    )
    return recommendations[:top_n]
