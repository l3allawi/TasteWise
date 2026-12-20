
# Smart Morocco API Documentation

**Version:** 1.1.0  
**Project:** Ontology-Based Moroccan Food Recommendation System  
**Backend:** Python – FastAPI  
**Knowledge Base:** Moroccan Cuisine Ontology (OWL)  
**Ontology Access:** Owlready2

---

## 1. Introduction

Smart Morocco API is a RESTful API designed to generate personalized Moroccan dish recommendations using an ontology-based knowledge representation system.

The API extracts culinary information from an OWL ontology and ranks dishes according to user preferences.

## 2. Base URL

```text
http://127.0.0.1:8000
```

## 3. Available Endpoints

### 3.1 GET /

Checks the API status.

**Example Response:**

```json
{
  "message": "Welcome to Smart Morocco API",
  "status": "Running",
  "version": "1.1.0"
}
```

**Success Status:** `200 OK`

### 3.2 GET /dishes

Retrieves all dishes stored in the ontology.

**Response fields:**

- `success`: Operation status.
- `count`: Number of dishes.
- `dishes`: List of retrieved dishes.

Each dish contains:

- name
- type
- description
- prep_time
- ingredients
- regions
- techniques
- occasions
- diet_tags

**Success Status:** `200 OK`

### 3.3 POST /recommend

Generates personalized dish recommendations.

**Content-Type:** `application/json`

**Request Body Example:**

```json
{
  "city": "Marrakech",
  "region": "Morocco",
  "cuisine": "Moroccan",
  "ingredients": ["Chicken", "Olive"],
  "technique": "TagineCooking",
  "occasion": "Everyday",
  "diet_tags": ["Halal"],
  "budget_level": "Moderate",
  "min_rating": 4.0,
  "interests": []
}
```

Fields not required by the scoring algorithm may be omitted.

**Response Structure:**

- `success`
- `message`
- `count`
- `recommendations`

Each recommendation contains dish information and:

- `score`: Matching Score.
- `coverage`: Data Coverage.
- `ranking_score`: Final ranking value.
- `reasons`: Explanation of matching criteria.

**Success Status:** `200 OK`

## 4. Recommendation Algorithm

The engine evaluates dishes using five criteria.

| Criterion | Weight |
|---|---:|
| Region | 20 |
| Ingredients | 25 |
| Technique | 10 |
| Occasion | 15 |
| Dietary Tags | 30 |
| **Total** | **100** |

### 4.1 Matching Score

Measures compatibility using available ontology data.

### 4.2 Data Coverage

Measures how much of the requested criteria has available data in the ontology.

### 4.3 Ranking Score

Combines compatibility and data coverage:

```text
Ranking Score = Matching Score × (Coverage / 100)
```

### 4.4 Ranking Order

Recommendations are sorted by:

1. Ranking Score (descending).
2. Data Coverage (descending).
3. Matching Score (descending).

The API returns up to five recommendations.

**Important:** These scores are heuristic matching values, not probabilities or confidence estimates.

## 5. User Profile Validation

The profile supports:

- city
- region
- cuisine
- dish_type
- ingredients
- technique
- occasion
- diet_tags
- budget_level
- min_rating
- interests

Budget values currently accepted:

- Low
- Moderate
- High

`min_rating` must be between 0 and 5.

**Implementation limitation:** Only region, ingredients, technique, occasion and diet_tags currently influence recommendation ranking. Other profile fields are not yet integrated into the scoring algorithm.

Dietary tags represent ontology classifications and do not constitute allergy or dietary safety certification.

## 6. Error Handling

| HTTP Status | Description |
|---|---|
| 200 | Request processed successfully |
| 400 | Invalid budget level |
| 422 | Request validation error |
| 500 | Internal error while retrieving dishes or generating recommendations |

An empty recommendation list may be returned when no dish matches the supplied preferences.

## 7. Interactive API Documentation

**Swagger UI:**

```text
http://127.0.0.1:8000/docs
```

**OpenAPI JSON:**

```text
http://127.0.0.1:8000/openapi.json
```

## 8. Technologies Used

- Python
- FastAPI
- Pydantic
- Owlready2
- OWL Ontology
- HermiT Reasoner
- Pytest

---

**Project:** Smart Morocco  
**Module:** AI / Recommendation Engineering  
**API Version:** 1.1.0
