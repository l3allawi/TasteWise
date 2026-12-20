"""
TasteWise AI — Moroccan Dish Ontology Recommender (Student 3 · Presentation Layer)
================================================================================
Clean Streamlit frontend connected to Student 2's FastAPI backend (`/dishes`,
`/recommend`, `/ontology/graph`, `/ontology/facets`, `/evaluate`) and backed by
Student 1's real Moroccan Cuisine OWL ontology (`data/ontology/cuisine_marocain.owl`).

Includes an automatic offline Demo Mode when the backend server is stopped.

Run backend:
    uvicorn src.api.main:app --reload   # http://127.0.0.1:8000

Run frontend:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import base64
import html
import json
import re
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Optional visualization libraries (listed in requirements.txt)
# ---------------------------------------------------------------------------
try:
    import altair as alt

    HAS_ALTAIR = True
except Exception:
    alt = None  # type: ignore[assignment]
    HAS_ALTAIR = False

try:
    import folium

    HAS_FOLIUM = True
except Exception:
    folium = None  # type: ignore[assignment]
    HAS_FOLIUM = False

try:
    from pyvis.network import Network

    HAS_PYVIS = True
except Exception:
    Network = None  # type: ignore[assignment]
    HAS_PYVIS = False


# ===========================================================================
# 1. PAGE CONFIG, CONSTANTS & CLEAN SVG ICON LIBRARY
# ===========================================================================
st.set_page_config(
    page_title="TasteWise AI · Moroccan Culinary Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

ONTOLOGY_PREFIX = "https://example.org/moroccan-cuisine#"
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
DISH_ASSETS_DIR = ASSETS_DIR / "dishes"

# Map OWL dish names (and demo IDs) to our generated food photographs in app/assets/dishes/
DISH_PHOTO_ALIASES: dict[str, str] = {
    "Mrouzia": "dish_tagine_mrouzia",
    "SevenVegetableCouscous": "dish_couscous_seven_veg",
    "CouscousTfaya": "dish_couscous_seven_veg",
    "ChickenTagineWithPreservedLemonAndOlives": "dish_chicken_lemon_tagine",
    "SardineBallsTagine": "dish_sardine_chermoula",
    "FishTagineWithChermoula": "dish_sardine_chermoula",
    "Harira": "dish_harira_soup",
    "SeafoodBastilla": "dish_pastilla_seafood",
    "Amlou": "dish_amlou_breakfast",
}

ICONS: dict[str, str] = {
    "brand": (
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="3"/><circle cx="19" cy="5" r="2"/>'
        '<circle cx="5" cy="19" r="2"/><line x1="14.2" y1="9.8" x2="17.5" y2="6.5"/>'
        '<line x1="6.5" y1="17.5" x2="9.8" y2="14.2"/>'
        '<circle cx="5" cy="5" r="2"/><line x1="6.5" y1="6.5" x2="9.8" y2="9.8"/></svg>'
    ),
    "pin": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/>'
        '<circle cx="12" cy="10" r="3"/></svg>'
    ),
    "check": (
        '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="20 6 9 17 4 12"/></svg>'
    ),
    "info": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/>'
        '<line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
    ),
    "sliders": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>'
        '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
        '<line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>'
        '<line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/>'
        '<line x1="17" y1="16" x2="23" y2="16"/></svg>'
    ),
    "layers": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "code": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>'
    ),
    "map": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"/>'
        '<line x1="8" y1="2" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="22"/></svg>'
    ),
    "graph": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/>'
        '<circle cx="18" cy="19" r="3"/><line x1="8.6" y1="13.5" x2="15.4" y2="17.5"/>'
        '<line x1="15.4" y1="6.5" x2="8.6" y2="10.5"/></svg>'
    ),
    "chart": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/>'
        '<line x1="6" y1="20" x2="6" y2="14"/></svg>'
    ),
    "database": (
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>'
        '<path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>'
    ),
    "lightbulb": (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9 18h6"/><path d="M10 22h4"/>'
        '<path d="M12 2a7 7 0 0 0-4 12.7c.7.5 1 1.3 1 2.1V17h6v-.2c0-.8.3-1.6 1-2.1A7 7 0 0 0 12 2z"/></svg>'
    ),
    "clock": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
    ),
    "flame": (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 '
        '.5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>'
    ),
}


def svg_icon(name: str, extra_style: str = "") -> str:
    """Return an inline stroke SVG wrapped for crisp vertical alignment."""
    return f"<span class='ui-icon' style='{extra_style}'>{ICONS.get(name, '')}</span>"


def render_html(markup: str) -> None:
    """Strip leading indentation from each HTML line so CommonMark never parses it as a code block."""
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def pretty_name(owl_name: str) -> str:
    """Format OWL CamelCase identifiers into readable dish names."""
    if " " in owl_name:
        return owl_name
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", owl_name).strip()


# Real OWL Region GPS coordinates
REGION_COORDINATES: dict[str, tuple[float, float]] = {
    "Morocco": (31.6295, -7.9811),
    "Marrakech": (31.6295, -7.9811),
    "Fes": (34.0331, -5.0003),
    "Souss": (30.4278, -9.5981),
    "AtlanticCoast": (31.5085, -9.7595),
}

DEFAULT_REGIONS = ["Morocco", "Marrakech", "Fes", "Souss", "AtlanticCoast"]

DEFAULT_DISH_CLASSES = [
    "Tagine",
    "CouscousDish",
    "Soup",
    "Salad",
    "Pastry",
    "Cookie",
    "Bread",
    "Stew",
    "Beverage",
    "Snack",
    "Dessert",
    "MeatDish",
    "PastaDish",
    "Condiment",
    "Preserve",
]

DEFAULT_INGREDIENTS = [
    "Almond",
    "Aniseed",
    "ArganOil",
    "Beef",
    "Beetroot",
    "Butter",
    "Cabbage",
    "Carrot",
    "Celery",
    "Chicken",
    "Chickpea",
    "Cilantro",
    "Cinnamon",
    "Couscous",
    "Cucumber",
    "Cumin",
    "Date",
    "Egg",
    "Eggplant",
    "FavaBean",
    "Fenugreek",
    "Flour",
    "Garlic",
    "Ginger",
    "GreenPepper",
    "GreenTea",
    "Honey",
    "Lamb",
    "Lemon",
    "Lentil",
    "Milk",
    "Mint",
    "Olive",
    "OliveOil",
    "Onion",
    "Orange",
    "OrangeBlossomWater",
    "Paprika",
    "Parsley",
    "Potato",
    "PreservedLemon",
    "Prune",
    "Raisin",
    "RasElHanout",
    "Saffron",
    "Sardine",
    "Semolina",
    "SesameSeed",
    "Shrimp",
    "Smen",
    "Sugar",
    "Tomato",
    "Turmeric",
    "Turnip",
    "Vermicelli",
    "Warqa",
    "WhiteFish",
    "Zucchini",
]

DEFAULT_TECHNIQUES = [
    "Baking",
    "Brewing",
    "Frying",
    "Griddling",
    "Grilling",
    "Marinating",
    "MechouiRoasting",
    "Preserving",
    "Roasting",
    "Simmering",
    "SlowCooking",
    "Steaming",
    "TagineCooking",
    "TanjiaMethod",
]

DEFAULT_OCCASIONS = [
    "Everyday",
    "Ramadan",
    "Friday",
    "Hospitality",
    "Wedding",
    "EidAlAdha",
    "EidAlFitr",
    "Childbirth",
    "Sabbath",
]

DEFAULT_DIETS = [
    "Halal",
    "Vegetarian",
    "Vegan",
    "GlutenFree",
    "DairyFree",
    "NutFree",
    "Kosher",
]

# Weights aligned 100% with Student 2's scoring.py (total = 100)
SCORING_WEIGHTS = {
    "region": 20,
    "ingredients": 25,
    "technique": 10,
    "occasion": 15,
    "diet_tags": 30,
}

NODE_PALETTE: dict[str, dict[str, str]] = {
    "RootClass": {"color": "#0F172A", "shape": "diamond"},
    "Class": {"color": "#4F46E5", "shape": "dot"},
    "Subclass": {"color": "#6366F1", "shape": "dot"},
    "Dish": {"color": "#0D9488", "shape": "box"},
    "Ingredient": {"color": "#D97706", "shape": "triangle"},
    "City": {"color": "#2563EB", "shape": "hexagon"},
    "Technique": {"color": "#7C3AED", "shape": "ellipse"},
    "Occasion": {"color": "#0891B2", "shape": "ellipse"},
    "Diet": {"color": "#059669", "shape": "ellipse"},
}

REGION_HEX: dict[str, str] = {
    "Morocco": "#4F46E5",
    "Marrakech": "#E11D48",
    "Fes": "#7C3AED",
    "Souss": "#059669",
    "AtlanticCoast": "#0284C7",
}

I18N: dict[str, dict[str, str]] = {
    "EN": {
        "brand_eyebrow": "Moroccan Culinary Intelligence",
        "brand_title": "TasteWise AI",
        "brand_sub": "Your intelligent companion for discovering authentic Moroccan dishes tailored to your regional tastes, cherished ingredients, cooking styles, and dietary preferences.",
        "tab_recs": "Discover Dishes",
        "tab_map": "Culinary Map",
        "tab_graph": "Culinary Knowledge Graph",
        "sidebar_title": "Culinary Preferences",
        "region": "Region",
        "dish_type": "Dish Category",
        "ingredients": "Preferred Ingredients",
        "technique": "Cooking Style",
        "occasion": "Occasion",
        "diets": "Dietary Preferences",
        "top_n": "Top Results (N)",
        "profiles_header": "Curated Taste Profiles",
        "cta_recommend": "Recommend Dishes",
        "cta_reset": "Reset",
        "nlp_label": "Describe What You Crave",
        "nlp_placeholder": "Try: 'chicken olive tagine everyday halal' or 'vegan couscous friday' or 'fes wedding'",
        "nlp_apply": "Find Matches",
        "cold_start_banner": "Select one or more culinary preferences in the sidebar (or choose a curated taste profile) to receive personalized dish recommendations.",
        "no_results": "No dishes matched those exact preferences. Try relaxing ingredients, cooking style, occasion, or dietary filters.",
        "export_csv": "Export CSV",
        "export_json": "Export JSON",
        "saved_title": "Saved Dishes & Favorites",
        "footer": "TasteWise AI · Moroccan Culinary Discovery & Intelligent Dish Recommendations",
    },
    "FR": {
        "brand_eyebrow": "Intelligence Culinaire Marocaine",
        "brand_title": "TasteWise AI",
        "brand_sub": "Votre compagnon intelligent pour découvrir d'authentiques plats marocains adaptés à vos goûts régionaux, ingrédients favoris, styles de cuisson et préférences alimentaires.",
        "tab_recs": "Découvrir les Plats",
        "tab_map": "Carte Culinaire",
        "tab_graph": "Carte des Saveurs & Relations",
        "sidebar_title": "Préférences Culinaires",
        "region": "Région",
        "dish_type": "Catégorie de Plat",
        "ingredients": "Ingrédients Préférés",
        "technique": "Style de Cuisson",
        "occasion": "Occasion",
        "diets": "Préférences Alimentaires",
        "top_n": "Nombre de Résultats (N)",
        "profiles_header": "Profils Gastronomiques",
        "cta_recommend": "Recommander",
        "cta_reset": "Réinitialiser",
        "nlp_label": "Décrivez vos Envies",
        "nlp_placeholder": "Ex : 'chicken olive tagine everyday halal' ou 'vegan couscous friday'",
        "nlp_apply": "Rechercher",
        "cold_start_banner": "Sélectionnez un ou plusieurs critères dans le panneau latéral (ou choisissez un profil gastronomique) pour découvrir nos recommandations.",
        "no_results": "Aucun plat ne correspond à ces critères. Essayez d'élargir vos filtres.",
        "export_csv": "Export CSV",
        "export_json": "Export JSON",
        "saved_title": "Plats Favoris & Sélections",
        "footer": "TasteWise AI · Découverte Culinaire Marocaine & Recommandations Intelligentes",
    },
}


# ===========================================================================
# 2. OFFLINE DEMO FALLBACK DATA (MIRRORS cuisine_marocain.owl SCHEMA)
# ===========================================================================
SAMPLE_DISH_CATALOG: list[dict[str, Any]] = [
    {
        "name": "ChickenTagineWithPreservedLemonAndOlives",
        "type": "Dish",
        "category": "Tagine",
        "classes": ["Tagine"],
        "description": "Chicken braised in a clay tagine with preserved lemons, olives, saffron, and ginger.",
        "prep_time": 90,
        "ingredients": ["Chicken", "Cilantro", "Ginger", "Olive", "OliveOil", "Onion", "PreservedLemon", "Saffron"],
        "regions": ["Morocco"],
        "techniques": ["TagineCooking"],
        "occasions": ["Everyday", "Hospitality"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
    {
        "name": "SevenVegetableCouscous",
        "type": "Dish",
        "category": "CouscousDish",
        "classes": ["CouscousDish"],
        "description": "Steamed semolina topped with seven seasonal vegetables, chickpeas, and spiced broth.",
        "prep_time": 150,
        "ingredients": ["Cabbage", "Carrot", "Chickpea", "Couscous", "Pumpkin", "Turnip", "Zucchini"],
        "regions": ["Morocco"],
        "techniques": ["Steaming"],
        "occasions": ["Everyday", "Friday"],
        "diet_tags": ["DairyFree", "Halal", "NutFree", "Vegan", "Vegetarian"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
    {
        "name": "Mrouzia",
        "type": "Dish",
        "category": "Tagine",
        "classes": ["Tagine"],
        "description": "Sweet and savory festive lamb tagine glazed with honey, raisins, almonds, and Ras El Hanout.",
        "prep_time": 180,
        "ingredients": ["Almond", "Cinnamon", "Ginger", "Honey", "Lamb", "Raisin", "RasElHanout", "Saffron"],
        "regions": ["Morocco"],
        "techniques": ["SlowCooking", "TagineCooking"],
        "occasions": ["EidAlAdha"],
        "diet_tags": ["GlutenFree", "Halal"],
        "lat": 34.0331,
        "lon": -5.0003,
    },
    {
        "name": "Harira",
        "type": "Dish",
        "category": "Soup",
        "classes": ["Soup"],
        "description": "Rich tomato, lentil, and chickpea soup scented with fresh cilantro, celery, and ginger.",
        "prep_time": 90,
        "ingredients": ["Celery", "Chickpea", "Cilantro", "Flour", "Ginger", "Lentil", "Tomato"],
        "regions": ["Morocco"],
        "techniques": ["Simmering"],
        "occasions": ["Everyday", "Ramadan"],
        "diet_tags": ["DairyFree", "Halal", "NutFree"],
        "lat": 34.0331,
        "lon": -5.0003,
    },
    {
        "name": "Bastilla",
        "type": "Dish",
        "category": "Pastry",
        "classes": ["Pastry"],
        "description": "Crisp warqa pastry pie layered with spiced shredded poultry, toasted almonds, cinnamon, and sugar.",
        "prep_time": 150,
        "ingredients": ["Almond", "Chicken", "Cinnamon", "Egg", "Saffron", "Sugar", "Warqa"],
        "regions": ["Fes"],
        "techniques": ["Baking"],
        "occasions": ["Hospitality", "Wedding"],
        "diet_tags": ["Halal"],
        "lat": 34.0331,
        "lon": -5.0003,
    },
    {
        "name": "FishTagineWithChermoula",
        "type": "Dish",
        "category": "Tagine",
        "classes": ["Tagine"],
        "description": "Coastal white fish baked in a tagine with herb-and-garlic chermoula, tomatoes, and peppers.",
        "prep_time": 60,
        "ingredients": ["Cilantro", "Cumin", "Garlic", "GreenPepper", "Lemon", "OliveOil", "Tomato", "WhiteFish"],
        "regions": ["AtlanticCoast"],
        "techniques": ["Marinating", "TagineCooking"],
        "occasions": ["Everyday"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree"],
        "lat": 31.5085,
        "lon": -9.7595,
    },
    {
        "name": "SardineBallsTagine",
        "type": "Dish",
        "category": "Tagine",
        "classes": ["Tagine"],
        "description": "Spiced Atlantic sardine meatballs simmered in zesty tomato-chermoula sauce.",
        "prep_time": 45,
        "ingredients": ["Cilantro", "Cumin", "Garlic", "OliveOil", "Paprika", "Sardine", "Tomato"],
        "regions": ["AtlanticCoast"],
        "techniques": ["TagineCooking"],
        "occasions": ["Everyday"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree"],
        "lat": 30.4278,
        "lon": -9.5981,
    },
    {
        "name": "Tanjia",
        "type": "Dish",
        "category": "Stew",
        "classes": ["Stew"],
        "description": "Marrakech clay-urn beef stew slow-cooked in embers with preserved lemon, cumin, garlic, and smen.",
        "prep_time": 300,
        "ingredients": ["Beef", "Cumin", "Garlic", "PreservedLemon", "Saffron", "Smen"],
        "regions": ["Marrakech"],
        "techniques": ["SlowCooking", "TanjiaMethod"],
        "occasions": ["Hospitality"],
        "diet_tags": ["GlutenFree", "Halal", "NutFree"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
    {
        "name": "Amlou",
        "type": "Dish",
        "category": "Condiment",
        "classes": ["Condiment"],
        "description": "Traditional Amazigh spread made of stone-ground roasted almonds, culinary argan oil, and honey.",
        "prep_time": 20,
        "ingredients": ["Almond", "ArganOil", "Honey"],
        "regions": ["Souss"],
        "techniques": [],
        "occasions": ["Everyday", "Hospitality"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "Vegetarian"],
        "lat": 30.4278,
        "lon": -9.5981,
    },
    {
        "name": "VegetableTagine",
        "type": "Dish",
        "category": "Tagine",
        "classes": ["Tagine"],
        "description": "Slow-simmered seasonal vegetables, chickpeas, olive oil, and warm spices in an earthenware pot.",
        "prep_time": 60,
        "ingredients": ["Carrot", "Chickpea", "Cilantro", "Cumin", "OliveOil", "Potato", "Zucchini"],
        "regions": ["Morocco"],
        "techniques": ["TagineCooking"],
        "occasions": ["Everyday"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree", "Vegan", "Vegetarian"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
    {
        "name": "MoroccanMintTea",
        "type": "Dish",
        "category": "Beverage",
        "classes": ["Beverage"],
        "description": "Green tea brewed with fresh spearmint and sugar, poured from a height as a symbol of hospitality.",
        "prep_time": 15,
        "ingredients": ["GreenTea", "Mint", "Sugar"],
        "regions": ["Morocco"],
        "techniques": ["Brewing"],
        "occasions": ["Everyday", "Hospitality", "Ramadan"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree", "Vegan", "Vegetarian"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
    {
        "name": "Zaalouk",
        "type": "Dish",
        "category": "Salad",
        "classes": ["Salad"],
        "description": "Warm smoky cooked salad of eggplant, tomatoes, garlic, cumin, paprika, and olive oil.",
        "prep_time": 40,
        "ingredients": ["Cilantro", "Cumin", "Eggplant", "Garlic", "OliveOil", "Paprika", "Tomato"],
        "regions": ["Morocco"],
        "techniques": ["Simmering"],
        "occasions": ["Everyday", "Hospitality"],
        "diet_tags": ["DairyFree", "GlutenFree", "Halal", "NutFree", "Vegan", "Vegetarian"],
        "lat": 31.6295,
        "lon": -7.9811,
    },
]

SAMPLE_ONTOLOGY_GRAPH: dict[str, list[dict[str, str]]] = {
    "nodes": [
        {"id": "Dish", "label": "Dish", "type": "RootClass", "desc": "OWL Root Class: Dish"},
        {"id": "Tagine", "label": "Tagine", "type": "Subclass", "desc": "OWL Class: Tagine"},
        {"id": "CouscousDish", "label": "CouscousDish", "type": "Subclass", "desc": "OWL Class: CouscousDish"},
        {"id": "Soup", "label": "Soup", "type": "Subclass", "desc": "OWL Class: Soup"},
        {"id": "Pastry", "label": "Pastry", "type": "Subclass", "desc": "OWL Class: Pastry"},
        {"id": "Salad", "label": "Salad", "type": "Subclass", "desc": "OWL Class: Salad"},
        {"id": "Stew", "label": "Stew", "type": "Subclass", "desc": "OWL Class: Stew"},
        {"id": "Beverage", "label": "Beverage", "type": "Subclass", "desc": "OWL Class: Beverage"},
        {"id": "ChickenTagineWithPreservedLemonAndOlives", "label": "ChickenTagineWithPreservedLemonAndOlives", "type": "Dish", "desc": "Braised chicken tagine"},
        {"id": "SevenVegetableCouscous", "label": "SevenVegetableCouscous", "type": "Dish", "desc": "Steamed semolina with 7 vegetables"},
        {"id": "Harira", "label": "Harira", "type": "Dish", "desc": "Traditional tomato & lentil soup"},
        {"id": "Bastilla", "label": "Bastilla", "type": "Dish", "desc": "Fassi layered warqa pastry"},
        {"id": "Tanjia", "label": "Tanjia", "type": "Dish", "desc": "Marrakech slow-cooked urn stew"},
        {"id": "Morocco", "label": "Morocco", "type": "City", "desc": "Region: Morocco"},
        {"id": "Fes", "label": "Fes", "type": "City", "desc": "Region: Fes"},
        {"id": "Marrakech", "label": "Marrakech", "type": "City", "desc": "Region: Marrakech"},
        {"id": "TagineCooking", "label": "TagineCooking", "type": "Technique", "desc": "Technique: TagineCooking"},
        {"id": "Steaming", "label": "Steaming", "type": "Technique", "desc": "Technique: Steaming"},
        {"id": "TanjiaMethod", "label": "TanjiaMethod", "type": "Technique", "desc": "Technique: TanjiaMethod"},
        {"id": "Everyday", "label": "Everyday", "type": "Occasion", "desc": "Occasion: Everyday"},
        {"id": "Ramadan", "label": "Ramadan", "type": "Occasion", "desc": "Occasion: Ramadan"},
        {"id": "Wedding", "label": "Wedding", "type": "Occasion", "desc": "Occasion: Wedding"},
        {"id": "Halal", "label": "Halal", "type": "Diet", "desc": "DietTag: Halal"},
        {"id": "Vegan", "label": "Vegan", "type": "Diet", "desc": "DietTag: Vegan"},
        {"id": "Chicken", "label": "Chicken", "type": "Ingredient", "desc": "Ingredient: Chicken"},
        {"id": "Olive", "label": "Olive", "type": "Ingredient", "desc": "Ingredient: Olive"},
        {"id": "Chickpea", "label": "Chickpea", "type": "Ingredient", "desc": "Ingredient: Chickpea"},
        {"id": "Almond", "label": "Almond", "type": "Ingredient", "desc": "Ingredient: Almond"},
    ],
    "edges": [
        {"source": "Tagine", "target": "Dish", "label": "subClassOf"},
        {"source": "CouscousDish", "target": "Dish", "label": "subClassOf"},
        {"source": "Soup", "target": "Dish", "label": "subClassOf"},
        {"source": "Pastry", "target": "Dish", "label": "subClassOf"},
        {"source": "Salad", "target": "Dish", "label": "subClassOf"},
        {"source": "Stew", "target": "Dish", "label": "subClassOf"},
        {"source": "Beverage", "target": "Dish", "label": "subClassOf"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Tagine", "label": "rdf:type"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Morocco", "label": "hasRegion"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "TagineCooking", "label": "usesTechnique"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Everyday", "label": "servedDuring"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Halal", "label": "suitableFor"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Chicken", "label": "hasIngredient"},
        {"source": "ChickenTagineWithPreservedLemonAndOlives", "target": "Olive", "label": "hasIngredient"},
        {"source": "SevenVegetableCouscous", "target": "CouscousDish", "label": "rdf:type"},
        {"source": "SevenVegetableCouscous", "target": "Steaming", "label": "usesTechnique"},
        {"source": "SevenVegetableCouscous", "target": "Vegan", "label": "suitableFor"},
        {"source": "SevenVegetableCouscous", "target": "Chickpea", "label": "hasIngredient"},
        {"source": "Harira", "target": "Soup", "label": "rdf:type"},
        {"source": "Harira", "target": "Ramadan", "label": "servedDuring"},
        {"source": "Harira", "target": "Chickpea", "label": "hasIngredient"},
        {"source": "Bastilla", "target": "Pastry", "label": "rdf:type"},
        {"source": "Bastilla", "target": "Fes", "label": "hasRegion"},
        {"source": "Bastilla", "target": "Wedding", "label": "servedDuring"},
        {"source": "Bastilla", "target": "Almond", "label": "hasIngredient"},
        {"source": "Tanjia", "target": "Stew", "label": "rdf:type"},
        {"source": "Tanjia", "target": "Marrakech", "label": "hasRegion"},
        {"source": "Tanjia", "target": "TanjiaMethod", "label": "usesTechnique"},
    ],
}

ONTOLOGY_PROPERTIES = [
    {"Property": "hasRegion", "Type": "Object", "Domain -> Range": "Dish -> Region", "Weight": "20%"},
    {"Property": "hasIngredient", "Type": "Object", "Domain -> Range": "Dish -> Ingredient", "Weight": "25%"},
    {"Property": "usesTechnique", "Type": "Object", "Domain -> Range": "Dish -> Technique", "Weight": "10%"},
    {"Property": "servedDuring", "Type": "Object", "Domain -> Range": "Dish -> Occasion", "Weight": "15%"},
    {"Property": "suitableFor", "Type": "Object", "Domain -> Range": "Dish -> DietTag", "Weight": "30%"},
    {"Property": "course", "Type": "Object", "Domain -> Range": "Dish -> Course", "Weight": "Metadata"},
    {"Property": "hasFlavor", "Type": "Object", "Domain -> Range": "Dish -> FlavorProfile", "Weight": "Metadata"},
    {"Property": "prepTimeMinutes", "Type": "Data", "Domain -> Range": "Dish -> int", "Weight": "Metadata"},
    {"Property": "heatLevel / isSpicy", "Type": "Data", "Domain -> Range": "Dish -> int / bool", "Weight": "Metadata"},
    {"Property": "description", "Type": "Data", "Domain -> Range": "Dish -> string", "Weight": "Metadata"},
]

DEMO_PROFILES: dict[str, dict[str, Any]] = {
    "Custom": {},
    "Cold Start (Empty Profile)": {
        "region": "Any",
        "dish_type": "Any",
        "ingredients": [],
        "technique": "Any",
        "occasion": "Any",
        "diet_tags": [],
    },
    "Chicken Tagine Everyday (Halal)": {
        "region": "Morocco",
        "dish_type": "Any",
        "ingredients": ["Chicken", "Olive"],
        "technique": "TagineCooking",
        "occasion": "Everyday",
        "diet_tags": ["Halal"],
    },
    "Vegan Dishes for Everyday": {
        "region": "Morocco",
        "dish_type": "Any",
        "ingredients": ["Carrot", "Chickpea"],
        "technique": "Any",
        "occasion": "Everyday",
        "diet_tags": ["Vegan", "Halal"],
    },
    "Atlantic Coast Seafood": {
        "region": "AtlanticCoast",
        "dish_type": "Tagine",
        "ingredients": ["Cilantro", "Cumin", "Garlic"],
        "technique": "TagineCooking",
        "occasion": "Everyday",
        "diet_tags": ["Halal", "GlutenFree"],
    },
    "Marrakech Tanjia & Hospitality": {
        "region": "Marrakech",
        "dish_type": "Any",
        "ingredients": ["Beef", "Cumin", "PreservedLemon"],
        "technique": "TanjiaMethod",
        "occasion": "Hospitality",
        "diet_tags": ["Halal"],
    },
    "Ramadan Evening Comfort": {
        "region": "Morocco",
        "dish_type": "Any",
        "ingredients": ["Chickpea", "Cilantro"],
        "technique": "Simmering",
        "occasion": "Ramadan",
        "diet_tags": ["Halal", "DairyFree"],
    },
}


# ===========================================================================
# 3. PREMIUM CLEAN AI DESIGN SYSTEM (SLATE / INDIGO / WHITE)
# ===========================================================================
def inject_custom_css() -> None:
    """Apply crisp modern SaaS styling."""
    render_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

        :root {
            --bg-app: #F8FAFC;
            --bg-surface: #FFFFFF;
            --bg-subtle: #F1F5F9;
            --border: #E2E8F0;
            --border-strong: #CBD5E1;
            --text-primary: #0F172A;
            --text-secondary: #334155;
            --text-muted: #64748B;
            --accent: #4F46E5;
            --accent-hover: #4338CA;
            --accent-soft: #EEF2FF;
            --accent-border: #C7D2FE;
            --emerald: #059669;
            --emerald-soft: #ECFDF5;
            --emerald-border: #A7F3D0;
            --amber: #D97706;
            --amber-soft: #FFFBEB;
            --amber-border: #FDE68A;
            --rose: #E11D48;
            --rose-soft: #FFF1F2;
            --rose-border: #FECDD3;
            --sky: #0284C7;
            --sky-soft: #F0F9FF;
            --sky-border: #BAE6FD;
            --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
            --shadow-md: 0 4px 16px -2px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.04);
            --shadow-hover: 0 12px 28px -6px rgba(79, 70, 229, 0.12), 0 4px 10px -2px rgba(15, 23, 42, 0.04);
        }

        html, body, .stApp {
            color-scheme: light !important;
            background-color: var(--bg-app) !important;
            color: var(--text-primary) !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            -webkit-font-smoothing: antialiased;
        }
        [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: var(--bg-app) !important;
            color: var(--text-primary) !important;
        }
        .block-container {
            padding-top: 1.4rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1320px;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
            border-right: 1px solid var(--border) !important;
        }
        section[data-testid="stSidebar"] > div { padding-top: 1.15rem !important; }
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] .stMarkdown p,
        section[data-testid="stSidebar"] .stCaption { color: var(--text-secondary) !important; }
        .sb-section {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #94A3B8;
            margin: 0.9rem 0 0.35rem 0;
        }
        .sb-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin-bottom: 0.85rem;
            padding-bottom: 0.8rem;
            border-bottom: 1px solid var(--border);
        }
        .sb-brand-mark {
            width: 36px;
            height: 36px;
            border-radius: 10px;
            overflow: hidden;
            background: #FFFFFF;
            color: #4F46E5;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border: 1.5px solid var(--accent-border);
            box-shadow: 0 2px 8px rgba(79, 70, 229, 0.14);
            flex-shrink: 0;
            padding: 2px;
        }
        .sb-brand-mark img { width: 100%; height: 100%; object-fit: contain; display: block; border-radius: 6px; }
        .sb-brand-name { font-size: 1.02rem; font-weight: 800; color: #0F172A; line-height: 1.15; letter-spacing: -0.02em; }
        .sb-brand-sub { font-size: 0.72rem; color: #4F46E5; font-weight: 600; }

        h1, h2, h3, h4 {
            color: var(--text-primary) !important;
            font-family: 'Inter', -apple-system, sans-serif !important;
            letter-spacing: -0.025em;
        }
        .stMarkdown p, .stMarkdown li, label, [data-testid="stWidgetLabel"] p {
            color: var(--text-primary) !important;
        }
        [data-testid="stCaptionContainer"] p { color: var(--text-muted) !important; }

        input, textarea,
        [data-baseweb="select"] > div,
        [data-baseweb="select"] > div > div,
        [data-baseweb="input"] > div,
        [data-baseweb="base-input"] {
            background-color: #FFFFFF !important;
            color: var(--text-primary) !important;
            border-color: var(--border) !important;
            border-radius: 9px !important;
        }
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="select"] svg {
            color: var(--text-primary) !important;
        }
        input::placeholder, textarea::placeholder {
            color: #94A3B8 !important;
            opacity: 1 !important;
        }
        [data-baseweb="popover"] ul,
        [data-baseweb="menu"] {
            background-color: #FFFFFF !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border) !important;
        }
        [data-baseweb="menu"] li {
            color: var(--text-primary) !important;
        }
        [data-baseweb="menu"] li:hover {
            background-color: var(--accent-soft) !important;
        }
        div[data-baseweb="tag"] {
            background-color: var(--accent-soft) !important;
            border: 1px solid var(--accent-border) !important;
            color: var(--accent) !important;
            border-radius: 6px !important;
        }
        div[data-baseweb="tag"] span { color: var(--accent) !important; font-weight: 600 !important; font-size: 0.78rem !important; }
        div[data-baseweb="tag"] svg { fill: var(--accent) !important; }

        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {
            background: var(--accent) !important;
            color: #FFFFFF !important;
            border: 1px solid var(--accent) !important;
            border-radius: 9px !important;
            font-weight: 600 !important;
            font-size: 0.87rem !important;
            padding: 0.48rem 1rem !important;
            box-shadow: 0 2px 6px rgba(79, 70, 229, 0.22);
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover {
            background: var(--accent-hover) !important;
            transform: translateY(-1px);
        }
        .stButton > button[kind="secondary"],
        .stDownloadButton > button {
            background-color: #FFFFFF !important;
            color: var(--text-secondary) !important;
            border: 1px solid var(--border) !important;
            border-radius: 9px !important;
            font-weight: 500 !important;
            font-size: 0.85rem !important;
            box-shadow: var(--shadow-sm);
        }
        .stButton > button[kind="secondary"]:hover,
        .stDownloadButton > button:hover {
            border-color: var(--accent-border) !important;
            color: var(--accent) !important;
            background-color: var(--accent-soft) !important;
        }

        [data-testid="stTabs"] [role="tablist"],
        [data-baseweb="tab-list"] {
            gap: 0.55rem !important;
            border-bottom: 1px solid var(--border) !important;
            margin-bottom: 1.1rem !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"],
        [data-testid="stTabs"] [role="tab"],
        button[data-baseweb="tab"] {
            background-color: transparent !important;
            color: #334155 !important;
            font-weight: 600 !important;
            font-size: 0.93rem !important;
            padding: 0.58rem 1rem !important;
            border-radius: 9px 9px 0 0 !important;
            opacity: 1 !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"] p,
        [data-testid="stTabs"] [data-testid="stTab"] span,
        [data-testid="stTabs"] [role="tab"] p,
        [data-testid="stTabs"] [role="tab"] span,
        button[data-baseweb="tab"] p,
        button[data-baseweb="tab"] span {
            color: #334155 !important;
            font-weight: 600 !important;
            font-size: 0.93rem !important;
            opacity: 1 !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"]:hover,
        [data-testid="stTabs"] [data-testid="stTab"][data-hovered],
        [data-testid="stTabs"] [role="tab"]:hover,
        button[data-baseweb="tab"]:hover {
            background-color: #EEF2FF !important;
            color: #0F172A !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"]:hover p,
        [data-testid="stTabs"] [data-testid="stTab"][data-hovered] p,
        [data-testid="stTabs"] [role="tab"]:hover p,
        button[data-baseweb="tab"]:hover p {
            color: #0F172A !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"][data-selected],
        [data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"],
        [data-testid="stTabs"] [role="tab"][aria-selected="true"],
        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: transparent !important;
            color: #4F46E5 !important;
            font-weight: 700 !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"][data-selected] p,
        [data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"] p,
        [data-testid="stTabs"] [role="tab"][aria-selected="true"] p,
        button[data-baseweb="tab"][aria-selected="true"] p {
            color: #4F46E5 !important;
            font-weight: 700 !important;
        }
        [data-testid="stTabs"] [data-testid="stTab"][data-selected] .react-aria-SelectionIndicator,
        [data-testid="stTabs"] [data-testid="stTab"][aria-selected="true"] .react-aria-SelectionIndicator,
        [data-baseweb="tab-highlight"] {
            background-color: #4F46E5 !important;
            height: 3px !important;
        }

        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid var(--border) !important;
            border-radius: 12px !important;
            box-shadow: var(--shadow-sm);
        }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.85rem 1rem;
            box-shadow: var(--shadow-sm);
        }
        [data-testid="stMetricLabel"] p { color: var(--text-muted) !important; font-size: 0.78rem !important; font-weight: 500 !important; }
        [data-testid="stMetricValue"] { color: var(--text-primary) !important; font-weight: 700 !important; font-variant-numeric: tabular-nums; }

        .ui-icon { display: inline-flex; align-items: center; justify-content: center; vertical-align: -2px; line-height: 1; }

        /* Hero Header */
        .hero-shell {
            position: relative;
            background:
                radial-gradient(620px circle at 96% 0%, rgba(99, 102, 241, 0.11), transparent 55%),
                radial-gradient(500px circle at 4% 100%, rgba(14, 165, 233, 0.08), transparent 50%),
                #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 18px;
            padding: 1.55rem 1.85rem;
            box-shadow: var(--shadow-md);
            margin-bottom: 1rem;
        }
        .hero-row { display: flex; justify-content: space-between; align-items: flex-start; gap: 1.25rem; flex-wrap: wrap; }
        .hero-brand { display: flex; align-items: center; gap: 0.95rem; margin-bottom: 0.6rem; }
        .hero-logo {
            width: 60px;
            height: 60px;
            border-radius: 16px;
            overflow: hidden;
            background: #FFFFFF;
            color: #4F46E5;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border: 1.5px solid var(--accent-border);
            box-shadow: 0 8px 20px rgba(79, 70, 229, 0.14);
            flex-shrink: 0;
            padding: 3px;
        }
        .hero-logo img { width: 100%; height: 100%; object-fit: contain; display: block; border-radius: 11px; }
        .hero-eyebrow {
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #4F46E5;
            background: #EEF2FF;
            border: 1px solid #C7D2FE;
            padding: 0.16rem 0.55rem;
            border-radius: 999px;
            margin-bottom: 0.28rem;
        }
        .hero-title { font-size: 1.9rem !important; font-weight: 800 !important; color: var(--text-primary) !important; margin: 0 !important; line-height: 1.12 !important; letter-spacing: -0.03em; }
        .hero-subtitle { color: var(--text-secondary) !important; font-size: 0.95rem; margin: 0.45rem 0 0 0; max-width: 720px; line-height: 1.55; }

        .status-badge { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.36rem 0.78rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; white-space: nowrap; }
        .status-live { background: var(--emerald-soft); color: #065F46; border: 1px solid var(--emerald-border); }
        .status-demo { background: var(--accent-soft); color: #3730A3; border: 1px solid var(--accent-border); }
        .pulse-dot { width: 7px; height: 7px; border-radius: 50%; }
        .dot-live { background: #10B981; box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.22); }
        .dot-demo { background: #6366F1; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.20); }

        .hero-stats { display: grid; grid-template-columns: repeat(4, minmax(120px, 1fr)); gap: 0.75rem; margin-top: 1.25rem; padding-top: 1.15rem; border-top: 1px solid var(--border); }
        .stat-cell { padding: 0.15rem 0.4rem; }
        .stat-val { font-size: 1.38rem; font-weight: 700; color: var(--text-primary); font-variant-numeric: tabular-nums; line-height: 1.15; }
        .stat-lbl { font-size: 0.75rem; color: var(--text-muted); font-weight: 500; margin-top: 0.18rem; }

        .banner { display: flex; align-items: center; gap: 0.6rem; border-radius: 10px; padding: 0.62rem 0.92rem; font-size: 0.84rem; margin-bottom: 0.9rem; line-height: 1.45; }
        .banner-info { background: var(--sky-soft); border: 1px solid var(--sky-border); color: #0C4A6E; }
        .banner-cold { background: var(--accent-soft); border: 1px solid var(--accent-border); color: #312E81; }

        .sec-head { display: flex; align-items: center; gap: 0.5rem; font-size: 1.08rem; font-weight: 700; color: var(--text-primary); letter-spacing: -0.02em; margin: 0.25rem 0 0.15rem 0; }
        .sec-head .ui-icon { color: var(--accent); }
        .sec-sub { font-size: 0.86rem; color: var(--text-muted); margin-bottom: 0.9rem; }

        .chip-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0.35rem 0 0.75rem 0; }
        .pill { display: inline-flex; align-items: center; gap: 0.28rem; padding: 0.22rem 0.62rem; border-radius: 999px; font-size: 0.74rem; font-weight: 500; background: var(--bg-subtle); color: var(--text-secondary); border: 1px solid var(--border); }
        .pill-indigo { background: var(--accent-soft); color: #4338CA; border-color: var(--accent-border); }
        .pill-emerald { background: var(--emerald-soft); color: #047857; border-color: var(--emerald-border); }
        .pill-amber { background: var(--amber-soft); color: #B45309; border-color: var(--amber-border); }
        .pill-rose { background: var(--rose-soft); color: #BE123C; border-color: var(--rose-border); }
        .pill-sky { background: var(--sky-soft); color: #0369A1; border-color: var(--sky-border); }

        /* Dish Recommendation Card */
        .rec-card {
            background: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.15rem 1.35rem 1.0rem 1.35rem;
            box-shadow: var(--shadow-sm);
            margin-bottom: 0.45rem;
            transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.15s ease;
        }
        .rec-card:hover { border-color: var(--accent-border); box-shadow: var(--shadow-hover); transform: translateY(-1px); }
        .rec-body { display: flex; align-items: flex-start; gap: 1.15rem; }
        .dish-thumb-wrap {
            width: 132px;
            height: 132px;
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid var(--border);
            background: #F8FAFC;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
        }
        .dish-thumb { width: 100%; height: 100%; object-fit: cover; display: block; }
        .rec-main { flex: 1; min-width: 0; }
        .rec-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; }
        .rec-left { display: flex; align-items: flex-start; gap: 0.85rem; min-width: 0; }
        .rank-num {
            min-width: 36px;
            height: 36px;
            border-radius: 10px;
            background: var(--bg-subtle);
            color: var(--text-secondary);
            border: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.82rem;
            font-weight: 700;
            flex-shrink: 0;
        }
        .rank-1 { background: #0F172A; color: #FFFFFF; border-color: #0F172A; }
        .rank-2 { background: var(--accent); color: #FFFFFF; border-color: var(--accent); }
        .rank-3 { background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border); }
        .rec-title { font-size: 1.14rem !important; font-weight: 700 !important; color: var(--text-primary) !important; margin: 0 !important; line-height: 1.25 !important; }
        .rec-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem 0.9rem; font-size: 0.81rem; color: var(--text-muted); margin-top: 0.28rem; font-variant-numeric: tabular-nums; }
        .meta-item { display: inline-flex; align-items: center; gap: 0.28rem; }

        .ring-wrap {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            flex-shrink: 0;
            background: var(--bg-app);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.35rem 0.65rem 0.35rem 0.42rem;
        }
        .ring-label { text-align: right; line-height: 1.15; }
        .ring-pct { font-size: 1.02rem; font-weight: 800; color: var(--text-primary); font-variant-numeric: tabular-nums; }
        .ring-sub { font-size: 0.66rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; color: var(--text-muted); }

        .rec-desc { font-size: 0.89rem; color: var(--text-secondary); line-height: 1.55; margin: 0.72rem 0 0.5rem 0; }

        .mini-bars {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 0.72rem;
            padding-top: 0.68rem;
            border-top: 1px solid #F1F5F9;
        }
        .mb-head { display: flex; justify-content: space-between; font-size: 0.69rem; color: var(--text-muted); font-weight: 500; margin-bottom: 0.24rem; font-variant-numeric: tabular-nums; }
        .mb-track { height: 4px; background: #E2E8F0; border-radius: 999px; overflow: hidden; }
        .mb-fill { height: 100%; border-radius: 999px; }

        .formula-card {
            background: #0F172A;
            color: #E2E8F0;
            border-radius: 14px;
            padding: 1.05rem 1.3rem;
            font-family: 'JetBrains Mono', ui-monospace, monospace;
            font-size: 0.84rem;
            line-height: 1.7;
            margin-bottom: 1.1rem;
            border: 1px solid #1E293B;
            box-shadow: var(--shadow-md);
        }
        .f-lbl { font-family: 'Inter', sans-serif; font-size: 0.68rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #94A3B8; margin-bottom: 0.28rem; }

        .legend-row { display: flex; flex-wrap: wrap; gap: 0.42rem; margin: 0.3rem 0 0.75rem 0; }
        .legend-pill { display: inline-flex; align-items: center; gap: 0.38rem; padding: 0.22rem 0.62rem; border-radius: 999px; background: #FFFFFF; border: 1px solid var(--border); font-size: 0.74rem; font-weight: 500; color: var(--text-secondary); }
        .legend-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }

        .app-footer { text-align: center; font-size: 0.78rem; color: #94A3B8; padding: 1.3rem 0 0.25rem 0; margin-top: 1.6rem; border-top: 1px solid var(--border); }

        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }

        @media (max-width: 900px) {
            .hero-stats { grid-template-columns: repeat(2, 1fr); }
            .mini-bars { grid-template-columns: repeat(2, 1fr); }
            .rec-top { flex-direction: column; }
            .rec-body { flex-direction: column; }
            .dish-thumb-wrap { width: 100%; height: 180px; }
        }
        </style>
        """
    )


