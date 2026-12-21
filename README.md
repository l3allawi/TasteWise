# TasteWise AI — Moroccan Culinary Intelligence

An **Ontology-Based Moroccan Dish Recommendation System** powered by **OWL (Owlready2)**, **SPARQL**, **FastAPI**, **weighted semantic scoring**, and an interactive **Streamlit** frontend (`TasteWise AI`).

The project integrates knowledge engineering, semantic scoring & REST API design, and interactive visualization across a clean three-student architecture inside `PROJECT/TasteWise`.

---

## Table of Contents

- [Project Architecture (3-Student Split)](#project-architecture-3-student-split)
- [End-to-End Workflow](#end-to-end-workflow)
- [Technology Stack](#technology-stack)
- [Scoring & Coverage Model](#scoring--coverage-model)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Installation & Quick Start](#installation--quick-start)
- [Running Automated Tests](#running-automated-tests)

---

## Project Architecture (3-Student Split)

| Role | Layer | Key Modules & Assets | Responsibilities |
|---|---|---|---|
| **Student 1** | Ontology & Knowledge Base | `data/ontology/cuisine_marocain.owl`, `data/raw/moroccan_dishes.csv`, `src/ontology/` | OWL ontology modeling (`57` classes, `51` Moroccan dishes, `16` object properties, `6` data properties), Owlready2 loading, SPARQL execution, optional HermiT reasoning, and graph/facet extraction. |
| **TAMZOUIR MOURAD** | Recommendation Engine & API | `src/engine/`, `src/api/`, `src/utils/config.py`, `tests/` | Pydantic `UserProfile` validation, 5-criteria weighted scoring with missing-data coverage handling, ranking pipeline, `Precision@5` evaluation (`data/test_profiles.json`), and FastAPI REST endpoints. |
| **Student 3** | Frontend & Visual Experience | `app/streamlit_app.py`, `app/assets/` | Clean SaaS-style Streamlit UI (**TasteWise AI**) with bilingual support (`EN` / `FR`), natural-language preference parsing, silent live-API + offline fallback mode, `51/51` dish photography (`app/assets/dishes/`), interactive Folium culinary map, and PyVis knowledge graph. |

---

## End-to-End Workflow

```mermaid
flowchart LR
    U["User Preferences & Natural Query (Streamlit UI)"] -->|"POST /recommend (UserProfile JSON)"| API["FastAPI Backend (src/api/main.py)"]
    OWL["OWL Knowledge Base (cuisine_marocain.owl · 51 Dishes)"] -->|"Owlready2 + SPARQL (src/ontology/queries.py)"| API
    API -->|"Extract Attributes & Facets"| ENG["Weighted Scoring Engine (src/engine/scoring.py + recommender.py)"]
    ENG -->|"Matching Score + Coverage + Ranking Score"| API
    API -->|"Ranked JSON + Graph + Facets"| UI["TasteWise AI Views: Discover Dishes · Culinary Map · Knowledge Graph"]
    U -.->|"Fallback if API is stopped"| LOCAL["Offline Demo Mode (Local Schema & Scoring)"]
    LOCAL -.-> UI
```

1. **Knowledge Extraction (`src/ontology/`):** `load_ontology()` reads `data/ontology/cuisine_marocain.owl` once (cached via `@lru_cache`) using Owlready2. `get_dishes()` extracts all `51` `Dish` individuals with their classes, ingredients, regions, cooking techniques, occasions, dietary tags, preparation time, heat level, and regional GPS coordinates.
2. **Preference Parsing & Validation (`app/streamlit_app.py` & `src/engine/profile.py`):** In **TasteWise AI**, users either select curated taste presets, adjust sidebar filters (`Region`, `Dish Category`, `Preferred Ingredients`, `Cooking Style`, `Occasion`, `Dietary Preferences`), or enter a natural-language query (e.g., `"chicken olive tagine everyday halal"`). Inputs are validated into a Pydantic `UserProfile`.
3. **Semantic Scoring & Ranking (`src/engine/scoring.py` & `recommender.py`):** Each candidate dish (filtered optionally by `dish_type`) is scored across five weighted criteria. Items with missing ontology attributes are neither falsely inflated nor unfairly penalized thanks to the explicit `coverage` factor. Results are sorted by `(ranking_score, coverage, score)`.
4. **REST Delivery (`src/api/main.py`):** FastAPI exposes `/dishes`, `/recommend`, `/ontology/graph`, `/ontology/facets`, `/evaluate`, and `/health`.
5. **Interactive Visualization (`app/streamlit_app.py`):**
   - **Discover Dishes:** Top-N ranked dish cards with real photography (`51/51` dishes), radial match rings, per-criterion score breakdown bars, `Like`/`Dislike`/`Save` feedback, and `CSV`/`JSON` export.
   - **Culinary Map:** Interactive **Folium** regional map plotting recommended Moroccan dishes across `Morocco`, `Marrakech`, `Fes`, `Souss`, and `AtlanticCoast`.
   - **Culinary Knowledge Graph:** Interactive **PyVis** + **NetworkX** network exploring dish categories, ingredients, regions, cooking traditions, occasions, and dietary links with view-mode filters and live node search.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Knowledge Engineering** | OWL (`cuisine_marocain.owl`), `owlready2`, `rdflib`, SPARQL (`https://example.org/moroccan-cuisine#`), optional `HermiT` reasoner (`sync_reasoner_hermit`) |
| **Backend & Validation** | `fastapi`, `uvicorn`, `pydantic` (`v2`) |
| **Recommendation Engine** | Python 3, `scikit-learn`, `pandas`, `numpy` |
| **Frontend & Visualization** | `streamlit`, `folium`, `pyvis`, `networkx`, `altair`, `pillow` |
| **Testing & Verification** | `pytest`, `httpx` (via FastAPI `TestClient`) |

---

## Scoring & Coverage Model

Defined in `src/utils/config.py` (`SCORING_WEIGHTS`) and implemented in `src/engine/scoring.py`:

| Criterion | Weight | Matching Rule |
|---|---:|---|
| **Dietary Tags** (`diet_tags`) | `30%` | All requested dietary tags must be a subset of the dish's tags |
| **Ingredients** (`ingredients`) | `25%` | Proportional match ratio (`matched / preferred`) |
| **Region** (`region`) | `20%` | Case-insensitive match against dish regions |
| **Occasion** (`occasion`) | `15%` | Case-insensitive match against dish occasions |
| **Cooking Technique** (`technique`) | `10%` | Case-insensitive match against cooking techniques |
| **Total** | **`100%`** | |

$$
\text{MatchingScore} = \frac{\text{ObtainedScore}}{\text{AvailableWeight}} \times 100
$$

$$
\text{Coverage} = \frac{\text{AvailableWeight}}{\text{RequestedWeight}} \times 100
$$

$$
\text{RankingScore} = \text{MatchingScore} \times \frac{\text{Coverage}}{100}
$$

- **Cold Start:** When no filters are active, the interface showcases signature Moroccan dishes ranked by metadata completeness and user `Like`/`Dislike` feedback.

---

## API Endpoints

Exposed by `src/api/main.py`:

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API status banner and version (`1.1.0`) |
| `GET` | `/health` | Health check returning ontology dish count (`51`) |
| `GET` | `/dishes` | Returns all `51` Moroccan dishes extracted from the OWL ontology |
| `GET` | `/places` | Compatibility alias returning the same dish catalog payload |
| `POST` | `/recommend` | Accepts `UserProfile` JSON and returns Top-N ranked dishes with `score`, `coverage`, `ranking_score`, `reasons`, and `breakdown` |
| `GET` | `/ontology/graph` | Returns `{nodes, edges, facets}` for PyVis knowledge graph rendering |
| `GET` | `/ontology/facets` | Returns sorted lists of distinct `dish_classes`, `regions`, `ingredients`, `techniques`, `occasions`, `diet_tags`, and `flavors` |
| `GET` | `/evaluate` | Runs `Precision@5` evaluation across curated benchmark profiles in `data/test_profiles.json` |

---

## Project Structure

```text
TasteWise/
├── app/
│   ├── assets/
│   │   ├── brand_logo.jpg              # TasteWise AI emblem
│   │   └── dishes/                     # 49 JPEG dish photos covering all 51 OWL dishes
│   └── streamlit_app.py                # TasteWise AI Streamlit application (Student 3)
├── data/
│   ├── ontology/
│   │   └── cuisine_marocain.owl        # Moroccan Cuisine OWL ontology (Student 1)
│   ├── raw/
│   │   └── moroccan_dishes.csv         # Raw tabular dish records (Student 1)
│   └── test_profiles.json              # Evaluation profiles (TAMZOUIR MOURAD)
├── docs/
│   ├── API_DOCUMENTATION.md            # REST endpoint specification
│   └── TECHNICAL_EVALUATION.md         # Scoring & evaluation analysis
├── src/
│   ├── api/
│   │   ├── main.py                     # FastAPI application (TAMZOUIR MOURAD)
│   │   └── schemas.py                  # API response Pydantic models (TAMZOUIR MOURAD)
│   ├── engine/
│   │   ├── profile.py                  # UserProfile schema & validator (TAMZOUIR MOURAD)
│   │   ├── recommender.py              # Filtering, scoring & Top-N sorting (TAMZOUIR MOURAD)
│   │   └── scoring.py                  # Weighted scoring + coverage formulas (TAMZOUIR MOURAD)
│   ├── ontology/
│   │   ├── loader.py                   # Cached Owlready2 ontology loader (Student 1)
│   │   ├── populate.py                 # CSV-to-OWL ingestion helper (Student 1)
│   │   ├── queries.py                  # Dish, facet, SPARQL & graph extraction (Student 1)
│   │   └── reasoner.py                 # HermiT reasoner wrapper (Student 1)
│   └── utils/
│       └── config.py                   # Paths, IRI, weights & API metadata
├── tests/
│   ├── test_queries.py                 # Ontology, SPARQL & facet tests
│   └── test_scoring.py                 # Scoring, recommender & FastAPI endpoint tests
├── requirements.txt
└── README.md
```

---

## Installation & Quick Start

### 1. Install Dependencies

```bash
cd PROJECT/TasteWise
pip install -r requirements.txt
```

### 2. Run the Application

**Terminal 1 — Start the FastAPI backend (`http://127.0.0.1:8000`):**

```powershell
cd PROJECT\TasteWise
python -m uvicorn src.api.main:app --reload
```

**Terminal 2 — Launch the TasteWise AI frontend (`http://localhost:8501`):**

```powershell
cd PROJECT\TasteWise
python -m streamlit run app/streamlit_app.py
```

> **Windows Tip:** Using `python -m uvicorn` and `python -m streamlit` avoids Windows Application Control blocks that can affect script wrapper `.exe` launchers in `Scripts\`.
>
> **Note:** If the FastAPI server is not running, TasteWise AI automatically switches to its built-in offline dataset and scoring fallback without blocking the UI.

---

## Running Automated Tests

Run the ontology, scoring engine, recommender, and FastAPI test suite (`24` tests in `tests/`):

```powershell
cd PROJECT\TasteWise
python -m pytest -v
```
