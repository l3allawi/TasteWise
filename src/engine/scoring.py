"""Weighted semantic scoring with missing-data coverage (Student 2 - Engine Layer)."""

from __future__ import annotations

from typing import Any

from src.utils.config import SCORING_WEIGHTS


def calculate_score(profile: Any, item: dict[str, Any]) -> dict[str, Any]:
    """
    Evaluate compatibility between a UserProfile and a culinary dish item.

    Criteria weights:
        - region: 20
        - ingredients: 25
        - technique: 10
        - occasion: 15
        - diet_tags: 30
    """
    score = 0.0
    available_weight = 0
    requested_weight = 0
    reasons: list[str] = []
    breakdown: dict[str, float] = {
        "region": 0.0,
        "ingredients": 0.0,
        "technique": 0.0,
        "occasion": 0.0,
        "diet_tags": 0.0,
    }

    weights = SCORING_WEIGHTS

    # Region (supports explicit region or city fallback)
    target_region = getattr(profile, "region", None)
    if target_region:
        requested_weight += weights["region"]
        values = item.get("regions") or []
        if values:
            available_weight += weights["region"]
            normalized = {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}
            if target_region.strip().lower() in normalized:
                score += weights["region"]
                breakdown["region"] = 1.0
                reasons.append("Région correspondante")

    # Ingredients
    pref_ingredients = getattr(profile, "ingredients", None) or []
    if pref_ingredients:
        requested_weight += weights["ingredients"]
        values = item.get("ingredients") or []
        if values:
            available_weight += weights["ingredients"]
            item_values = {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}
            preferred = {v.strip().lower() for v in pref_ingredients if isinstance(v, str) and v.strip()}
            matched = preferred & item_values
            if preferred and matched:
                ratio = len(matched) / len(preferred)
                score += weights["ingredients"] * ratio
                breakdown["ingredients"] = round(ratio, 3)
                reasons.append("Ingrédients correspondants: " + ", ".join(sorted(matched)))

    # Technique
    target_technique = getattr(profile, "technique", None)
    if target_technique:
        requested_weight += weights["technique"]
        values = item.get("techniques") or []
        if values:
            available_weight += weights["technique"]
            normalized = {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}
            if target_technique.strip().lower() in normalized:
                score += weights["technique"]
                breakdown["technique"] = 1.0
                reasons.append("Technique correspondante")

    # Occasion
    target_occasion = getattr(profile, "occasion", None)
    if target_occasion:
        requested_weight += weights["occasion"]
        values = item.get("occasions") or []
        if values:
            available_weight += weights["occasion"]
            normalized = {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}
            if target_occasion.strip().lower() in normalized:
                score += weights["occasion"]
                breakdown["occasion"] = 1.0
                reasons.append("Occasion correspondante")

    # Dietary tags
    pref_diets = getattr(profile, "diet_tags", None) or []
    if pref_diets:
        requested_weight += weights["diet_tags"]
        values = item.get("diet_tags") or []
        if values:
            available_weight += weights["diet_tags"]
            item_tags = {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}
            preferred = {v.strip().lower() for v in pref_diets if isinstance(v, str) and v.strip()}
            if preferred and preferred.issubset(item_tags):
                score += weights["diet_tags"]
                breakdown["diet_tags"] = 1.0
                reasons.append("Contraintes alimentaires respectées")

    matching_score = (score / available_weight * 100) if available_weight > 0 else 0.0
    coverage = (available_weight / requested_weight * 100) if requested_weight > 0 else 0.0
    ranking_score = matching_score * (coverage / 100)

    return {
        "score": round(matching_score, 2),
        "coverage": round(coverage, 2),
        "ranking_score": round(ranking_score, 2),
        "reasons": reasons,
        "breakdown": breakdown,
    }