# ===========================================================================
# 4. API CLIENT LAYER (STUDENT 2 FASTAPI CONTRACT)
# ===========================================================================
def _http_json(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 3.5,
) -> tuple[Any | None, str | None, float]:
    """Perform a lightweight stdlib HTTP JSON request with latency timing."""
    start = time.perf_counter()
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}, None, (time.perf_counter() - start) * 1000.0
    except urllib.error.HTTPError as exc:
        return None, f"HTTP {exc.code}: {exc.reason}", (time.perf_counter() - start) * 1000.0
    except urllib.error.URLError as exc:
        return None, f"Connection error: {exc.reason}", (time.perf_counter() - start) * 1000.0
    except Exception as exc:  # pragma: no cover
        return None, str(exc), (time.perf_counter() - start) * 1000.0


def check_api_health(base_url: str) -> tuple[bool, str, float]:
    """Probe FastAPI backend via /health, /dishes, or /."""
    clean = base_url.rstrip("/")
    for path in ("/health", "/dishes", "/"):
        data, err, ms = _http_json(f"{clean}{path}", timeout=2.0)
        if err is None and data is not None:
            return True, f"Connected via {path} ({ms:.0f} ms)", ms
    return False, "Backend unreachable (start uvicorn src.api.main:app --reload)", 0.0


