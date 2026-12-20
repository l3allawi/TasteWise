"""CSV dataset reader and ontology population helper (Student 1)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from src.ontology.loader import load_ontology
from src.utils.config import RAW_DATA_PATH


def load_raw_dishes(csv_path: Path = RAW_DATA_PATH) -> list[dict[str, str]]:
    """Read raw dish records from CSV."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Raw dataset not found: {csv_path}")
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def populate_from_csv(csv_path: Path = RAW_DATA_PATH, save_path: Path | None = None) -> dict[str, Any]:
    """Ensure CSV dish rows are represented as Dish individuals in the ontology."""
    ontology = load_ontology()
    rows = load_raw_dishes(csv_path)
    existing = {d.name for d in ontology.Dish.instances()}
    added: list[str] = []

    with ontology:
        for row in rows:
            name = (row.get("name") or "").strip()
            if not name or name in existing:
                continue
            dish = ontology.Dish(name)
            prep = row.get("prep_time")
            if prep and prep.isdigit() and hasattr(ontology, "prepTimeMinutes"):
                dish.prepTimeMinutes = [int(prep)]
            added.append(name)
            existing.add(name)

    if save_path is not None:
        ontology.save(file=str(save_path), format="rdfxml")

    return {"total_csv_rows": len(rows), "added": added, "total_individuals": len(existing)}
