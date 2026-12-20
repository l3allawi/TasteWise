"""FastAPI application exposing ontology & dish recommendation endpoints (Student 2)."""

from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.api.schemas import (
    DishesResponse,
    OntologyGraphResponse,
    RecommendResponse,
    StatusResponse,
)
from src.engine.profile import UserProfile, validate_profile
from src.engine.recommender import recommend
from src.ontology.queries import get_dishes, get_ontology_facets, get_ontology_graph
from src.utils.config import API_TITLE, API_VERSION, TEST_PROFILES_PATH

app = FastAPI(
    title=API_TITLE,
    description="Ontology-Based Moroccan Dish Recommendation System",
    version=API_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=StatusResponse)
def home():
    return {
        "message": "Welcome to Smart Morocco API",
        "status": "Running",
        "version": API_VERSION,
    }


@app.get("/health")
def health():
    dishes = get_dishes()
    return {
        "status": "ok",
        "version": API_VERSION,
        "dish_count": len(dishes),
    }


@app.get("/dishes", response_model=DishesResponse)
def get_all_dishes():
    try:
        dishes = get_dishes()
        return {"success": True, "count": len(dishes), "dishes": dishes}
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to retrieve dishes")


@app.get("/places", response_model=DishesResponse)
def get_all_places_alias():
    """Alias matching the project-plan contract (`/places`) returning OWL dishes."""
    return get_all_dishes()


@app.post("/recommend", response_model=RecommendResponse)
def get_recommendations(profile: UserProfile):
    try:
        validate_profile(profile)
        dishes = get_dishes()
        top_n = profile.top_n if profile.top_n is not None else 5
        results = recommend(profile=profile, items=dishes, top_n=top_n)
        return {
            "success": True,
            "message": "Recommendations generated successfully",
            "count": len(results),
            "recommendations": results,
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to generate recommendations")


@app.get("/ontology/graph", response_model=OntologyGraphResponse)
def ontology_graph(max_dishes: int = 24):
    try:
        graph = get_ontology_graph(max_dishes=max(5, min(60, max_dishes)))
        facets = get_ontology_facets()
        return {**graph, "facets": facets}
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to build ontology graph")


@app.get("/ontology/facets")
def ontology_facets():
    try:
        return get_ontology_facets()
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to extract ontology facets")


@app.get("/evaluate")
def evaluate_profiles():
    """Evaluate precision@5 across curated profiles in data/test_profiles.json."""
    try:
        if not TEST_PROFILES_PATH.exists():
            return {"success": True, "results": []}
        profiles = json.loads(TEST_PROFILES_PATH.read_text(encoding="utf-8"))
        dishes = get_dishes()
        rows = []
        for entry in profiles:
            prof = UserProfile(**entry["profile"])
            recs = recommend(prof, dishes, top_n=5)
            rec_names = [r["name"] for r in recs]
            expected = set(entry.get("expected_dishes") or [])
            hits = sum(1 for n in rec_names if n in expected)
            p_at_5 = round(hits / 5.0, 2)
            rows.append(
                {
                    "Profile": entry["name"],
                    "Precision@5": p_at_5,
                    "TopMatch": rec_names[0] if rec_names else None,
                    "TopScore": recs[0]["ranking_score"] if recs else 0.0,
                }
            )
        return {"success": True, "results": rows}
    except Exception:
        raise HTTPException(status_code=500, detail="Unable to run evaluation")