def normalize_item(raw: dict[str, Any], idx: int = 0) -> dict[str, Any]:
    """Normalize backend or demo dish payloads into a unified UI structure."""
    raw_name = str(raw.get("name") or raw.get("id") or f"Dish_{idx + 1}")
    display_name = pretty_name(raw_name)

    regions = list(raw.get("regions") or ([raw["region"]] if raw.get("region") else ["Morocco"]))
    primary_region = regions[0] if regions else "Morocco"

    lat = raw.get("lat", raw.get("latitude"))
    lon = raw.get("lon", raw.get("longitude"))
    if lat is None or lon is None:
        lat, lon = REGION_COORDINATES.get(primary_region, REGION_COORDINATES["Morocco"])

    classes = list(raw.get("classes") or [])
    category = str(raw.get("category") or (classes[0] if classes else "Dish"))

    # Scoring fields from Student 2 (`score`, `coverage`, `ranking_score`)
    raw_score = float(raw.get("score", 0.0) or 0.0)
    raw_cov = float(raw.get("coverage", 100.0 if raw_score > 0 else 0.0) or 0.0)
    raw_rank = float(raw.get("ranking_score", raw_score) or 0.0)

    # Normalize to 0..1 for progress ring & bars while keeping 0..100 values
    if raw_rank > 1.0:
        norm_rank = max(0.0, min(1.0, raw_rank / 100.0))
    else:
        norm_rank = max(0.0, min(1.0, raw_rank))
        raw_rank = round(norm_rank * 100.0, 2)
    if raw_score <= 1.0 and raw_score > 0.0:
        raw_score = round(raw_score * 100.0, 2)

    bd = raw.get("breakdown") or raw.get("score_breakdown") or {}
    reasons = raw.get("reasons") or []
    if isinstance(reasons, str):
        reasons = [r.strip() for r in re.split(r"[+,;]", reasons) if r.strip()]

    return {
        "id": raw_name,
        "name": display_name,
        "raw_name": raw_name,
        "type": str(raw.get("type") or "Dish"),
        "category": category,
        "classes": classes or [category],
        "description": str(raw.get("description") or "Traditional Moroccan dish from the culinary ontology."),
        "prep_time": raw.get("prep_time"),
        "heat_level": raw.get("heat_level"),
        "is_spicy": bool(raw.get("is_spicy", False)),
        "ingredients": list(raw.get("ingredients") or []),
        "regions": regions,
        "primary_region": primary_region,
        "techniques": list(raw.get("techniques") or []),
        "occasions": list(raw.get("occasions") or []),
        "diet_tags": list(raw.get("diet_tags") or raw.get("diets") or []),
        "courses": list(raw.get("courses") or []),
        "flavors": list(raw.get("flavors") or []),
        "lat": float(lat),
        "lon": float(lon),
        "image_url": str(raw.get("image_url") or raw.get("image") or ""),
        "matching_score": round(raw_score, 2),
        "coverage": round(raw_cov, 2),
        "ranking_score": round(raw_rank, 2),
        "score": round(norm_rank, 4),
        "reasons": list(reasons) if reasons else ["Featured authentic Moroccan dish"],
        "breakdown": {
            "region": float(bd.get("region", 0.0)),
            "ingredients": float(bd.get("ingredients", 0.0)),
            "technique": float(bd.get("technique", 0.0)),
            "occasion": float(bd.get("occasion", 0.0)),
            "diet_tags": float(bd.get("diet_tags", 0.0)),
        },
    }


