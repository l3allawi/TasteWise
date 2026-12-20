"""Central configuration for the Moroccan Culinary Ontology Recommender."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ONTOLOGY_PATH = DATA_DIR / "ontology" / "cuisine_marocain.owl"
RAW_DATA_PATH = DATA_DIR / "raw" / "moroccan_dishes.csv"
TEST_PROFILES_PATH = DATA_DIR / "test_profiles.json"

ONTOLOGY_IRI = "https://example.org/moroccan-cuisine#"

SCORING_WEIGHTS = {
    "region": 20,
    "ingredients": 25,
    "technique": 10,
    "occasion": 15,
    "diet_tags": 30,
}

ALLOWED_BUDGETS = ("Low", "Moderate", "High")
API_TITLE = "Mazaq AI · Smart Morocco Culinary API"
API_VERSION = "1.1.0"
