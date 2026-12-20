"""User profile Pydantic schema and validation (Student 2 - Engine Layer)."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from src.utils.config import ALLOWED_BUDGETS


class UserProfile(BaseModel):
    """Input preference profile for Moroccan dish recommendation."""

    model_config = ConfigDict(str_strip_whitespace=True)

    # Geographic preferences
    city: Optional[str] = None
    region: Optional[str] = None

    # Culinary preferences
    cuisine: Optional[str] = "Moroccan"
    dish_type: Optional[str] = None
    ingredients: List[str] = Field(default_factory=list)

    # Cooking preferences
    technique: Optional[str] = None
    occasion: Optional[str] = None

    # Dietary preferences
    diet_tags: List[str] = Field(default_factory=list)

    # User preferences
    budget_level: Optional[str] = None
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)

    # General preferences & optional result limit
    interests: List[str] = Field(default_factory=list)
    top_n: Optional[int] = Field(default=None, ge=1, le=51)


def validate_profile(profile: UserProfile) -> UserProfile:
    """Validate budget_level against allowed tiers."""
    if profile.budget_level is not None and profile.budget_level not in ALLOWED_BUDGETS:
        raise ValueError("Invalid budget level")
    return profile