def normalize_graph(raw: Any) -> dict[str, list[dict[str, str]]]:
    """Normalize ontology graph payloads supporting {from,to} or {source,target}."""
    if not isinstance(raw, dict):
        return SAMPLE_ONTOLOGY_GRAPH

    nodes_out: list[dict[str, str]] = []
    for n in raw.get("nodes", []):
        if isinstance(n, str):
            nodes_out.append({"id": n, "label": n, "type": "Class", "desc": n})
        elif isinstance(n, dict):
            nid = str(n.get("id") or n.get("uri") or n.get("label") or "")
            if not nid:
                continue
            nodes_out.append(
                {
                    "id": nid,
                    "label": str(n.get("label") or nid.split("#")[-1]),
                    "type": str(n.get("type") or n.get("group") or "Class"),
                    "desc": str(n.get("desc") or n.get("description") or nid),
                }
            )

    edges_out: list[dict[str, str]] = []
    for e in raw.get("edges", raw.get("links", [])):
        if not isinstance(e, dict):
            continue
        src = str(e.get("source") or e.get("from") or "")
        dst = str(e.get("target") or e.get("to") or "")
        if src and dst:
            edges_out.append(
                {
                    "source": src,
                    "target": dst,
                    "label": str(e.get("label") or e.get("relation") or e.get("type") or "relatedTo"),
                }
            )

    return {"nodes": nodes_out, "edges": edges_out} if nodes_out else SAMPLE_ONTOLOGY_GRAPH


