
# Smart Morocco – Technical Evaluation Report

**Project:** Ontology-Based Moroccan Food Recommendation System  
**Version:** 1.1.0  
**Evaluation Date:** 20 December 2026  
**Backend:** Python – FastAPI  
**Knowledge Base:** Moroccan Cuisine Ontology (OWL)  
**Ontology Access:** Owlready2  
**Testing Framework:** Pytest  

---

## 1. Introduction

This document presents the technical improvements and evaluation of the Smart Morocco recommendation system.

The evaluation focuses on the recommendation engine, scoring algorithm, ontology data coverage, API tests, and recommendation results.

## 2. System Architecture

The recommendation process follows these steps:

1. Receive user preferences through a UserProfile.
2. Retrieve culinary entities from the OWL ontology.
3. Extract relevant attributes using Owlready2.
4. Calculate compatibility scores.
5. Calculate data coverage.
6. Compute the ranking score.
7. Sort recommendations and return the Top-N results.

## 3. Recommendation Scoring Algorithm

The system uses a weighted scoring algorithm based on five criteria.

| Criterion | Weight |
|---|---:|
| Region | 20% |
| Ingredients | 25% |
| Technique | 10% |
| Occasion | 15% |
| Dietary Tags | 30% |
| **Total** | **100%** |

### 3.1 Matching Score

The Matching Score measures compatibility using criteria for which ontology data is available.

\[
MatchingScore =
\frac{ObtainedScore}{AvailableWeight}\times100
\]

### 3.2 Data Coverage

Data Coverage measures the proportion of requested criteria for which information is available.

\[
Coverage =
\frac{AvailableWeight}{RequestedWeight}\times100
\]

### 3.3 Ranking Score

The Ranking Score combines compatibility and data coverage.

\[
RankingScore =
MatchingScore\times\frac{Coverage}{100}
\]

These scores are heuristic indicators and do not represent probabilities or scientifically calibrated confidence values.

## 4. Missing Data Management

The scoring algorithm was improved to distinguish between:

- A criterion that does not match.
- A criterion for which ontology information is unavailable.

Missing attributes are excluded from the available scoring weight.

Data Coverage is used to identify recommendations supported by more complete ontology information.

This improvement prevents an item with very limited information from receiving an artificially high ranking solely because its available criteria match.

## 5. Recommendation Engine Improvements

The recommender module was improved to:

- Sort recommendations using Ranking Score.
- Use Data Coverage and Matching Score as secondary sorting criteria.
- Return Matching Score, Data Coverage, and Ranking Score.
- Validate the Top-N parameter.
- Reject Boolean and non-integer Top-N values.
- Reject zero and negative Top-N values.

## 6. Automated Testing

The complete test suite was executed using Pytest.

**Final test result:**

- Total tests: 34
- Passed: 34
- Failed: 0

### 6.1 Tested Components

- API endpoints.
- Ontology loading and extraction.
- Dish attributes.
- User profile validation.
- Scoring algorithm.
- Recommendation ranking.
- Missing data handling.
- Dietary tag matching.
- Top-N validation.

One StarletteDeprecationWarning was reported during testing. It did not cause any test failures.

## 7. Recommendation Evaluation

An initial evaluation was performed using the following user profile:

- Region: Morocco
- Ingredients: Chicken, Olive
- Technique: TagineCooking
- Occasion: Everyday
- Dietary Tag: Halal

### 7.1 Top-5 Results

| Rank | Dish | Matching Score | Coverage | Ranking Score |
|---:|---|---:|---:|---:|
| 1 | ChickenTagineWithPreservedLemonAndOlives | 100% | 100% | 100% |
| 2 | KeftaTagineWithEggs | 75% | 100% | 75% |
| 3 | VegetableTagine | 75% | 100% | 75% |
| 4 | MoroccanMintTea | 65% | 100% | 65% |
| 5 | Baghrir | 65% | 100% | 65% |

### 7.2 Precision@5

The initial evaluation used one manually selected relevant dish.

- Relevant dishes: 1
- Relevant dishes found in Top-5: 1
- Precision@5: 20%

\[
Precision@5 = \frac{1}{5}\times100 = 20\%
\]

This result is preliminary. It does not establish the overall quality of the recommendation system because the ground truth contains only one manually selected relevant dish.

A larger independently annotated evaluation dataset is required for a reliable assessment.

## 8. Current Limitations

The current system has the following limitations:

1. Some ontology attributes are incomplete.
2. Matching relies mainly on exact text comparison.
3. Scoring weights are predefined and require further validation.
4. The evaluation ground truth is limited.
5. Dietary tags represent ontology assertions and are not a substitute for verified allergy or dietary safety information.
6. The machine learning prototype uses a very small dataset and requires additional data before meaningful performance evaluation.
7. Some profile attributes are not yet integrated into the scoring algorithm.

## 9. Future Improvements

The following improvements are recommended:

- Enrich the Moroccan cuisine ontology.
- Introduce synonym and semantic matching.
- Validate scoring weights using user feedback.
- Build a larger recommendation evaluation dataset.
- Improve recommendation explanations.
- Integrate and evaluate the machine learning prototype.
- Extend the system with Moroccan tourism recommendations.

## 10. Conclusion

The technical evaluation confirms that the recommendation engine, ontology access, scoring algorithm, and API tests are functioning successfully in the current development environment.

The scoring improvements introduce separate compatibility, coverage, and ranking indicators.

The system remains a prototype, and further evaluation with a larger dataset is necessary before making claims about recommendation quality or real-world performance.
