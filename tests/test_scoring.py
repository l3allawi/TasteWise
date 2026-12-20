"""Scoring, recommender pipeline, profile validation, and FastAPI endpoint tests (Student 2)."""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.engine.profile import UserProfile, validate_profile
from src.engine.recommender import recommend
from src.engine.scoring import calculate_score
from src.ontology.queries import get_dishes

client = TestClient(app)


# ---------------------------------------------------------------------------
# Scoring unit tests (ported from SmartMorocco/tests/test_scoring.py)
# ---------------------------------------------------------------------------
def test_empty_profile_returns_zero():
    profile = UserProfile()
    item = {"regions": ["Morocco"]}
    result = calculate_score(profile, item)
    assert result["score"] == 0
    assert result["reasons"] == []


def test_all_criteria_match_returns_100():
    profile = UserProfile(
        region="Morocco",
        ingredients=["Chicken", "Olive"],
        technique="TagineCooking",
        occasion="Everyday",
        diet_tags=["Halal"],
    )
    item = {
        "regions": ["Morocco"],
        "ingredients": ["Chicken", "Olive"],
        "techniques": ["TagineCooking"],
        "occasions": ["Everyday"],
        "diet_tags": ["Halal"],
    }
    assert calculate_score(profile, item)["score"] == 100


def test_partial_ingredient_match():
    profile = UserProfile(ingredients=["Chicken", "Olive"])
    item = {"ingredients": ["Chicken"]}
    assert calculate_score(profile, item)["score"] == 50


def test_case_insensitive_matching():
    profile = UserProfile(region="Morocco")
    item = {"regions": ["morocco"]}
    assert calculate_score(profile, item)["score"] == 100


def test_unmatched_region_returns_zero():
    profile = UserProfile(region="Marrakech")
    item = {"regions": ["Fes"]}
    assert calculate_score(profile, item)["score"] == 0


def test_all_diet_tags_must_match():
    profile = UserProfile(diet_tags=["Halal", "Vegetarian"])
    item = {"diet_tags": ["Halal"]}
    assert calculate_score(profile, item)["score"] == 0


def test_missing_item_data_returns_zero():
    profile = UserProfile(region="Morocco")
    assert calculate_score(profile, {})["score"] == 0


def test_missing_region_is_ignored():
    profile = UserProfile(region="Morocco", ingredients=["Chicken"])
    item = {"ingredients": ["Chicken"]}
    assert calculate_score(profile, item)["score"] == 100


def test_empty_region_list_is_ignored():
    profile = UserProfile(region="Morocco", ingredients=["Chicken"])
    item = {"regions": [], "ingredients": ["Chicken"]}
    assert calculate_score(profile, item)["score"] == 100


# ---------------------------------------------------------------------------
# Recommender & validation tests
# ---------------------------------------------------------------------------
def test_recommender_top_match():
    profile = UserProfile(
        region="Morocco",
        ingredients=["Chicken", "Olive"],
        technique="TagineCooking",
        occasion="Everyday",
        diet_tags=["Halal"],
    )
    results = recommend(profile=profile, items=get_dishes(), top_n=5)
    assert 0 < len(results) <= 5
    assert results[0]["name"] == "ChickenTagineWithPreservedLemonAndOlives"


def test_multiple_diet_tags():
    profile = UserProfile(diet_tags=["Halal", "GlutenFree"])
    results = recommend(profile, get_dishes())
    assert len(results) == 5
    for result in results:
        assert {"Halal", "GlutenFree"}.issubset(set(result["diet_tags"]))
        assert result["score"] == 100


def test_empty_profile_returns_empty():
    results = recommend(UserProfile(), get_dishes())
    assert len(results) == 0


def test_no_matching_preferences():
    profile = UserProfile(technique="UnknownTechnique", occasion="UnknownOccasion")
    results = recommend(profile, get_dishes())
    assert len(results) == 0


def test_top_n_validation():
    dishes = get_dishes()
    assert len(recommend(UserProfile(region="Morocco"), dishes, top_n=3)) <= 3
    with pytest.raises(ValueError):
        recommend(UserProfile(), dishes, top_n=0)
    with pytest.raises(ValueError):
        recommend(UserProfile(), dishes, top_n=-1)
    with pytest.raises(TypeError):
        recommend(UserProfile(), dishes, top_n="5")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        recommend(UserProfile(), dishes, top_n=True)


def test_invalid_budget_raises():
    with pytest.raises(ValueError):
        validate_profile(UserProfile(budget_level="Extreme"))


# ---------------------------------------------------------------------------
# FastAPI endpoint integration tests
# ---------------------------------------------------------------------------
def test_api_home_and_health():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["status"] == "Running"

    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["dish_count"] == 51


def test_api_dishes_and_graph():
    res = client.get("/dishes")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["count"] == 51

    g = client.get("/ontology/graph")
    assert g.status_code == 200
    g_data = g.json()
    assert len(g_data["nodes"]) > 0
    assert len(g_data["edges"]) > 0


def test_api_recommend():
    payload = {
        "city": "Marrakech",
        "region": "Morocco",
        "cuisine": "Moroccan",
        "dish_type": None,
        "ingredients": ["Chicken", "Olive"],
        "technique": "TagineCooking",
        "occasion": "Everyday",
        "diet_tags": ["Halal"],
        "budget_level": None,
        "min_rating": None,
        "interests": [],
        "top_n": 5,
    }
    res = client.post("/recommend", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["count"] >= 1
    scores = [item["ranking_score"] for item in data["recommendations"]]
    assert scores == sorted(scores, reverse=True)


def test_api_evaluate_and_facets():
    f = client.get("/ontology/facets")
    assert f.status_code == 200
    f_data = f.json()
    assert "Morocco" in f_data["regions"]
    assert "TagineCooking" in f_data["techniques"]

    ev = client.get("/evaluate")
    assert ev.status_code == 200
    ev_data = ev.json()
    assert ev_data["success"] is True
    assert len(ev_data["results"]) == 10