# ===========================================================================
# 5. LOCAL SCORING ENGINE (MIRRORS src/engine/scoring.py FOR DEMO MODE)
# ===========================================================================
def calculate_local_score(profile: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    """Exact replica of Student 2's 5-criterion ontology scoring algorithm."""
    score = 0.0
    available_weight = 0
    requested_weight = 0
    reasons: list[str] = []
    breakdown = {
        "region": 0.0,
        "ingredients": 0.0,
        "technique": 0.0,
        "occasion": 0.0,
        "diet_tags": 0.0,
    }

    w = SCORING_WEIGHTS

    target_region = profile.get("region")
    if target_region and target_region != "Any":
        requested_weight += w["region"]
        values = item.get("regions") or []
        if values:
            available_weight += w["region"]
            if target_region.strip().lower() in {v.strip().lower() for v in values}:
                score += w["region"]
                breakdown["region"] = 1.0
                reasons.append(f"Region match: {target_region}")

    pref_ingredients = profile.get("ingredients") or []
    if pref_ingredients:
        requested_weight += w["ingredients"]
        values = item.get("ingredients") or []
        if values:
            available_weight += w["ingredients"]
            item_vals = {v.strip().lower() for v in values}
            pref_vals = {v.strip().lower() for v in pref_ingredients}
            matched = pref_vals & item_vals
            if pref_vals and matched:
                ratio = len(matched) / len(pref_vals)
                score += w["ingredients"] * ratio
                breakdown["ingredients"] = round(ratio, 3)
                reasons.append("Ingredients: " + ", ".join(sorted(matched)))

    target_tech = profile.get("technique")
    if target_tech and target_tech != "Any":
        requested_weight += w["technique"]
        values = item.get("techniques") or []
        if values:
            available_weight += w["technique"]
            if target_tech.strip().lower() in {v.strip().lower() for v in values}:
                score += w["technique"]
                breakdown["technique"] = 1.0
                reasons.append(f"Technique: {target_tech}")

    target_occ = profile.get("occasion")
    if target_occ and target_occ != "Any":
        requested_weight += w["occasion"]
        values = item.get("occasions") or []
        if values:
            available_weight += w["occasion"]
            if target_occ.strip().lower() in {v.strip().lower() for v in values}:
                score += w["occasion"]
                breakdown["occasion"] = 1.0
                reasons.append(f"Occasion: {target_occ}")

    pref_diets = profile.get("diet_tags") or []
    if pref_diets:
        requested_weight += w["diet_tags"]
        values = item.get("diet_tags") or []
        if values:
            available_weight += w["diet_tags"]
            item_tags = {v.strip().lower() for v in values}
            pref_tags = {v.strip().lower() for v in pref_diets}
            if pref_tags and pref_tags.issubset(item_tags):
                score += w["diet_tags"]
                breakdown["diet_tags"] = 1.0
                reasons.append("Dietary constraints satisfied")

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


def is_cold_start_profile(profile: dict[str, Any]) -> bool:
    """Return True when no scoring preference is set."""
    return (
        profile.get("region", "Any") == "Any"
        and not profile.get("ingredients")
        and profile.get("technique", "Any") == "Any"
        and profile.get("occasion", "Any") == "Any"
        and not profile.get("diet_tags")
    )


def apply_cold_start_ranking(
    catalog: list[dict[str, Any]],
    dish_type: str,
    liked_ids: set[str],
    disliked_ids: set[str],
    top_n: int,
) -> list[dict[str, Any]]:
    """Display curated dishes ordered by ontology completeness when no filter is active."""
    items = []
    for item in catalog:
        if dish_type != "Any":
            classes_low = {c.lower() for c in item.get("classes", [])}
            if dish_type.lower() != item["category"].lower() and dish_type.lower() not in classes_low:
                continue
        entry = dict(item)
        completeness = (
            (0.25 if entry["ingredients"] else 0.0)
            + (0.20 if entry["regions"] else 0.0)
            + (0.20 if entry["techniques"] else 0.0)
            + (0.15 if entry["occasions"] else 0.0)
            + (0.20 if entry["diet_tags"] else 0.0)
        )
        if entry["raw_name"] in liked_ids:
            completeness = min(1.0, completeness + 0.05)
        if entry["raw_name"] in disliked_ids:
            completeness = max(0.05, completeness - 0.35)
        entry["score"] = round(completeness, 4)
        entry["matching_score"] = round(completeness * 100, 1)
        entry["coverage"] = 100.0
        entry["ranking_score"] = round(completeness * 100, 1)
        entry["reasons"] = [f"Category: {entry['category']}", "Signature Moroccan dish"]
        entry["breakdown"] = {
            "region": 1.0 if entry["regions"] else 0.0,
            "ingredients": 1.0 if entry["ingredients"] else 0.0,
            "technique": 1.0 if entry["techniques"] else 0.0,
            "occasion": 1.0 if entry["occasions"] else 0.0,
            "diet_tags": 1.0 if entry["diet_tags"] else 0.0,
        }
        items.append(entry)

    items.sort(key=lambda x: (x["ranking_score"], len(x["ingredients"])), reverse=True)
    return items[:top_n]


def compute_local_recommendations(
    catalog: list[dict[str, Any]],
    profile: dict[str, Any],
    liked_ids: set[str],
    disliked_ids: set[str],
    top_n: int = 8,
) -> list[dict[str, Any]]:
    """Run local scoring matching Student 2's recommender.py logic."""
    if is_cold_start_profile(profile):
        return apply_cold_start_ranking(
            [normalize_item(x, i) for i, x in enumerate(catalog)],
            profile.get("dish_type", "Any"),
            liked_ids,
            disliked_ids,
            top_n,
        )

    req_dish_type = profile.get("dish_type", "Any")
    scored: list[dict[str, Any]] = []
    for i, raw in enumerate(catalog):
        norm = normalize_item(raw, i)
        if req_dish_type != "Any":
            classes_low = {c.lower() for c in norm["classes"]}
            if req_dish_type.lower() != norm["category"].lower() and req_dish_type.lower() not in classes_low:
                continue

        res = calculate_local_score(profile, norm)
        if res["score"] <= 0:
            continue

        rank_score = res["ranking_score"]
        if norm["raw_name"] in liked_ids:
            rank_score = min(100.0, rank_score + 4.0)
        if norm["raw_name"] in disliked_ids:
            rank_score = max(0.0, rank_score - 25.0)

        norm["matching_score"] = res["score"]
        norm["coverage"] = res["coverage"]
        norm["ranking_score"] = round(rank_score, 2)
        norm["score"] = round(max(0.0, min(1.0, rank_score / 100.0)), 4)
        norm["reasons"] = res["reasons"]
        norm["breakdown"] = res["breakdown"]
        scored.append(norm)

    scored.sort(key=lambda x: (x["ranking_score"], x["coverage"], x["matching_score"]), reverse=True)
    return scored[:top_n]


def parse_natural_query(
    text: str,
    regions: list[str],
    ingredients: list[str],
    techniques: list[str],
    occasions: list[str],
    diets: list[str],
    dish_classes: list[str],
) -> dict[str, Any]:
    """Parse free-text query into real OWL profile criteria."""
    q = text.lower().strip()
    updates: dict[str, Any] = {}
    if not q:
        return updates

    for r in regions:
        if r.lower() in q or (r == "AtlanticCoast" and any(w in q for w in ("atlantic", "coast", "coastal", "sea"))):
            updates["region"] = r
            break

    found_ing = []
    for ing in ingredients:
        if ing.lower() in q or (ing == "PreservedLemon" and "lemon" in q):
            found_ing.append(ing)
    if found_ing:
        updates["ingredients"] = found_ing

    tech_aliases = {
        "tagine": "TagineCooking",
        "steam": "Steaming",
        "couscous": "Steaming",
        "simmer": "Simmering",
        "bake": "Baking",
        "grill": "Grilling",
        "roast": "Roasting",
        "slow": "SlowCooking",
        "tanjia": "TanjiaMethod",
        "brew": "Brewing",
        "tea": "Brewing",
    }
    for t in techniques:
        if t.lower() in q:
            updates["technique"] = t
            break
    if "technique" not in updates:
        for kw, t_val in tech_aliases.items():
            if kw in q and t_val in techniques:
                updates["technique"] = t_val
                break

    for occ in occasions:
        if occ.lower() in q:
            updates["occasion"] = occ
            break

    found_diets = []
    for d in diets:
        if d.lower() in q or (d == "GlutenFree" and "gluten" in q) or (d == "DairyFree" and "dairy" in q):
            found_diets.append(d)
    if found_diets:
        updates["diet_tags"] = found_diets

    cls_aliases = {
        "tagine": "Tagine",
        "couscous": "CouscousDish",
        "soup": "Soup",
        "harira": "Soup",
        "salad": "Salad",
        "pastry": "Pastry",
        "bastilla": "Pastry",
        "bread": "Bread",
        "stew": "Stew",
        "tea": "Beverage",
    }
    for cls in dish_classes:
        if cls.lower() in q:
            updates["dish_type"] = cls
            break
    if "dish_type" not in updates:
        for kw, cls_val in cls_aliases.items():
            if kw in q and cls_val in dish_classes:
                updates["dish_type"] = cls_val
                break

    return updates


def build_sparql_preview(profile: dict[str, Any], top_n: int = 8) -> str:
    """Build an authentic SPARQL query matching https://example.org/moroccan-cuisine#."""
    cls = "m:Dish"
    if profile.get("dish_type") and profile["dish_type"] != "Any":
        cls = f"m:{profile['dish_type']}"

    lines = [
        f"PREFIX m: <{ONTOLOGY_PREFIX}>",
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>",
        "",
        "SELECT DISTINCT ?dish ?prepTime ?description WHERE {",
        f"    ?dish a/rdfs:subClassOf* {cls} .",
        "    OPTIONAL { ?dish m:prepTimeMinutes ?prepTime . }",
        "    OPTIONAL { ?dish m:description ?description . }",
    ]
    if profile.get("region") and profile["region"] != "Any":
        lines.append(f"    ?dish m:hasRegion m:{profile['region']} .")
    for ing in profile.get("ingredients") or []:
        lines.append(f"    ?dish m:hasIngredient m:{ing} .")
    if profile.get("technique") and profile["technique"] != "Any":
        lines.append(f"    ?dish m:usesTechnique m:{profile['technique']} .")
    if profile.get("occasion") and profile["occasion"] != "Any":
        lines.append(f"    ?dish m:servedDuring m:{profile['occasion']} .")
    for tag in profile.get("diet_tags") or []:
        lines.append(f"    ?dish m:suitableFor m:{tag} .")
    lines.append("}")
    lines.append(f"LIMIT {top_n}")
    return "\n".join(lines)


def generate_evaluation_snapshot() -> pd.DataFrame:
    """Fallback evaluation metrics matching SmartMorocco/tests/evaluate_recommendations.py."""
    return pd.DataFrame(
        [
            {"Profile": "P1 Chicken Tagine Everyday", "Precision@5": 0.60, "TopScore": 100.0},
            {"Profile": "P2 Vegan Tagine & Salads", "Precision@5": 0.60, "TopScore": 100.0},
            {"Profile": "P3 Atlantic Coast Seafood", "Precision@5": 0.40, "TopScore": 100.0},
            {"Profile": "P4 Marrakech Slow-Cooked", "Precision@5": 0.20, "TopScore": 100.0},
            {"Profile": "P5 Fes Royal Bastilla", "Precision@5": 0.60, "TopScore": 100.0},
            {"Profile": "P6 Souss Argan & Almond", "Precision@5": 0.20, "TopScore": 100.0},
            {"Profile": "P7 Ramadan Evening Comfort", "Precision@5": 0.60, "TopScore": 100.0},
            {"Profile": "P8 Friday Steamed Couscous", "Precision@5": 0.40, "TopScore": 100.0},
            {"Profile": "P9 Eid Al-Adha Specialties", "Precision@5": 0.40, "TopScore": 100.0},
            {"Profile": "P10 Mint Tea & Hospitality", "Precision@5": 0.40, "TopScore": 100.0},
        ]
    )


# ===========================================================================
# 6. DISH VISUALS, FOLIUM MAP & PYVIS ONTOLOGY GRAPH
# ===========================================================================
@lru_cache(maxsize=64)
def _load_local_dish_uri(dish_key: str) -> str | None:
    """Load a local dish photo from app/assets/dishes/ as a cached base64 data URI."""
    if not dish_key or not DISH_ASSETS_DIR.exists():
        return None
    mapped_stem = DISH_PHOTO_ALIASES.get(dish_key, "")
    stems = [dish_key] + ([mapped_stem] if mapped_stem and mapped_stem != dish_key else [])
    for stem in stems:
        for ext, mime in (
            (".jpg", "image/jpeg"),
            (".jpeg", "image/jpeg"),
            (".png", "image/png"),
            (".webp", "image/webp"),
        ):
            candidate = DISH_ASSETS_DIR / f"{stem}{ext}"
            if candidate.is_file():
                encoded = base64.b64encode(candidate.read_bytes()).decode("ascii")
                return f"data:{mime};base64,{encoded}"
    return None


@lru_cache(maxsize=128)
def _dish_illustration_uri(dish_name: str, category: str, region: str) -> str:
    """Return a clean bespoke dish-specific SVG illustration URI when no JPEG exists."""
    accent = REGION_HEX.get(region, "#4F46E5")
    key = dish_name.lower()

    motifs: dict[str, str] = {
        "Tagine": (
            "<path d='M48 128h124c0 16-26 28-62 28s-62-12-62-28z' fill='#B45309'/>"
            "<path d='M52 126l46-66c4-6 20-6 24 0l46 66z' fill='#D97706'/>"
            "<circle cx='110' cy='54' r='9' fill='#92400E'/>"
            "<ellipse cx='110' cy='126' rx='58' ry='7' fill='#FEF3C7' opacity='0.45'/>"
        ),
        "CouscousDish": (
            "<path d='M46 116h128c-6 26-30 40-64 40s-58-14-64-40z' fill='#1E293B'/>"
            "<path d='M52 116c16-34 100-34 116 0z' fill='#FBBF24'/>"
            "<circle cx='96' cy='102' r='8' fill='#EA580C'/>"
            "<circle cx='122' cy='98' r='7' fill='#16A34A'/>"
            "<circle cx='110' cy='109' r='6' fill='#FDE047'/>"
        ),
        "PastaDish": (
            "<ellipse cx='110' cy='128' rx='66' ry='18' fill='#F1F5F9' stroke='#CBD5E1' stroke-width='2.5'/>"
            "<path d='M62 124L110 62l48 62z' fill='#FEF3C7' stroke='#F59E0B' stroke-width='2'/>"
            "<path d='M84 96l52 18M76 110l68 12' stroke='#B45309' stroke-width='2.8' stroke-linecap='round'/>"
            "<circle cx='110' cy='72' r='5' fill='#D97706'/>"
        ),
        "Pastry": (
            "<ellipse cx='110' cy='120' rx='66' ry='22' fill='#E2E8F0'/>"
            "<ellipse cx='110' cy='112' rx='50' ry='24' fill='#F59E0B'/>"
            "<ellipse cx='110' cy='106' rx='46' ry='19' fill='#FDE68A'/>"
            "<path d='M82 96l56 20M138 96l-56 20' stroke='#B45309' stroke-width='3' stroke-linecap='round'/>"
        ),
        "Cookie": (
            "<ellipse cx='110' cy='126' rx='64' ry='20' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<ellipse cx='96' cy='112' rx='24' ry='16' fill='#D97706'/>"
            "<ellipse cx='126' cy='116' rx='22' ry='15' fill='#F59E0B'/>"
            "<circle cx='90' cy='109' r='3' fill='#FEF3C7'/>"
            "<circle cx='103' cy='113' r='2.5' fill='#78350F'/>"
            "<circle cx='124' cy='114' r='3' fill='#FEF3C7'/>"
            "<circle cx='134' cy='118' r='2.5' fill='#78350F'/>"
        ),
        "Dessert": (
            "<ellipse cx='110' cy='126' rx='62' ry='18' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<path d='M76 118c12-26 56-26 68 0z' fill='#B45309'/>"
            "<circle cx='98' cy='108' r='6' fill='#F59E0B'/>"
            "<circle cx='122' cy='108' r='6' fill='#FDE68A'/>"
            "<circle cx='110' cy='96' r='6' fill='#E11D48'/>"
        ),
        "Snack": (
            "<ellipse cx='110' cy='124' rx='64' ry='20' fill='#E2E8F0'/>"
            "<circle cx='90' cy='112' r='16' fill='#D97706'/>"
            "<circle cx='90' cy='112' r='6' fill='#E2E8F0'/>"
            "<circle cx='128' cy='114' r='16' fill='#F59E0B'/>"
            "<circle cx='128' cy='114' r='6' fill='#E2E8F0'/>"
        ),
        "Soup": (
            "<path d='M50 110h120c-6 28-28 42-60 42s-54-14-60-42z' fill='#334155'/>"
            "<ellipse cx='110' cy='110' rx='60' ry='14' fill='#EA580C'/>"
            "<circle cx='96' cy='110' r='5' fill='#FDE047'/>"
            "<circle cx='116' cy='107' r='4' fill='#16A34A'/>"
            "<circle cx='124' cy='113' r='4' fill='#FDE047'/>"
        ),
        "Salad": (
            "<ellipse cx='110' cy='118' rx='64' ry='28' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<circle cx='96' cy='114' r='18' fill='#6D28D9'/>"
            "<circle cx='124' cy='116' r='16' fill='#DC2626'/>"
            "<circle cx='110' cy='104' r='14' fill='#16A34A'/>"
        ),
        "Bread": (
            "<ellipse cx='110' cy='122' rx='64' ry='22' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<ellipse cx='110' cy='112' rx='50' ry='24' fill='#D97706'/>"
            "<path d='M84 108c16-8 36-8 52 0' stroke='#FEF3C7' stroke-width='3' fill='none' stroke-linecap='round'/>"
        ),
        "Beverage": (
            "<rect x='84' y='88' width='52' height='64' rx='8' fill='#E0F2FE' stroke='#94A3B8' stroke-width='2.5'/>"
            "<rect x='87' y='104' width='46' height='45' rx='5' fill='#F59E0B' opacity='0.85'/>"
            "<path d='M106 106c-10-18 6-30 16-24-2 12-10 20-16 24z' fill='#16A34A'/>"
        ),
        "Stew": (
            "<path d='M78 148c-12-22-12-54 4-76h56c16 22 16 54 4 76z' fill='#B45309'/>"
            "<ellipse cx='110' cy='72' rx='28' ry='7' fill='#78350F'/>"
            "<circle cx='110' cy='110' r='12' fill='#F59E0B' opacity='0.35'/>"
        ),
        "MeatDish": (
            "<ellipse cx='110' cy='124' rx='66' ry='22' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<line x1='66' y1='114' x2='154' y2='106' stroke='#64748B' stroke-width='4' stroke-linecap='round'/>"
            "<rect x='76' y='100' width='18' height='22' rx='5' fill='#9A3412'/>"
            "<rect x='101' y='98' width='18' height='22' rx='5' fill='#B45309'/>"
            "<rect x='126' y='96' width='18' height='22' rx='5' fill='#9A3412'/>"
        ),
        "Condiment": (
            "<path d='M62 114h96c-8 24-24 36-48 36s-40-12-48-36z' fill='#0F172A'/>"
            "<ellipse cx='110' cy='114' rx='48' ry='11' fill='#16A34A'/>"
            "<circle cx='98' cy='113' r='6' fill='#FACC15'/>"
            "<circle cx='120' cy='115' r='5' fill='#DC2626'/>"
        ),
        "Preserve": (
            "<rect x='80' y='78' width='60' height='74' rx='12' fill='#FEF3C7' stroke='#B45309' stroke-width='3'/>"
            "<rect x='76' y='68' width='68' height='14' rx='5' fill='#92400E'/>"
            "<rect x='86' y='98' width='48' height='44' rx='6' fill='#D97706' opacity='0.85'/>"
        ),
        "Dish": (
            "<ellipse cx='110' cy='120' rx='66' ry='26' fill='#F8FAFC' stroke='#0EA5E9' stroke-width='3'/>"
            "<circle cx='88' cy='114' r='11' fill='#16A34A'/>"
            "<circle cx='114' cy='110' r='11' fill='#EA580C'/>"
            "<circle cx='132' cy='120' r='10' fill='#7C3AED'/>"
        ),
    }

    # Dish-specific customizations so related items stay distinct
    if "bissara" in key:
        shape = (
            "<path d='M50 112h120c-6 28-28 40-60 40s-54-12-60-40z' fill='#9A3412'/>"
            "<ellipse cx='110' cy='112' rx='60' ry='13' fill='#84CC16'/>"
            "<path d='M90 112c12-6 28 6 40 0' stroke='#FACC15' stroke-width='4' fill='none' stroke-linecap='round'/>"
            "<circle cx='110' cy='112' r='4' fill='#DC2626'/>"
        )
    elif "beet" in key:
        shape = (
            "<ellipse cx='110' cy='120' rx='64' ry='24' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<circle cx='96' cy='116' r='16' fill='#881337'/>"
            "<circle cx='124' cy='118' r='15' fill='#BE123C'/>"
            "<circle cx='110' cy='106' r='12' fill='#16A34A'/>"
        )
    elif "carrot" in key:
        shape = (
            "<ellipse cx='110' cy='120' rx='64' ry='24' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<circle cx='94' cy='114' r='14' fill='#EA580C'/>"
            "<circle cx='124' cy='116' r='14' fill='#F97316'/>"
            "<circle cx='110' cy='106' r='11' fill='#15803D'/>"
        )
    elif "briouat" in key:
        shape = (
            "<ellipse cx='110' cy='126' rx='64' ry='18' fill='#F1F5F9' stroke='#CBD5E1' stroke-width='2.5'/>"
            "<polygon points='72,120 100,82 128,120' fill='#D97706'/>"
            "<polygon points='102,124 130,86 156,124' fill='#F59E0B'/>"
        )
    elif "kaab" in key:
        shape = (
            "<ellipse cx='110' cy='126' rx='64' ry='18' fill='#F1F5F9' stroke='#CBD5E1' stroke-width='2.5'/>"
            "<path d='M70 116c18-24 62-24 80 0-24-8-56-8-80 0z' fill='#FDE68A' stroke='#D97706' stroke-width='2.5'/>"
        )
    elif "orange" in key:
        shape = (
            "<ellipse cx='110' cy='122' rx='64' ry='22' fill='#FFFFFF' stroke='#CBD5E1' stroke-width='3'/>"
            "<circle cx='94' cy='114' r='16' fill='#FB923C'/>"
            "<circle cx='126' cy='116' r='16' fill='#F97316'/>"
            "<path d='M86 110l16 8M118 112l16 8' stroke='#78350F' stroke-width='2.2'/>"
        )
    elif "dates" in key:
        shape = (
            "<rect x='122' y='84' width='32' height='60' rx='6' fill='#F8FAFC' stroke='#CBD5E1' stroke-width='2.5'/>"
            "<rect x='125' y='98' width='26' height='42' rx='4' fill='#FFFFFF'/>"
            "<ellipse cx='88' cy='122' rx='28' ry='14' fill='#451A03'/>"
            "<ellipse cx='82' cy='116' rx='11' ry='6' fill='#78350F'/>"
            "<ellipse cx='98' cy='118' rx='11' ry='6' fill='#78350F'/>"
        )
    elif "tfaya" in key:
        shape = (
            "<path d='M62 116h96c-8 22-24 34-48 34s-40-12-48-34z' fill='#334155'/>"
            "<path d='M68 116c16-24 68-24 84 0z' fill='#92400E'/>"
            "<circle cx='98' cy='106' r='4' fill='#FACC15'/>"
            "<circle cx='122' cy='108' r='4' fill='#FACC15'/>"
        )
    elif "ghriba" in key or "fekkas" in key:
        shape = motifs["Cookie"]
    else:
        shape = motifs.get(category, motifs["Tagine"])

    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 220'>"
        "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        f"<stop offset='0%' stop-color='{accent}' stop-opacity='0.14'/>"
        "<stop offset='100%' stop-color='#F8FAFC'/></linearGradient></defs>"
        "<rect width='220' height='220' fill='url(#g)'/>"
        "<circle cx='110' cy='112' r='78' fill='#FFFFFF' opacity='0.82'/>"
        f"{shape}</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def resolve_dish_image_uri(item: dict[str, Any]) -> tuple[str, bool]:
    """Return (image_uri, is_photo) using live URL, local JPG, or SVG fallback."""
    ext_url = str(item.get("image_url") or "").strip()
    if ext_url.startswith(("http://", "https://", "data:image/")):
        return ext_url, True
    raw_name = str(item.get("raw_name") or item.get("id") or item.get("name") or "")
    local_uri = _load_local_dish_uri(raw_name)
    if local_uri:
        return local_uri, True
    return (
        _dish_illustration_uri(
            raw_name,
            str(item.get("category") or "Tagine"),
            str(item.get("primary_region") or "Morocco"),
        ),
        False,
    )


def render_folium_map_html(items: list[dict[str, Any]], selected_region: str) -> str | None:
    """Render an interactive Folium map plotting dishes across Moroccan culinary regions."""
    if not HAS_FOLIUM or folium is None:
        return None

    if selected_region != "Any" and selected_region in REGION_COORDINATES:
        center = list(REGION_COORDINATES[selected_region])
        zoom = 9
    elif items:
        center = [sum(i["lat"] for i in items) / len(items), sum(i["lon"] for i in items) / len(items)]
        zoom = 6
    else:
        center = [32.3, -6.9]
        zoom = 6

    m = folium.Map(location=center, zoom_start=zoom, tiles="CartoDB positron", control_scale=True)

    # Spread overlapping region coordinates in a tight ring so every dish pin is clickable
    coord_seen: dict[tuple[float, float], int] = {}
    bounds: list[list[float]] = []

    for rank, item in enumerate(items, start=1):
        base_lat, base_lon = float(item["lat"]), float(item["lon"])
        key = (round(base_lat, 3), round(base_lon, 3))
        idx_at_loc = coord_seen.get(key, 0)
        coord_seen[key] = idx_at_loc + 1
        if idx_at_loc > 0:
            import math
            angle = idx_at_loc * (2 * math.pi / 7.0)
            radius = 0.045 + 0.02 * (idx_at_loc // 7)
            lat = base_lat + radius * math.sin(angle)
            lon = base_lon + radius * math.cos(angle)
        else:
            lat, lon = base_lat, base_lon

        bounds.append([lat, lon])
        region = item.get("primary_region", "Morocco")
        pin_bg = REGION_HEX.get(region, "#4F46E5")
        safe_name = html.escape(item["name"])
        safe_cat = html.escape(item["category"])
        safe_region = html.escape(", ".join(item.get("regions") or ["Morocco"]))
        safe_reasons = html.escape(" · ".join(item["reasons"][:3]))
        img_uri, _ = resolve_dish_image_uri(item)
        diets_html = " ".join(
            f"<span style='background:#ECFDF5;color:#047857;border:1px solid #A7F3D0;padding:2px 7px;border-radius:99px;font-size:10px;font-weight:600;'>{html.escape(d)}</span>"
            for d in item["diet_tags"][:4]
        )

        icon_html = (
            f"<div style='width:30px;height:30px;border-radius:999px;background:{pin_bg};"
            "color:#FFFFFF;font-family:Inter,system-ui,sans-serif;font-size:12px;font-weight:700;"
            "display:flex;align-items:center;justify-content:center;border:2.5px solid #FFFFFF;"
            "box-shadow:0 4px 12px rgba(15,23,42,0.28);'>"
            f"{rank}</div>"
        )

        prep_str = f"{item['prep_time']} min" if item.get("prep_time") else "Traditional"
        popup_html = f"""
        <div style="font-family:Inter,system-ui,sans-serif;min-width:255px;color:#0F172A;padding:2px;">
            <div style="display:flex;gap:10px;align-items:center;margin-bottom:7px;">
                <img src="{img_uri}" alt="{safe_name}" style="width:58px;height:58px;border-radius:9px;object-fit:cover;border:1px solid #E2E8F0;flex-shrink:0;"/>
                <div style="min-width:0;">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:3px;">
                        <span style="font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:{pin_bg};">
                            #{rank:02d} &middot; {safe_cat}
                        </span>
                        <span style="background:#EEF2FF;color:#4338CA;font-size:10px;font-weight:700;padding:2px 7px;border-radius:99px;">
                            {item['ranking_score']:.0f}%
                        </span>
                    </div>
                    <div style="font-size:13.5px;font-weight:700;line-height:1.25;margin-bottom:2px;">{safe_name}</div>
                    <div style="font-size:11px;color:#64748B;">Region: <b style="color:#334155;">{safe_region}</b></div>
                </div>
            </div>
            <div style="display:flex;gap:10px;font-size:11.5px;color:#334155;padding:6px 0;border-top:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;margin-bottom:6px;">
                <span><b>{prep_str}</b></span>
                <span>Coverage: <b>{item['coverage']:.0f}%</b></span>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:7px;">{diets_html}</div>
            <div style="background:#F8FAFC;border-left:2.5px solid #4F46E5;padding:5px 8px;border-radius:4px;font-size:11px;color:#334155;">
                {safe_reasons}
            </div>
        </div>
        """

        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=305),
            tooltip=f"#{rank} {item['name']} ({item['ranking_score']:.0f}%)",
            icon=folium.DivIcon(icon_size=(30, 30), icon_anchor=(15, 15), html=icon_html),
        ).add_to(m)

    if len(bounds) > 1 and selected_region == "Any":
        m.fit_bounds(bounds, padding=(42, 42))

    return m._repr_html_()


