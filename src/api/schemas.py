"""Pydantic API response models (Student 2 - API Layer)."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class StatusResponse(BaseModel):
    message: str
    status: str
    version: str


class DishesResponse(BaseModel):
    success: bool
    count: int
    dishes: List[Dict[str, Any]]


class RecommendResponse(BaseModel):
    success: bool
    message: str
    count: int
    recommendations: List[Dict[str, Any]]


class OntologyGraphResponse(BaseModel):
    nodes: List[Dict[str, str]]
    edges: List[Dict[str, str]]
    facets: Optional[Dict[str, List[str]]] = None