def build_pyvis_graph_html(
    graph: dict[str, list[dict[str, str]]],
    allowed_types: set[str],
    view_mode: str,
    matched_raw_names: set[str],
    search_query: str,
    physics_enabled: bool,
) -> tuple[str | None, int, int]:
    """Build interactive PyVis knowledge graph from the OWL ontology."""
    if not HAS_PYVIS or Network is None:
        return None, 0, 0

    raw_nodes = graph.get("nodes", [])
    raw_edges = graph.get("edges", [])
    node_map = {n["id"]: n for n in raw_nodes}

    if view_mode == "Category Hierarchy":
        selected_ids = {n["id"] for n in raw_nodes if n["type"] in {"RootClass", "Class", "Subclass"}}
    elif view_mode == "Recommended Dishes Network":
        seeds = {n["id"] for n in raw_nodes if n["id"] in matched_raw_names or n["label"] in matched_raw_names}
        if not seeds:
            seeds = {n["id"] for n in raw_nodes if n["type"] == "Dish" and n["id"] != "Dish"}
        selected_ids = set(seeds)
        for e in raw_edges:
            if e["source"] in seeds:
                selected_ids.add(e["target"])
            if e["target"] in seeds:
                selected_ids.add(e["source"])
    else:
        selected_ids = {n["id"] for n in raw_nodes if n["type"] in allowed_types}

    q = search_query.strip().lower()
    if q:
        hits = {
            nid for nid in selected_ids
            if q in node_map[nid]["label"].lower() or q in node_map[nid].get("desc", "").lower()
        }
        if hits:
            expanded = set(hits)
            for e in raw_edges:
                if e["source"] in hits and e["target"] in node_map:
                    expanded.add(e["target"])
                if e["target"] in hits and e["source"] in node_map:
                    expanded.add(e["source"])
            selected_ids = expanded
        else:
            selected_ids = set()

    filtered_nodes = [n for n in raw_nodes if n["id"] in selected_ids]
    filtered_edges = [e for e in raw_edges if e["source"] in selected_ids and e["target"] in selected_ids]

    net = Network(height="575px", width="100%", directed=True, bgcolor="#FFFFFF", font_color="#0F172A")

    for n in filtered_nodes:
        style = NODE_PALETTE.get(n["type"], {"color": "#64748B", "shape": "dot"})
        is_hit = bool(q and q in n["label"].lower())
        is_matched = n["id"] in matched_raw_names
        size = 28 if n["type"] == "RootClass" else 22 if n["type"] == "Class" else 17 if n["type"] == "Subclass" else 15
        if is_matched or is_hit:
            size += 6
        net.add_node(
            n["id"],
            label=n["label"],
            title=f"{n['label']}\nType: {n['type']}\n{n.get('desc', '')}",
            color={
                "background": style["color"],
                "border": "#0F172A" if is_hit else "#6366F1" if is_matched else "#FFFFFF",
                "highlight": {"background": "#4F46E5", "border": "#0F172A"},
            },
            shape=style["shape"],
            size=size,
            borderWidth=3.5 if (is_matched or is_hit) else 2,
            shadow={"enabled": True, "color": "rgba(15,23,42,0.12)", "size": 8, "x": 0, "y": 2},
            font={"size": 11, "face": "Inter, system-ui, sans-serif", "color": "#0F172A"},
        )

    edge_colors = {
        "subClassOf": "#4F46E5",
        "rdf:type": "#94A3B8",
        "hasIngredient": "#D97706",
        "suitableFor": "#059669",
        "hasRegion": "#2563EB",
        "usesTechnique": "#7C3AED",
        "servedDuring": "#0891B2",
    }

    for e in filtered_edges:
        lbl = e.get("label", "")
        net.add_edge(
            e["source"],
            e["target"],
            label=lbl,
            color={"color": edge_colors.get(lbl, "#CBD5E1"), "opacity": 0.72},
            width=1.4 if lbl == "subClassOf" else 1.1,
            arrows={"to": {"enabled": True, "scaleFactor": 0.6}},
            font={"size": 9, "align": "middle", "color": "#64748B", "background": "#FFFFFF", "strokeWidth": 0},
        )

    options = {
        "physics": {
            "enabled": physics_enabled,
            "barnesHut": {
                "gravitationalConstant": -5200,
                "centralGravity": 0.28,
                "springLength": 148,
                "springConstant": 0.045,
                "damping": 0.16,
            },
            "stabilization": {"iterations": 120},
        },
        "interaction": {"hover": True, "navigationButtons": True, "keyboard": True, "tooltipDelay": 100},
        "edges": {"smooth": {"type": "dynamic"}},
    }
    net.set_options(json.dumps(options))

    if hasattr(net, "generate_html"):
        html_str = net.generate_html(notebook=False)
    else:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "ontology_graph.html"
            net.save_graph(str(out_path))
            html_str = out_path.read_text(encoding="utf-8")

    return html_str, len(filtered_nodes), len(filtered_edges)


# ===========================================================================
# 7. STATE MANAGEMENT & UI RENDERERS
# ===========================================================================
def init_session_state() -> None:
    defaults: dict[str, Any] = {
        "lang": "EN",
        "liked_ids": set(),
        "disliked_ids": set(),
        "saved_ids": set(),
        "feedback_log": [],
        "api_url": "http://127.0.0.1:8000",
        "api_status": None,
        "last_api_debug": {},
        "nlp_banner": "",
        "_pending_updates": {},
        "active_demo_profile": "Chicken Tagine Everyday (Halal)",
        "f_region": "Morocco",
        "f_dish_type": "Any",
        "f_ingredients": ["Chicken", "Olive"],
        "f_technique": "TagineCooking",
        "f_occasion": "Everyday",
        "f_diets": ["Halal"],
        "f_top_n": 8,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def apply_pending_updates() -> None:
    pending = st.session_state.get("_pending_updates")
    if pending:
        for k, v in pending.items():
            st.session_state[k] = v
        st.session_state["_pending_updates"] = {}


def apply_profile_preset() -> None:
    preset_name = st.session_state.get("active_demo_profile", "Custom")
    preset = DEMO_PROFILES.get(preset_name, {})
    if not preset:
        return
    mapping = {
        "region": "f_region",
        "dish_type": "f_dish_type",
        "ingredients": "f_ingredients",
        "technique": "f_technique",
        "occasion": "f_occasion",
        "diet_tags": "f_diets",
    }
    for src_k, dst_k in mapping.items():
        if src_k in preset:
            st.session_state[dst_k] = preset[src_k]


def reset_all_filters() -> None:
    st.session_state["active_demo_profile"] = "Cold Start (Empty Profile)"
    st.session_state["f_region"] = "Any"
    st.session_state["f_dish_type"] = "Any"
    st.session_state["f_ingredients"] = []
    st.session_state["f_technique"] = "Any"
    st.session_state["f_occasion"] = "Any"
    st.session_state["f_diets"] = []
    st.session_state["nlp_banner"] = ""


def record_feedback(item: dict[str, Any], action: str) -> None:
    iid = item["raw_name"]
    if action == "like":
        if iid in st.session_state["liked_ids"]:
            st.session_state["liked_ids"].remove(iid)
        else:
            st.session_state["liked_ids"].add(iid)
            st.session_state["disliked_ids"].discard(iid)
    elif action == "dislike":
        if iid in st.session_state["disliked_ids"]:
            st.session_state["disliked_ids"].remove(iid)
        else:
            st.session_state["disliked_ids"].add(iid)
            st.session_state["liked_ids"].discard(iid)
    elif action == "save":
        if iid in st.session_state["saved_ids"]:
            st.session_state["saved_ids"].remove(iid)
        else:
            st.session_state["saved_ids"].add(iid)

    st.session_state["feedback_log"].insert(
        0,
        {
            "Time": datetime.now().strftime("%H:%M:%S"),
            "Dish": item["name"],
            "Action": action.upper(),
            "Region": item["primary_region"],
            "Category": item["category"],
        },
    )
    st.session_state["feedback_log"] = st.session_state["feedback_log"][:25]


def section_header(icon_name: str, title: str, subtitle: str = "") -> None:
    sub_html = f"<div class='sec-sub'>{html.escape(subtitle)}</div>" if subtitle else ""
    st.markdown(
        f"<div class='sec-head'>{svg_icon(icon_name)}<span>{html.escape(title)}</span></div>{sub_html}",
        unsafe_allow_html=True,
    )


def score_ring_svg(score_pct: float) -> str:
    """Return a clean radial progress ring SVG for a 0..100 ranking score."""
    import math
    pct = max(0, min(100, int(round(score_pct))))
    r = 18
    circ = 2 * math.pi * r
    dash = circ * (pct / 100.0)
    color = "#059669" if pct >= 85 else "#4F46E5" if pct >= 60 else "#D97706"
    return (
        f"<svg width='44' height='44' viewBox='0 0 44 44'>"
        f"<circle cx='22' cy='22' r='{r}' fill='none' stroke='#E2E8F0' stroke-width='4'/>"
        f"<circle cx='22' cy='22' r='{r}' fill='none' stroke='{color}' stroke-width='4' "
        f"stroke-linecap='round' stroke-dasharray='{dash:.1f} {circ:.1f}' "
        f"transform='rotate(-90 22 22)'/>"
        f"<text x='22' y='26' text-anchor='middle' font-size='11' font-weight='700' "
        f"fill='#0F172A' font-family='Inter,system-ui,sans-serif'>{pct}</text>"
        f"</svg>"
    )


@lru_cache(maxsize=1)
def get_brand_logo_html(size_px: int = 52) -> str:
    """Return an HTML img tag for the generated brand logo, or a crisp SVG emblem fallback."""
    for ext, mime in ((".jpg", "image/jpeg"), (".png", "image/png"), (".webp", "image/webp")):
        candidate = ASSETS_DIR / f"brand_logo{ext}"
        if candidate.is_file():
            b64 = base64.b64encode(candidate.read_bytes()).decode("ascii")
            return f"<img src='data:{mime};base64,{b64}' alt='TasteWise AI Logo'/>"
    # Bespoke 8-point Moroccan Zellij star + AI nodes SVG logo
    return (
        f"<svg width='{int(size_px * 0.6)}' height='{int(size_px * 0.6)}' viewBox='0 0 48 48' fill='none' xmlns='http://www.w3.org/2000/svg'>"
        "<rect x='11' y='11' width='26' height='26' rx='3' stroke='white' stroke-width='2.4'/>"
        "<rect x='11' y='11' width='26' height='26' rx='3' transform='rotate(45 24 24)' stroke='white' stroke-width='2.4'/>"
        "<circle cx='24' cy='24' r='4.5' fill='#A5B4FC'/>"
        "<circle cx='24' cy='9' r='2.2' fill='#34D399'/>"
        "<circle cx='24' cy='39' r='2.2' fill='#34D399'/>"
        "<circle cx='9' cy='24' r='2.2' fill='#34D399'/>"
        "<circle cx='39' cy='24' r='2.2' fill='#34D399'/>"
        "</svg>"
    )


def render_hero_header(
    t: dict[str, str],
    catalog_count: int,
    graph: dict[str, list[dict[str, str]]],
    facets: dict[str, list[str]],
) -> None:
    n_nodes = len(graph.get("nodes", []))
    n_ings = len(facets.get("ingredients", DEFAULT_INGREDIENTS))
    n_techs = len(facets.get("techniques", DEFAULT_TECHNIQUES))

    render_html(
        f"""
        <div class="hero-shell">
            <div class="hero-row">
                <div>
                    <div class="hero-brand">
                        <div class="hero-logo">{get_brand_logo_html(52)}</div>
                        <div>
                            <div class="hero-eyebrow">{html.escape(t['brand_eyebrow'])}</div>
                            <h1 class="hero-title">{html.escape(t['brand_title'])}</h1>
                        </div>
                    </div>
                    <p class="hero-subtitle">{html.escape(t['brand_sub'])}</p>
                </div>
            </div>
            <div class="hero-stats">
                <div class="stat-cell">
                    <div class="stat-val">{catalog_count}</div>
                    <div class="stat-lbl">Curated Moroccan Dishes</div>
                </div>
                <div class="stat-cell">
                    <div class="stat-val">{n_ings}</div>
                    <div class="stat-lbl">Authentic Ingredients</div>
                </div>
                <div class="stat-cell">
                    <div class="stat-val">{n_techs}</div>
                    <div class="stat-lbl">Cooking Traditions</div>
                </div>
                <div class="stat-cell">
                    <div class="stat-val">{n_nodes}</div>
                    <div class="stat-lbl">Culinary Connections</div>
                </div>
            </div>
        </div>
        """
    )


def render_active_chips(profile: dict[str, Any]) -> None:
    chips: list[tuple[str, str]] = []
    if profile.get("region") != "Any":
        chips.append((f"Region: {profile['region']}", "pill"))
    if profile.get("dish_type") != "Any":
        chips.append((profile["dish_type"], "pill pill-indigo"))
    for ing in profile.get("ingredients") or []:
        chips.append((ing, "pill pill-amber"))
    if profile.get("technique") != "Any":
        chips.append((profile["technique"], "pill pill-sky"))
    if profile.get("occasion") != "Any":
        chips.append((profile["occasion"], "pill"))
    for d in profile.get("diet_tags") or []:
        chips.append((d, "pill pill-emerald"))

    if not chips:
        return
    html_chips = "".join(f"<span class='{cls}'>{html.escape(lbl)}</span>" for lbl, cls in chips)
    st.markdown(f"<div class='chip-row'>{html_chips}</div>", unsafe_allow_html=True)


def render_recommendation_card(item: dict[str, Any], rank: int) -> None:
    rank_cls = f"rank-{rank}" if rank in (1, 2, 3) else ""
    img_uri, _ = resolve_dish_image_uri(item)

    diets_html = "".join(
        f"<span class='pill pill-emerald'>{svg_icon('check')}{html.escape(d)}</span>"
        for d in item["diet_tags"][:4]
    )
    tech_pills = "".join(
        f"<span class='pill pill-sky'>{html.escape(t_name)}</span>"
        for t_name in item["techniques"][:2]
    )
    occ_pills = "".join(
        f"<span class='pill'>{html.escape(o_name)}</span>"
        for o_name in item["occasions"][:2]
    )

    bd = item["breakdown"]
    bar_specs = [
        ("Region (20%)", bd["region"], "#2563EB"),
        ("Ingredients (25%)", bd["ingredients"], "#D97706"),
        ("Technique (10%)", bd["technique"], "#7C3AED"),
        ("Occasion (15%)", bd["occasion"], "#0891B2"),
        ("Diet Tags (30%)", bd["diet_tags"], "#059669"),
    ]
    bars_html = "".join(
        f"<div><div class='mb-head'><span>{lbl}</span><span>{int(round(val * 100))}%</span></div>"
        f"<div class='mb-track'><div class='mb-fill' style='width:{int(round(val * 100))}%;background:{col};'></div></div></div>"
        for lbl, val, col in bar_specs
    )

    prep_html = (
        f"<span class='meta-item'>{svg_icon('clock')}{item['prep_time']} min</span>"
        if item.get("prep_time")
        else ""
    )
    spicy_html = (
        f"<span class='meta-item'>{svg_icon('flame')}Spicy</span>"
        if item.get("is_spicy")
        else ""
    )
    region_txt = ", ".join(item.get("regions") or ["Morocco"])

    render_html(
        f"""
        <div class="rec-card">
            <div class="rec-body">
                <div class="dish-thumb-wrap">
                    <img class="dish-thumb" src="{img_uri}" alt="{html.escape(item['name'])}" />
                </div>
                <div class="rec-main">
                    <div class="rec-top">
                        <div class="rec-left">
                            <div class="rank-num {rank_cls}">{rank:02d}</div>
                            <div>
                                <h3 class="rec-title">{html.escape(item['name'])}</h3>
                                <div class="rec-meta">
                                    <span class="meta-item">{svg_icon('pin')}{html.escape(region_txt)}</span>
                                    {prep_html}
                                    <span class="meta-item">Match <b>{item['matching_score']:.0f}%</b></span>
                                    <span class="meta-item">Coverage <b>{item['coverage']:.0f}%</b></span>
                                    {spicy_html}
                                </div>
                            </div>
                        </div>
                        <div class="ring-wrap">
                            {score_ring_svg(item['ranking_score'])}
                            <div class="ring-label">
                                <div class="ring-pct">{item['ranking_score']:.0f}%</div>
                                <div class="ring-sub">Rank</div>
                            </div>
                        </div>
                    </div>
                    <p class="rec-desc">{html.escape(item['description'])}</p>
                    <div class="chip-row" style="margin:0.15rem 0 0.45rem 0;">
                        <span class="pill pill-indigo">{html.escape(item['category'])}</span>
                        {tech_pills}
                        {occ_pills}
                        {diets_html}
                    </div>
                </div>
            </div>
            <div class="mini-bars">{bars_html}</div>
        </div>
        """
    )

    iid = item["raw_name"]
    is_liked = iid in st.session_state["liked_ids"]
    is_disliked = iid in st.session_state["disliked_ids"]
    is_saved = iid in st.session_state["saved_ids"]

    c_like, c_dislike, c_save, c_more = st.columns([0.95, 1.0, 0.95, 3.6])
    with c_like:
        if st.button("Liked" if is_liked else "Like", key=f"like_{rank}_{iid}", type="primary" if is_liked else "secondary", use_container_width=True):
            record_feedback(item, "like")
            st.rerun()
    with c_dislike:
        if st.button("Disliked" if is_disliked else "Dislike", key=f"dislike_{rank}_{iid}", type="primary" if is_disliked else "secondary", use_container_width=True):
            record_feedback(item, "dislike")
            st.rerun()
    with c_save:
        if st.button("Saved" if is_saved else "Save", key=f"save_{rank}_{iid}", type="primary" if is_saved else "secondary", use_container_width=True):
            record_feedback(item, "save")
            st.rerun()
    with c_more:
        with st.expander("Ingredients & dish details"):
            if item.get("reasons"):
                st.caption("**Why it matches:** " + " · ".join(item["reasons"]))
            if item.get("ingredients"):
                st.caption("**Ingredients:** " + ", ".join(item["ingredients"]))
            if item.get("flavors"):
                st.caption("**Flavor profile:** " + ", ".join(item["flavors"]))
            if item.get("courses"):
                st.caption("**Course:** " + ", ".join(item["courses"]))
            st.caption("**Category:** " + ", ".join(item.get("classes", [])))


# ===========================================================================
# 8. SIDEBAR (CLEAN USER-FRIENDLY FILTER PANEL)
# ===========================================================================
def render_sidebar(facets: dict[str, list[str]]) -> tuple[dict[str, Any], dict[str, str], str, str]:
    regions = facets.get("regions") or DEFAULT_REGIONS
    dish_classes = facets.get("dish_classes") or DEFAULT_DISH_CLASSES
    ingredients_opts = facets.get("ingredients") or DEFAULT_INGREDIENTS
    techniques = facets.get("techniques") or DEFAULT_TECHNIQUES
    occasions = facets.get("occasions") or DEFAULT_OCCASIONS
    diets = facets.get("diet_tags") or DEFAULT_DIETS

    source_mode = "Auto (Live if available)"
    api_url = st.session_state.get("api_url", "http://127.0.0.1:8000")

    with st.sidebar:
        render_html(
            f"""
            <div class="sb-brand">
                <div class="sb-brand-mark">{get_brand_logo_html(34)}</div>
                <div>
                    <div class="sb-brand-name">TasteWise AI</div>
                    <div class="sb-brand-sub">Moroccan Gastronomy</div>
                </div>
            </div>
            """
        )

        lang = st.radio("Language", ["EN", "FR"], horizontal=True, key="lang", label_visibility="collapsed")
        t = I18N[lang]

        st.markdown("<div class='sb-section'>Quick Presets</div>", unsafe_allow_html=True)
        st.selectbox(
            t["profiles_header"],
            list(DEMO_PROFILES.keys()),
            key="active_demo_profile",
            label_visibility="collapsed",
        )
        st.button("Load Preset Profile", use_container_width=True, on_click=apply_profile_preset)

        st.markdown(f"<div class='sb-section'>{html.escape(t['sidebar_title'])}</div>", unsafe_allow_html=True)

        # Ensure current state values exist in option lists
        if st.session_state["f_region"] not in ["Any", *regions]:
            st.session_state["f_region"] = "Any"
        if st.session_state["f_dish_type"] not in ["Any", *dish_classes]:
            st.session_state["f_dish_type"] = "Any"
        if st.session_state["f_technique"] not in ["Any", *techniques]:
            st.session_state["f_technique"] = "Any"
        if st.session_state["f_occasion"] not in ["Any", *occasions]:
            st.session_state["f_occasion"] = "Any"
        st.session_state["f_ingredients"] = [x for x in st.session_state["f_ingredients"] if x in ingredients_opts]
        st.session_state["f_diets"] = [x for x in st.session_state["f_diets"] if x in diets]

        region = st.selectbox(t["region"], ["Any", *regions], key="f_region")
        dish_type = st.selectbox(t["dish_type"], ["Any", *dish_classes], key="f_dish_type")
        ingredients = st.multiselect(t["ingredients"], ingredients_opts, key="f_ingredients")
        technique = st.selectbox(t["technique"], ["Any", *techniques], key="f_technique")
        occasion = st.selectbox(t["occasion"], ["Any", *occasions], key="f_occasion")
        diet_tags = st.multiselect(t["diets"], diets, key="f_diets")
        top_n = st.slider(t["top_n"], 3, 20, step=1, key="f_top_n")

        st.write("")
        c1, c2 = st.columns([1.4, 1.0])
        with c1:
            st.button(t["cta_recommend"], type="primary", use_container_width=True)
        with c2:
            st.button(t["cta_reset"], use_container_width=True, on_click=reset_all_filters)

    profile = {
        "region": region,
        "dish_type": dish_type,
        "ingredients": ingredients,
        "technique": technique,
        "occasion": occasion,
        "diet_tags": diet_tags,
        "top_n": top_n,
    }
    return profile, t, source_mode, api_url


# ===========================================================================
# 9. LIVE BACKEND DATA PIPELINE
# ===========================================================================
def load_culinary_data(
    profile: dict[str, Any],
    source_mode: str,
    api_url: str,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, list[dict[str, str]]],
    dict[str, list[str]],
    pd.DataFrame,
    bool,
    str | None,
]:
    """Fetch dishes, recommendations, graph, facets, and evaluation from FastAPI or fallback."""
    clean_url = api_url.rstrip("/")
    api_payload = {
        "region": None if profile["region"] == "Any" else profile["region"],
        "dish_type": None if profile["dish_type"] == "Any" else profile["dish_type"],
        "ingredients": profile["ingredients"],
        "technique": None if profile["technique"] == "Any" else profile["technique"],
        "occasion": None if profile["occasion"] == "Any" else profile["occasion"],
        "diet_tags": profile["diet_tags"],
        "top_n": int(profile["top_n"]),
    }

    want_live = source_mode in {"Auto (Live if available)", "Live FastAPI Backend"}
    api_error: str | None = None
    live_active = False

    catalog = [normalize_item(x, i) for i, x in enumerate(SAMPLE_DISH_CATALOG)]
    graph = SAMPLE_ONTOLOGY_GRAPH
    facets: dict[str, list[str]] = {
        "regions": DEFAULT_REGIONS,
        "dish_classes": DEFAULT_DISH_CLASSES,
        "ingredients": DEFAULT_INGREDIENTS,
        "techniques": DEFAULT_TECHNIQUES,
        "occasions": DEFAULT_OCCASIONS,
        "diet_tags": DEFAULT_DIETS,
    }
    eval_df = generate_evaluation_snapshot()
    recommendations: list[dict[str, Any]] = []

    if want_live:
        dishes_raw, dishes_err, dishes_ms = _http_json(f"{clean_url}/dishes", timeout=3.5)
        if dishes_err is None and isinstance(dishes_raw, dict) and dishes_raw.get("dishes") is not None:
            live_active = True
            catalog = [normalize_item(x, i) for i, x in enumerate(dishes_raw["dishes"])]

            g_raw, _, g_ms = _http_json(f"{clean_url}/ontology/graph?max_dishes=28", timeout=3.5)
            if g_raw is not None:
                graph = normalize_graph(g_raw)
                if isinstance(g_raw, dict) and isinstance(g_raw.get("facets"), dict):
                    facets = g_raw["facets"]

            ev_raw, _, _ = _http_json(f"{clean_url}/evaluate", timeout=3.0)
            if isinstance(ev_raw, dict) and ev_raw.get("results"):
                eval_df = pd.DataFrame(ev_raw["results"])

            if is_cold_start_profile(profile):
                recommendations = apply_cold_start_ranking(
                    catalog,
                    profile["dish_type"],
                    st.session_state["liked_ids"],
                    st.session_state["disliked_ids"],
                    int(profile["top_n"]),
                )
                rec_ms = dishes_ms
                rec_preview: Any = [
                    {"name": r["raw_name"], "ranking_score": r["ranking_score"], "reasons": r["reasons"]}
                    for r in recommendations[:3]
                ]
            else:
                rec_raw, rec_err, rec_ms = _http_json(
                    f"{clean_url}/recommend", method="POST", payload=api_payload, timeout=3.5
                )
                if rec_err is None and isinstance(rec_raw, dict):
                    rec_list = rec_raw.get("recommendations") or []
                    recommendations = [normalize_item(item, i) for i, item in enumerate(rec_list)]
                    rec_preview = rec_raw
                else:
                    api_error = rec_err
                    recommendations = []
                    rec_preview = {"error": rec_err}

            st.session_state["last_api_debug"] = {
                "endpoint": f"{clean_url}/recommend",
                "mode": "LIVE",
                "latency_ms": round(rec_ms, 1),
                "dishes_latency_ms": round(dishes_ms, 1),
                "graph_latency_ms": round(g_ms, 1),
                "request": api_payload,
                "response_preview": rec_preview,
            }
        else:
            api_error = dishes_err or "FastAPI backend unreachable"

    if not live_active:
        recommendations = compute_local_recommendations(
            catalog=SAMPLE_DISH_CATALOG,
            profile=profile,
            liked_ids=st.session_state["liked_ids"],
            disliked_ids=st.session_state["disliked_ids"],
            top_n=int(profile["top_n"]),
        )
        st.session_state["last_api_debug"] = {
            "endpoint": f"{clean_url}/recommend",
            "mode": "DEMO_FALLBACK",
            "error": api_error,
            "latency_ms": 8.5,
            "request": api_payload,
            "response_preview": [
                {
                    "name": r["raw_name"],
                    "score": r["matching_score"],
                    "coverage": r["coverage"],
                    "ranking_score": r["ranking_score"],
                    "reasons": r["reasons"],
                }
                for r in recommendations[:3]
            ],
        }

    return recommendations, catalog, graph, facets, eval_df, live_active, api_error


# ===========================================================================
# 10. MAIN APPLICATION
# ===========================================================================
def main() -> None:
    init_session_state()
    apply_pending_updates()
    inject_custom_css()

    # Probe facets from cache or defaults before rendering sidebar
    cached_facets = st.session_state.get(
        "_cached_facets",
        {
            "regions": DEFAULT_REGIONS,
            "dish_classes": DEFAULT_DISH_CLASSES,
            "ingredients": DEFAULT_INGREDIENTS,
            "techniques": DEFAULT_TECHNIQUES,
            "occasions": DEFAULT_OCCASIONS,
            "diet_tags": DEFAULT_DIETS,
        },
    )
    profile, t, source_mode, api_url = render_sidebar(cached_facets)

    with st.spinner("Finding the best Moroccan dishes for you..."):
        recommendations, catalog, graph, facets, eval_df, live_mode, api_error = load_culinary_data(
            profile, source_mode, api_url
        )
    st.session_state["_cached_facets"] = facets

    render_hero_header(t, len(catalog), graph, facets)

    tab_recs, tab_map, tab_graph = st.tabs(
        [t["tab_recs"], t["tab_map"], t["tab_graph"]]
    )

    # -----------------------------------------------------------------------
    # TAB 1: DISH RECOMMENDATIONS
    # -----------------------------------------------------------------------
    with tab_recs:
        with st.form("nlp_quick_form", clear_on_submit=False):
            nq1, nq2 = st.columns([5.2, 1.25])
            with nq1:
                nlp_text = st.text_input(
                    t["nlp_label"],
                    placeholder=t["nlp_placeholder"],
                    label_visibility="collapsed",
                )
            with nq2:
                nlp_submitted = st.form_submit_button(t["nlp_apply"], use_container_width=True)

        if nlp_submitted and nlp_text.strip():
            parsed = parse_natural_query(
                nlp_text,
                facets.get("regions", DEFAULT_REGIONS),
                facets.get("ingredients", DEFAULT_INGREDIENTS),
                facets.get("techniques", DEFAULT_TECHNIQUES),
                facets.get("occasions", DEFAULT_OCCASIONS),
                facets.get("diet_tags", DEFAULT_DIETS),
                facets.get("dish_classes", DEFAULT_DISH_CLASSES),
            )
            if parsed:
                key_map = {
                    "region": "f_region",
                    "dish_type": "f_dish_type",
                    "ingredients": "f_ingredients",
                    "technique": "f_technique",
                    "occasion": "f_occasion",
                    "diet_tags": "f_diets",
                }
                pending = {key_map[k]: parsed[k] for k in key_map if k in parsed}
                pending["nlp_banner"] = ", ".join(f"{k}={v}" for k, v in parsed.items())
                st.session_state["_pending_updates"] = pending
                st.rerun()
            else:
                st.info("No matching culinary keywords found. Try e.g. 'chicken olive tagine everyday halal' or 'fes wedding'.")

        if st.session_state["nlp_banner"]:
            st.caption(f"Applied search filters: `{st.session_state['nlp_banner']}`")

        render_active_chips(profile)

        if is_cold_start_profile(profile):
            st.markdown(
                f"<div class='banner banner-cold'>{svg_icon('lightbulb')}"
                f"<span>{html.escape(t['cold_start_banner'])}</span></div>",
                unsafe_allow_html=True,
            )

        if recommendations:
            avg_rank = sum(r["ranking_score"] for r in recommendations) / len(recommendations)
            avg_cov = sum(r["coverage"] for r in recommendations) / len(recommendations)
            export_df = pd.DataFrame(
                [
                    {
                        "rank": i,
                        "dish_id": r["raw_name"],
                        "display_name": r["name"],
                        "category": r["category"],
                        "regions": ", ".join(r["regions"]),
                        "techniques": ", ".join(r["techniques"]),
                        "occasions": ", ".join(r["occasions"]),
                        "diet_tags": ", ".join(r["diet_tags"]),
                        "prep_time_min": r.get("prep_time"),
                        "matching_score": r["matching_score"],
                        "coverage": r["coverage"],
                        "ranking_score": r["ranking_score"],
                        "reasons": " | ".join(r["reasons"]),
                    }
                    for i, r in enumerate(recommendations, start=1)
                ]
            )

            tb1, tb2, tb3, tb4 = st.columns([2.4, 1.5, 0.95, 0.95])
            with tb1:
                st.markdown(
                    f"**{len(recommendations)} ranked dishes** &nbsp;&middot;&nbsp; Avg Rank Score `{avg_rank:.1f}%`"
                )
            with tb2:
                st.caption(f"Avg Coverage **{avg_cov:.0f}%**  |  Liked **{len(st.session_state['liked_ids'])}**")
            with tb3:
                st.download_button(
                    t["export_csv"],
                    data=export_df.to_csv(index=False).encode("utf-8"),
                    file_name="moroccan_dish_recommendations.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with tb4:
                st.download_button(
                    t["export_json"],
                    data=json.dumps(recommendations, indent=2, ensure_ascii=False).encode("utf-8"),
                    file_name="moroccan_dish_recommendations.json",
                    mime="application/json",
                    use_container_width=True,
                )

            for idx, item in enumerate(recommendations, start=1):
                render_recommendation_card(item, idx)
        else:
            st.warning(t["no_results"])
            st.button("Reset Filters", type="primary", on_click=reset_all_filters)

    # -----------------------------------------------------------------------
    # TAB 2: DISH REGIONS MAP (FOLIUM)
    # -----------------------------------------------------------------------
    with tab_map:
        section_header(
            "map",
            "Moroccan Dish Regions Map",
            "Interactive Folium map plotting recommended dishes across their Moroccan regions with dish thumbnails.",
        )

        if not recommendations:
            st.info(t["no_results"])
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Mapped Dishes", len(recommendations))
            m2.metric("Regions Covered", len({r["primary_region"] for r in recommendations}))
            m3.metric("Top Rank Score", f"{recommendations[0]['ranking_score']:.0f}%")
            m4.metric("Top Region", recommendations[0]["primary_region"])

            legend_html = "".join(
                f"<span class='legend-pill'><span class='legend-dot' style='background:{col};'></span>{html.escape(reg)}</span>"
                for reg, col in REGION_HEX.items()
            )
            st.markdown(f"<div class='legend-row'>{legend_html}</div>", unsafe_allow_html=True)

            map_html = render_folium_map_html(recommendations, profile["region"])
            if map_html:
                components.html(map_html, height=540, scrolling=False)
            else:
                st.warning("Install `folium` from `requirements.txt` to enable the interactive map.")
                st.map(pd.DataFrame([{"lat": r["lat"], "lon": r["lon"]} for r in recommendations]))

            st.write("")
            section_header("layers", "Mapped Dishes Overview")
            map_tbl = pd.DataFrame(
                [
                    {
                        "Rank": i,
                        "Dish": r["name"],
                        "Category": r["category"],
                        "Regions": ", ".join(r["regions"]),
                        "Prep (min)": r.get("prep_time"),
                        "Match (%)": r["matching_score"],
                        "Coverage (%)": r["coverage"],
                        "Rank Score (%)": r["ranking_score"],
                    }
                    for i, r in enumerate(recommendations, start=1)
                ]
            )
            st.dataframe(map_tbl, use_container_width=True, hide_index=True)

    # -----------------------------------------------------------------------
    # TAB 3: CULINARY KNOWLEDGE GRAPH (PYVIS)
    # -----------------------------------------------------------------------
    with tab_graph:
        section_header(
            "graph",
            "Moroccan Culinary Knowledge Graph",
            "Explore how dishes, categories, ingredients, regions, cooking styles, occasions, and dietary preferences connect.",
        )

        gc1, gc2, gc3 = st.columns([2.2, 2.0, 0.9])
        with gc1:
            view_mode = st.selectbox(
                "View Mode",
                ["Complete Culinary Network", "Category Hierarchy", "Recommended Dishes Network"],
                index=0,
            )
        with gc2:
            graph_search = st.text_input("Search & Focus Node", placeholder="e.g. Tagine, Chicken, Fes, Halal, Ramadan")
        with gc3:
            st.write("")
            physics_on = st.toggle("Physics", value=True)

        all_node_types = sorted({n["type"] for n in graph.get("nodes", [])})
        selected_types = st.multiselect(
            "Node Types",
            all_node_types,
            default=all_node_types,
            disabled=(view_mode != "Complete Culinary Network"),
        )

        legend_html = "".join(
            f"<span class='legend-pill'><span class='legend-dot' style='background:{NODE_PALETTE.get(nt, {'color':'#64748B'})['color']};'></span>{html.escape(nt)}</span>"
            for nt in all_node_types
        )
        st.markdown(f"<div class='legend-row'>{legend_html}</div>", unsafe_allow_html=True)

        matched_raw = {r["raw_name"] for r in recommendations}
        graph_html, n_shown, e_shown = build_pyvis_graph_html(
            graph=graph,
            allowed_types=set(selected_types),
            view_mode=view_mode,
            matched_raw_names=matched_raw,
            search_query=graph_search,
            physics_enabled=physics_on,
        )

        k1, k2, k3 = st.columns(3)
        k1.metric("Visible Nodes", n_shown if graph_html else len(graph.get("nodes", [])))
        k2.metric("Connections", e_shown if graph_html else len(graph.get("edges", [])))
        k3.metric("Total Dishes", len(catalog))

        if graph_html:
            components.html(graph_html, height=585, scrolling=False)
        else:
            st.warning("Install `pyvis` and `networkx` from `requirements.txt` to enable the interactive graph.")
            st.dataframe(pd.DataFrame(graph.get("edges", [])), use_container_width=True, hide_index=True)

    st.markdown(
        f"<div class='app-footer'>{html.escape(t['footer'])}</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
